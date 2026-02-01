from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List, Optional
from models import User, Book, Category
from schemas import BookResponse, BookUpdate, BookBase
from dependencies import get_db, get_admin_user

router = APIRouter(prefix="/books", tags=["Books"])


@router.post("", response_model=BookResponse)
def create_book(req: BookBase, admin: User = Depends(get_admin_user), db: Session = Depends(get_db)):
    """
    Add new book (admin only)
    """
    # Validate category exists
    cat = db.query(Category).filter(Category.id == req.category_id).first()
    if not cat:
        raise HTTPException(status_code=400, detail="Category not found")
    
    # Check isbn uniqueness
    if req.isbn:
        existing = db.query(Book).filter(Book.isbn == req.isbn).first()
        if existing:
            raise HTTPException(status_code=400, detail="ISBN already exists")
    
    book = Book(
        title=req.title,
        author=req.author,
        isbn=req.isbn,
        category_id=req.category_id,
        total_copies=req.total_copies,
        available_copies=req.total_copies,
        published_year=req.published_year
    )
    db.add(book)
    db.commit()
    db.refresh(book)
    
    book.category_name = cat.name
    return book


@router.get("", response_model=List[BookResponse])
def list_books(
    skip: int = 0,
    limit: int = 10,
    title: Optional[str] = None,
    author: Optional[str] = None,
    category_id: Optional[int] = None,
    available_only: bool = False,
    db: Session = Depends(get_db)
):
    """
    List books with search and filter
    """
    query = db.query(Book)
    
    if title:
        query = query.filter(Book.title.ilike(f"%{title}%"))
    if author:
        query = query.filter(Book.author.ilike(f"%{author}%"))
    if category_id:
        query = query.filter(Book.category_id == category_id)
    if available_only:
        query = query.filter(Book.available_copies > 0)
    
    books = query.offset(skip).limit(limit).all()
    
    # Add category name
    for book in books:
        cat = db.query(Category).filter(Category.id == book.category_id).first()
        book.category_name = cat.name if cat else None
    
    return books


@router.get("/{book_id}", response_model=BookResponse)
def get_book(book_id: int, db: Session = Depends(get_db)):
    """
    Get single book
    """
    book = db.query(Book).filter(Book.id == book_id).first()
    if not book:
        raise HTTPException(status_code=404, detail="Book not found")
    
    cat = db.query(Category).filter(Category.id == book.category_id).first()
    book.category_name = cat.name if cat else None
    return book


@router.put("/{book_id}", response_model=BookResponse)
def update_book(book_id: int, req: BookUpdate, admin: User = Depends(get_admin_user), db: Session = Depends(get_db)):
    """
    Update book (admin only)
    """
    book = db.query(Book).filter(Book.id == book_id).first()
    if not book:
        raise HTTPException(status_code=404, detail="Book not found")
    
    if req.title:
        book.title = req.title
    if req.author:
        book.author = req.author
    if req.isbn:
        existing = db.query(Book).filter(Book.isbn == req.isbn, Book.id != book_id).first()
        if existing:
            raise HTTPException(status_code=400, detail="ISBN already exists")
        book.isbn = req.isbn
    if req.category_id:
        cat = db.query(Category).filter(Category.id == req.category_id).first()
        if not cat:
            raise HTTPException(status_code=400, detail="Category not found")
        book.category_id = req.category_id
    if req.total_copies:
        book.total_copies = req.total_copies
        # Recalculate available
        from models import Borrowing
        from enums import BorrowingStatus
        active_count = db.query(Borrowing).filter(
            Borrowing.book_id == book_id,
            Borrowing.status == BorrowingStatus.active
        ).count()
        book.available_copies = req.total_copies - active_count
    if req.published_year:
        book.published_year = req.published_year
    
    db.commit()
    db.refresh(book)
    
    cat = db.query(Category).filter(Category.id == book.category_id).first()
    book.category_name = cat.name if cat else None
    return book


@router.delete("/{book_id}")
def delete_book(book_id: int, admin: User = Depends(get_admin_user), db: Session = Depends(get_db)):
    """
    Delete book (admin only)
    """
    book = db.query(Book).filter(Book.id == book_id).first()
    if not book:
        raise HTTPException(status_code=404, detail="Book not found")
    
    # Check for active borrowings
    from models import Borrowing, Reservation
    from enums import BorrowingStatus, ReservationStatus
    
    active_borrow = db.query(Borrowing).filter(
        Borrowing.book_id == book_id,
        Borrowing.status == BorrowingStatus.active
    ).first()
    
    pending_res = db.query(Reservation).filter(
        Reservation.book_id == book_id,
        Reservation.status == ReservationStatus.pending
    ).first()
    
    if active_borrow or pending_res:
        raise HTTPException(status_code=400, detail="Book has active borrowings or pending reservations")
    
    db.delete(book)
    db.commit()
    return {"message": "Book deleted"}
