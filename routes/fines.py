from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List, Optional
from models import User, Member, Fine
from schemas import FineResponse
from dependencies import get_db, get_current_user, get_admin_user

router = APIRouter(prefix="/fines", tags=["Fines"])


@router.get("", response_model=List[FineResponse])
def list_fines(
    skip: int = 0,
    limit: int = 10,
    member_id: Optional[int] = None,
    is_paid: Optional[bool] = None,
    admin: User = Depends(get_admin_user),
    db: Session = Depends(get_db)
):
    """
    List all fines (admin only)
    """
    query = db.query(Fine)
    
    if member_id:
        query = query.filter(Fine.member_id == member_id)
    if is_paid is not None:
        query = query.filter(Fine.is_paid == is_paid)
    
    fines = query.offset(skip).limit(limit).all()
    return fines


@router.get("/my-fines", response_model=List[FineResponse])
def my_fines(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """
    Get current user's fines
    """
    member = db.query(Member).filter(Member.user_id == current_user.id).first()
    if not member:
        raise HTTPException(status_code=404, detail="Member not found")
    
    fines = db.query(Fine).filter(Fine.member_id == member.id).all()
    return fines


@router.get("/{fine_id}", response_model=FineResponse)
def get_fine(fine_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """
    Get single fine (admin or self)
    """
    fine = db.query(Fine).filter(Fine.id == fine_id).first()
    if not fine:
        raise HTTPException(status_code=404, detail="Fine not found")
    
    # Check authorization
    member = db.query(Member).filter(Member.user_id == current_user.id).first()
    is_self = member and fine.member_id == member.id
    is_admin = current_user.role.value == "admin"
    
    if not (is_self or is_admin):
        raise HTTPException(status_code=403, detail="Not authorized")
    
    return fine


@router.put("/{fine_id}/pay", response_model=FineResponse)
def pay_fine(fine_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """
    Mark fine as paid
    """
    fine = db.query(Fine).filter(Fine.id == fine_id).first()
    if not fine:
        raise HTTPException(status_code=404, detail="Fine not found")
    
    # Check authorization
    member = db.query(Member).filter(Member.user_id == current_user.id).first()
    is_self = member and fine.member_id == member.id
    
    if not is_self:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    if fine.is_paid:
        raise HTTPException(status_code=400, detail="Fine already paid")
    
    fine.is_paid = True
    db.commit()
    db.refresh(fine)
    return fine
