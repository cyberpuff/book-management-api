"""Automated tests. Run with: python -m pytest -v

They use a temporary in-memory database and a fake login, so they never touch
your real books and don't need an Auth0 token.
"""
import os

# Must be set before importing the app, so the real database is never used
os.environ["DATABASE_URL"] = "sqlite://"

import time
from pathlib import Path
from types import SimpleNamespace

import jwt
import pytest
from alembic import command
from alembic.config import Config
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

import auth
from database import Base, get_db
from main import app

DUNE = {"title": "Dune", "author": "Frank Herbert", "published_year": 1965, "genre": "Science fiction"}
@pytest.fixture
def anonymous():
    """A client that is not logged in, with a new empty database."""
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(engine)
    TestSession = sessionmaker(bind=engine, autoflush=False)

    def test_db():
        db = TestSession()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = test_db
    yield TestClient(app)
    app.dependency_overrides.clear()
    engine.dispose()


@pytest.fixture
def client(anonymous):
    """A client that is logged in as a fake user."""
    app.dependency_overrides[auth.verify_token] = lambda: {"sub": "test-user"}
    return anonymous


# ---------- Creating, reading, updating and deleting ----------

def test_create_book(client):
    response = client.post("/books", json=DUNE)
    assert response.status_code == 201
    assert response.json() == {"id": 1, **DUNE}


def test_year_is_optional(client):
    response = client.post("/books", json={"title": "Dune", "author": "Frank Herbert"})
    assert response.status_code == 201
    assert response.json()["published_year"] is None


def test_list_books(client):
    assert client.get("/books").json() == []
    client.post("/books", json=DUNE)
    assert client.get("/books").json() == [{"id": 1, **DUNE}]


def test_get_one_book(client):
    client.post("/books", json=DUNE)
    response = client.get("/books/1")
    assert response.status_code == 200
    assert response.json()["title"] == "Dune"


def test_patch_changes_only_the_field_sent(client):
    client.post("/books", json=DUNE)
    response = client.patch("/books/1", json={"title": "Dune Messiah"})
    assert response.status_code == 200
    assert response.json() == {"id": 1, **DUNE, "title": "Dune Messiah"}


def test_delete_book(client):
    client.post("/books", json=DUNE)
    assert client.delete("/books/1").status_code == 204
    assert client.get("/books/1").status_code == 404


@pytest.mark.parametrize("method", ["GET", "PATCH", "DELETE"])
def test_missing_book_returns_404(client, method):
    body = {"title": "X"} if method == "PATCH" else None
    assert client.request(method, "/books/999", json=body).status_code == 404


# ---------- Pagination ----------

def add_books(client, count):
    for number in range(1, count + 1):
        client.post("/books", json={"title": f"Book {number}", "author": "Someone"})


def get_ids(client, url):
    return [book["id"] for book in client.get(url).json()]


def test_returns_20_books_by_default(client):
    add_books(client, 25)
    assert get_ids(client, "/books") == list(range(1, 21))


def test_limit_and_offset_choose_the_page(client):
    add_books(client, 5)
    assert get_ids(client, "/books?limit=2") == [1, 2]
    assert get_ids(client, "/books?limit=2&offset=2") == [3, 4]
    assert get_ids(client, "/books?limit=2&offset=4") == [5]
    assert get_ids(client, "/books?limit=2&offset=6") == []


@pytest.mark.parametrize("query", ["limit=0", "limit=101", "limit=abc", "offset=-1"])
def test_bad_page_values_return_422(client, query):
    assert client.get(f"/books?{query}").status_code == 422


# ---------- Bad input ----------

@pytest.mark.parametrize(
    "bad",
    [
        {"title": ""},
        {"title": None},
        {"title": "x" * 256},
        {"published_year": 99999999999},
    ],
    ids=["empty title", "null title", "title too long", "year too big"],
)
def test_bad_input_returns_422(client, bad):
    client.post("/books", json=DUNE)
    assert client.post("/books", json={**DUNE, **bad}).status_code == 422
    assert client.patch("/books/1", json=bad).status_code == 422


# ---------- Database migrations ----------

def test_migrations_match_models():
    """Fails if models.py was changed without adding a migration."""
    config = Config(Path(__file__).with_name("alembic.ini"))
    command.upgrade(config, "head")
    command.check(config)


# ---------- Login ----------

@pytest.mark.parametrize(
    "method, url",
    [
        ("GET", "/books"),
        ("GET", "/books/1"),
        ("POST", "/books"),
        ("PATCH", "/books/1"),
        ("DELETE", "/books/1"),
    ],
)
def test_every_route_needs_a_token(anonymous, method, url):
    body = DUNE if method in ("POST", "PATCH") else None
    # Older FastAPI versions return 403 here, newer ones 401
    assert anonymous.request(method, url, json=body).status_code in (401, 403)


@pytest.fixture
def make_token(monkeypatch):
    """Makes signed test tokens, using our own key in place of Auth0's."""
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    monkeypatch.setattr(
        auth.jwks_client,
        "get_signing_key_from_jwt",
        lambda token: SimpleNamespace(key=key.public_key()),
    )

    def make(signing_key=key, **changes):
        claims = {
            "sub": "test-user",
            "aud": auth.API_AUDIENCE,
            "iss": f"https://{auth.AUTH0_DOMAIN}/",
            "exp": int(time.time()) + 600,
            **changes,
        }
        return jwt.encode(claims, signing_key, algorithm="RS256")

    return make


def get_books_with(client, token):
    return client.get("/books", headers={"Authorization": f"Bearer {token}"}).status_code


def test_valid_token_is_accepted(anonymous, make_token):
    assert get_books_with(anonymous, make_token()) == 200


@pytest.mark.parametrize(
    "changes",
    [{"exp": 1}, {"aud": "another-api"}, {"iss": "https://example.com/"}],
    ids=["expired", "wrong audience", "wrong issuer"],
)
def test_bad_token_is_rejected(anonymous, make_token, changes):
    assert get_books_with(anonymous, make_token(**changes)) == 401


def test_token_signed_by_someone_else_is_rejected(anonymous, make_token):
    other_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    assert get_books_with(anonymous, make_token(signing_key=other_key)) == 401
