from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime, timedelta, date
from models import User, Member, Book, Borrowing, Reservation, Fine, Category
from schemas import BorrowingResponse, BorrowingUpdate
from dependencies import get_db, get_current_user, get_admin_user
from enums import BorrowingStatus, ReservationStatus
from utils import calculate_fine

router = APIRouter(prefix="/borrowings", tags=["Borrowings"])


@router.post("", response_model=BorrowingResponse)
def borrow_book(req_book_id: int, req_due_date: date, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """
    Borrow a book (members only)
    """
    # Get member
    member = db.query(Member).filter(Member.user_id == current_user.id).first()
    if not member or not member.is_active:
        raise HTTPException(status_code=400, detail="Member is not active")
    
    # Get book
    book = db.query(Book).filter(Book.id == req_book_id).first()
    if not book:
        raise HTTPException(status_code=404, detail="Book not found")
    
    # Check availability
    if book.available_copies <= 0:
        raise HTTPException(status_code=400, detail="No copies available")
    
    # Create borrowing
    borrow = Borrowing(
        member_id=member.id,
        book_id=req_book_id,
        due_date=req_due_date,
        status=BorrowingStatus.active
    )
    db.add(borrow)
    
    # Decrement available copies
    book.available_copies -= 1
    
    # Check for pending reservation and fulfill
    pending_res = db.query(Reservation).filter(
        Reservation.book_id == req_book_id,
        Reservation.member_id == member.id,
        Reservation.status == ReservationStatus.pending
    ).first()
    if pending_res:
        pending_res.status = ReservationStatus.fulfilled
    
    db.commit()
    db.refresh(borrow)
    return borrow


@router.get("", response_model=List[BorrowingResponse])
def list_borrowings(
    skip: int = 0,
    limit: int = 10,
    member_id: Optional[int] = None,
    book_id: Optional[int] = None,
    status: Optional[BorrowingStatus] = None,
    admin: User = Depends(get_admin_user),
    db: Session = Depends(get_db)
):
    """
    List all borrowings (admin only)
    """
    query = db.query(Borrowing)
    
    if member_id:
        query = query.filter(Borrowing.member_id == member_id)
    if book_id:
        query = query.filter(Borrowing.book_id == book_id)
    if status:
        query = query.filter(Borrowing.status == status)
    
    borrows = query.offset(skip).limit(limit).all()
    return borrows


@router.get("/my-borrowings", response_model=List[BorrowingResponse])
def my_borrowings(
    status: Optional[BorrowingStatus] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get current user's borrowing history
    """
    member = db.query(Member).filter(Member.user_id == current_user.id).first()
    if not member:
        raise HTTPException(status_code=404, detail="Member not found")
    
    query = db.query(Borrowing).filter(Borrowing.member_id == member.id)
    if status:
        query = query.filter(Borrowing.status == status)
    
    borrows = query.all()
    return borrows


@router.get("/{borrow_id}", response_model=BorrowingResponse)
def get_borrowing(borrow_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """
    Get single borrowing (admin or self)
    """
    borrow = db.query(Borrowing).filter(Borrowing.id == borrow_id).first()
    if not borrow:
        raise HTTPException(status_code=404, detail="Borrowing not found")
    
    # Check authorization
    member = db.query(Member).filter(Member.user_id == current_user.id).first()
    is_self = member and borrow.member_id == member.id
    is_admin = current_user.role.value == "admin"
    
    if not (is_self or is_admin):
        raise HTTPException(status_code=403, detail="Not authorized")
    
    return borrow


@router.put("/{borrow_id}/return", response_model=BorrowingResponse)
def return_book(borrow_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """
    Return a book
    """
    borrow = db.query(Borrowing).filter(Borrowing.id == borrow_id).first()
    if not borrow:
        raise HTTPException(status_code=404, detail="Borrowing not found")
    
    if borrow.status != BorrowingStatus.active:
        raise HTTPException(status_code=400, detail="Borrowing is not active")
    
    # Check authorization
    member = db.query(Member).filter(Member.user_id == current_user.id).first()
    is_self = member and borrow.member_id == member.id
    is_admin = current_user.role.value == "admin"
    
    if not (is_self or is_admin):
        raise HTTPException(status_code=403, detail="Not authorized")
    
    # Update borrowing
    borrow.returned_at = datetime.now()
    borrow.status = BorrowingStatus.returned
    
    # Increment available copies
    book = db.query(Book).filter(Book.id == borrow.book_id).first()
    book.available_copies += 1
    
    # Calculate fine if overdue
    today = date.today()
    if today > borrow.due_date:
        days_overdue = (today - borrow.due_date).days
        cat = db.query(Category).filter(Category.id == book.category_id).first()
        fine_amount = calculate_fine(days_overdue, cat.daily_fine_amount)
        
        fine = Fine(
            borrowing_id=borrow.id,
            member_id=borrow.member_id,
            amount=fine_amount,
            is_paid=False
        )
        db.add(fine)
    
    # Fulfill oldest pending reservation
    oldest_res = db.query(Reservation).filter(
        Reservation.book_id == book.id,
        Reservation.status == ReservationStatus.pending
    ).order_by(Reservation.reserved_at).first()
    
    if oldest_res and book.available_copies > 0:
        oldest_res.status = ReservationStatus.fulfilled
    
    db.commit()
    db.refresh(borrow)
    return borrow
