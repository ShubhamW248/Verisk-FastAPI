from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from datetime import timedelta
from database import SessionLocal
from models import User, Member
from schemas import UserCreate, LoginRequest, TokenResponse, UserResponse
from utils import hash_password, verify_password, create_access_token
from enums import UserRole
from dependencies import get_db
from datetime import datetime

router = APIRouter(prefix="/auth", tags=["Auth"])


@router.post("/register", response_model=UserResponse)
def register(req: UserCreate, db: Session = Depends(get_db)):
    """
    Register a new user and create member profile
    """
    existing_user = db.query(User).filter(User.email == req.email).first()
    if existing_user:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    # Check if this is the first user - if yes, make them admin
    user_count = db.query(User).count()
    role = UserRole.admin if user_count == 0 else UserRole.member
    
    # Create user
    user = User(
        email=req.email,
        password_hash=hash_password(req.password),
        role=role
    )
    db.add(user)
    db.flush()
    
    # Create member
    member = Member(
        user_id=user.id,
        first_name=req.first_name,
        last_name=req.last_name,
        phone=req.phone
    )
    db.add(member)
    db.commit()
    db.refresh(user)
    
    return user


@router.post("/login", response_model=TokenResponse)
def login(req: LoginRequest, db: Session = Depends(get_db)):
    """
    Login with email and password, returns JWT token
    """
    user = db.query(User).filter(User.email == req.email).first()
    if not user or not verify_password(req.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    
    token = create_access_token(data={"user_id": user.id, "role": user.role})
    return {"access_token": token, "token_type": "bearer"}
