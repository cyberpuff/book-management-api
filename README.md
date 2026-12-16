# Book Management API

A REST API for managing a collection of books, secured with Auth0 and backed by PostgreSQL.

**Stack:** Python, FastAPI, SQLAlchemy, Alembic, PostgreSQL, Auth0 (JWT), Docker, pytest

## Features

- Create, read, update and delete books
- Auth0 access tokens (RS256) checked for signature, expiry, audience and issuer
- Input validation that returns clear 422 errors
- Pagination with `limit` and `offset`
- Partial updates: `PATCH` changes only the fields you send
- Database migrations with Alembic, applied automatically on startup
- API and database start together with Docker Compose
- Automated tests that need no database or Auth0 account

## Endpoints

Every endpoint needs an `Authorization: Bearer <token>` header.

| Method | Path | Description | Success |
|---|---|---|---|
| GET | `/books` | List books, one page at a time | 200 |
| GET | `/books/{book_id}` | Get one book | 200 |
| POST | `/books` | Create a book | 201 |
| PATCH | `/books/{book_id}` | Update some fields of a book | 200 |
| DELETE | `/books/{book_id}` | Delete a book | 204 |

Errors: `401` missing or invalid token, `404` book not found, `422` invalid input.

`GET /books` returns 20 books by default. Use `limit` (1 to 100) and `offset` to choose the page, for example `GET /books?limit=10&offset=20`.

Example body for `POST /books`:

```json
{"title": "Dune", "author": "Frank Herbert", "published_year": 1965}
```

## Run it

You need [Docker](https://www.docker.com/) and an Auth0 account.

1. In Auth0, create an API. In `auth.py`, set `AUTH0_DOMAIN` to your Auth0 domain and `API_AUDIENCE` to the API's identifier.
2. Create your settings file, then set your own password in it:

   ```bash
   cp .env.example .env
   ```

3. Start the API and the database:

   ```bash
   docker compose up -d --build
   ```

4. Open http://127.0.0.1:8000/docs, click **Authorize** and paste an access token from your Auth0 API's **Test** tab.

## Run the tests

```bash
python -m pip install -r requirements.txt pytest httpx2
python -m pytest -v
```

## Change the database

After you edit `models.py`, with the containers running:

```bash
alembic revision --autogenerate -m "describe the change"
docker compose up -d --build
```

The first command creates a new file in `migrations/versions`. Read it before you apply it. The second command applies it and restarts the API. `alembic` runs on your own machine here, so it needs the packages in `requirements.txt` and the `DATABASE_URL` in `.env`.

## Project structure

| File | Purpose |
|---|---|
| `main.py` | API endpoints |
| `auth.py` | Auth0 token verification |
| `models.py` | Database table |
| `schemas.py` | Request and response validation |
| `database.py` | Database connection |
| `migrations/` | Alembic database migrations |
| `test_main.py` | Automated tests |

## Planned improvements

- Auth0 scopes, so only some users can delete books
