from pydantic import BaseModel
from datetime import datetime, date
from typing import Optional
from enums import UserRole, BorrowingStatus, ReservationStatus


# --- USER SCHEMAS ---
class UserBase(BaseModel):
    email: str
    role: UserRole = UserRole.member


class UserCreate(UserBase):
    password: str
    first_name: str
    last_name: str
    phone: Optional[str] = None


class UserUpdate(BaseModel):
    email: Optional[str] = None
    role: Optional[UserRole] = None


class UserResponse(UserBase):
    id: int
    created_at: datetime

    class Config:
        from_attributes = True


# --- MEMBER SCHEMAS ---
class MemberBase(BaseModel):
    first_name: str
    last_name: str
    phone: Optional[str] = None


class MemberUpdate(BaseModel):
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    phone: Optional[str] = None
    is_active: Optional[bool] = None


class MemberResponse(MemberBase):
    id: int
    user_id: int
    membership_date: date
    is_active: bool

    class Config:
        from_attributes = True


# --- CATEGORY SCHEMAS ---
class CategoryBase(BaseModel):
    name: str
    description: Optional[str] = None
    daily_fine_amount: float = 1.0


class CategoryUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    daily_fine_amount: Optional[float] = None


class CategoryResponse(CategoryBase):
    id: int

    class Config:
        from_attributes = True


# --- BOOK SCHEMAS ---
class BookBase(BaseModel):
    title: str
    author: str
    isbn: Optional[str] = None
    category_id: int
    total_copies: int = 1
    published_year: Optional[int] = None


class BookUpdate(BaseModel):
    title: Optional[str] = None
    author: Optional[str] = None
    isbn: Optional[str] = None
    category_id: Optional[int] = None
    total_copies: Optional[int] = None
    published_year: Optional[int] = None


class BookResponse(BookBase):
    id: int
    available_copies: int
    created_at: datetime
    category_name: Optional[str] = None

    class Config:
        from_attributes = True


# --- BORROWING SCHEMAS ---
class BorrowingBase(BaseModel):
    book_id: int
    due_date: date


class BorrowingUpdate(BaseModel):
    due_date: Optional[date] = None


class BorrowingResponse(BaseModel):
    id: int
    member_id: int
    book_id: int
    borrowed_at: datetime
    due_date: date
    returned_at: Optional[datetime] = None
    status: BorrowingStatus

    class Config:
        from_attributes = True


# --- RESERVATION SCHEMAS ---
class ReservationBase(BaseModel):
    book_id: int


class ReservationUpdate(BaseModel):
    status: Optional[ReservationStatus] = None


class ReservationResponse(BaseModel):
    id: int
    member_id: int
    book_id: int
    reserved_at: datetime
    expiry_date: datetime
    status: ReservationStatus

    class Config:
        from_attributes = True


# --- FINE SCHEMAS ---
class FineBase(BaseModel):
    borrowing_id: int
    member_id: int
    amount: float


class FineResponse(BaseModel):
    id: int
    borrowing_id: int
    member_id: int
    amount: float
    is_paid: bool
    created_at: datetime

    class Config:
        from_attributes = True


# --- LOGIN SCHEMA ---
class LoginRequest(BaseModel):
    email: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str
