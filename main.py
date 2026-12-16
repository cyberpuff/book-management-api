from fastapi import FastAPI, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session
from auth import verify_token
from database import get_db
from models import Book
from schemas import BookCreate, BookUpdate, BookOut


app = FastAPI()

@app.get("/books", response_model=list[BookOut])
def get_books(
    limit: int = Query(20, ge=1, le=100, description="How many books to return"),
    offset: int = Query(0, ge=0, le=1_000_000, description="How many books to skip"),
    db: Session = Depends(get_db),
    user: dict = Depends(verify_token),
):
    query = select(Book).order_by(Book.id).limit(limit).offset(offset)
    return db.scalars(query).all()


@app.get("/books/{book_id}", response_model=BookOut)
def get_book(book_id: int, db: Session = Depends(get_db), user: dict = Depends(verify_token)):
    book = db.get(Book, book_id)
    if not book:
        raise HTTPException(404, "Book not found")
    return book

@app.post("/books", response_model=BookOut, status_code=201)
def create_book(data: BookCreate, db: Session = Depends(get_db), user: dict = Depends(verify_token)):
    book = Book(**data.model_dump())
    db.add(book)
    db.commit()
    db.refresh(book)        # loads the new id
    return book

@app.patch("/books/{book_id}", response_model=BookOut)
def update_book(book_id: int, data: BookUpdate, db: Session = Depends(get_db), user: dict = Depends(verify_token)):
    book = db.get(Book, book_id)
    if not book:
        raise HTTPException(404, "Book not found")
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(book, field, value)
    db.commit()
    db.refresh(book)
    return book

@app.delete("/books/{book_id}", status_code=204)
def delete_book(book_id: int, db: Session = Depends(get_db), user: dict = Depends(verify_token)):
    book = db.get(Book, book_id)
    if not book:
        raise HTTPException(404, "Book not found")
    db.delete(book)
    db.commit()