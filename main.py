from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session
from auth import verify_token
from database import get_db
from models import Book
from schemas import BookCreate, BookUpdate, BookOut


app = FastAPI()

@app.get("/books", response_model=list[BookOut])
def get_books(db: Session = Depends(get_db), user: dict = Depends(verify_token)):
    return db.scalars(select(Book)).all()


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