from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from models import User, Member, Borrowing
from schemas import MemberResponse, MemberUpdate
from dependencies import get_db, get_current_user, get_admin_user
from enums import BorrowingStatus

router = APIRouter(prefix="/members", tags=["Members"])


@router.get("", response_model=List[MemberResponse])
def list_members(skip: int = 0, limit: int = 10, is_active: bool = None, admin: User = Depends(get_admin_user), db: Session = Depends(get_db)):
    """
    List all members (admin only)
    """
    query = db.query(Member)
    if is_active is not None:
        query = query.filter(Member.is_active == is_active)
    members = query.offset(skip).limit(limit).all()
    return members


@router.get("/{member_id}", response_model=MemberResponse)
def get_member(member_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """
    Get single member (admin or self)
    """
    member = db.query(Member).filter(Member.id == member_id).first()
    if not member:
        raise HTTPException(status_code=404, detail="Member not found")
    
    # Check authorization
    is_self = member.user_id == current_user.id
    is_admin = current_user.role.value == "admin"
    
    if not (is_self or is_admin):
        raise HTTPException(status_code=403, detail="Not authorized")
    
    return member


@router.put("/{member_id}", response_model=MemberResponse)
def update_member(member_id: int, req: MemberUpdate, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """
    Update member info (admin or self)
    """
    member = db.query(Member).filter(Member.id == member_id).first()
    if not member:
        raise HTTPException(status_code=404, detail="Member not found")
    
    # Check authorization
    is_self = member.user_id == current_user.id
    is_admin = current_user.role.value == "admin"
    
    if not (is_self or is_admin):
        raise HTTPException(status_code=403, detail="Not authorized")
    
    if req.first_name:
        member.first_name = req.first_name
    if req.last_name:
        member.last_name = req.last_name
    if req.phone:
        member.phone = req.phone
    if req.is_active is not None:
        member.is_active = req.is_active
    
    db.commit()
    db.refresh(member)
    return member


@router.delete("/{member_id}")
def delete_member(member_id: int, admin: User = Depends(get_admin_user), db: Session = Depends(get_db)):
    """
    Delete or deactivate member (admin only)
    """
    member = db.query(Member).filter(Member.id == member_id).first()
    if not member:
        raise HTTPException(status_code=404, detail="Member not found")
    
    # Check for active borrowings
    active_borrowings = db.query(Borrowing).filter(
        Borrowing.member_id == member_id,
        Borrowing.status == BorrowingStatus.active
    ).first()
    
    if active_borrowings:
        raise HTTPException(status_code=400, detail="Member has active borrowings")
    
    db.delete(member)
    db.commit()
    return {"message": "Member deleted"}
