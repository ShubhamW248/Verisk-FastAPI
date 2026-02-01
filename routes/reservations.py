from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime, timedelta
from models import User, Member, Book, Reservation
from schemas import ReservationResponse, ReservationUpdate
from dependencies import get_db, get_current_user, get_admin_user
from enums import ReservationStatus

router = APIRouter(prefix="/reservations", tags=["Reservations"])


@router.post("", response_model=ReservationResponse)
def reserve_book(book_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """
    Reserve a book (members only)
    """
    # Get member
    member = db.query(Member).filter(Member.user_id == current_user.id).first()
    if not member or not member.is_active:
        raise HTTPException(status_code=400, detail="Member is not active")
    
    # Get book
    book = db.query(Book).filter(Book.id == book_id).first()
    if not book:
        raise HTTPException(status_code=404, detail="Book not found")
    
    # Check for duplicate pending reservation
    existing = db.query(Reservation).filter(
        Reservation.member_id == member.id,
        Reservation.book_id == book_id,
        Reservation.status == ReservationStatus.pending
    ).first()
    if existing:
        raise HTTPException(status_code=400, detail="Already have pending reservation for this book")
    
    # Create reservation
    expiry = datetime.now() + timedelta(days=3)
    res = Reservation(
        member_id=member.id,
        book_id=book_id,
        expiry_date=expiry,
        status=ReservationStatus.pending
    )
    db.add(res)
    db.commit()
    db.refresh(res)
    return res


@router.get("", response_model=List[ReservationResponse])
def list_reservations(
    skip: int = 0,
    limit: int = 10,
    member_id: Optional[int] = None,
    book_id: Optional[int] = None,
    status: Optional[ReservationStatus] = None,
    admin: User = Depends(get_admin_user),
    db: Session = Depends(get_db)
):
    """
    List all reservations (admin only)
    """
    query = db.query(Reservation)
    
    if member_id:
        query = query.filter(Reservation.member_id == member_id)
    if book_id:
        query = query.filter(Reservation.book_id == book_id)
    if status:
        query = query.filter(Reservation.status == status)
    
    ress = query.offset(skip).limit(limit).all()
    return ress


@router.get("/my-reservations", response_model=List[ReservationResponse])
def my_reservations(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get current user's reservations
    """
    member = db.query(Member).filter(Member.user_id == current_user.id).first()
    if not member:
        raise HTTPException(status_code=404, detail="Member not found")
    
    ress = db.query(Reservation).filter(Reservation.member_id == member.id).all()
    return ress


@router.get("/{res_id}", response_model=ReservationResponse)
def get_reservation(res_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """
    Get single reservation (admin or self)
    """
    res = db.query(Reservation).filter(Reservation.id == res_id).first()
    if not res:
        raise HTTPException(status_code=404, detail="Reservation not found")
    
    # Check authorization
    member = db.query(Member).filter(Member.user_id == current_user.id).first()
    is_self = member and res.member_id == member.id
    is_admin = current_user.role.value == "admin"
    
    if not (is_self or is_admin):
        raise HTTPException(status_code=403, detail="Not authorized")
    
    return res


@router.delete("/{res_id}")
def cancel_reservation(res_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """
    Cancel a reservation (admin or self)
    """
    res = db.query(Reservation).filter(Reservation.id == res_id).first()
    if not res:
        raise HTTPException(status_code=404, detail="Reservation not found")
    
    # Check authorization
    member = db.query(Member).filter(Member.user_id == current_user.id).first()
    is_self = member and res.member_id == member.id
    is_admin = current_user.role.value == "admin"
    
    if not (is_self or is_admin):
        raise HTTPException(status_code=403, detail="Not authorized")
    
    # Check status
    if res.status == ReservationStatus.cancelled:
        raise HTTPException(status_code=400, detail="Already cancelled")
    if res.status == ReservationStatus.fulfilled:
        raise HTTPException(status_code=400, detail="Already fulfilled, cannot cancel")
    
    res.status = ReservationStatus.cancelled
    db.commit()
    return {"message": "Reservation cancelled"}
