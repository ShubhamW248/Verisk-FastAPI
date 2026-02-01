from sqlalchemy import Column, Integer, String, Boolean, DateTime, Date, Float, Enum, ForeignKey, UniqueConstraint
from sqlalchemy.orm import relationship
from datetime import datetime
from database import Base
from enums import UserRole, BorrowingStatus, ReservationStatus


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True)
    password_hash = Column(String)
    role = Column(Enum(UserRole), default=UserRole.member)
    created_at = Column(DateTime, default=datetime.now)

    member = relationship("Member", back_populates="user", uselist=False)


class Member(Base):
    __tablename__ = "members"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), unique=True)
    first_name = Column(String)
    last_name = Column(String)
    phone = Column(String, nullable=True)
    membership_date = Column(Date, default=datetime.today)
    is_active = Column(Boolean, default=True)

    user = relationship("User", back_populates="member")
    borrowings = relationship("Borrowing", back_populates="member", cascade="all, delete-orphan")
    reservations = relationship("Reservation", back_populates="member", cascade="all, delete-orphan")
    fines = relationship("Fine", back_populates="member", cascade="all, delete-orphan")


class Category(Base):
    __tablename__ = "categories"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, index=True)
    description = Column(String, nullable=True)
    daily_fine_amount = Column(Float, default=1.0)

    books = relationship("Book", back_populates="category")


class Book(Base):
    __tablename__ = "books"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, index=True)
    author = Column(String)
    isbn = Column(String, unique=True, nullable=True)
    category_id = Column(Integer, ForeignKey("categories.id"))
    total_copies = Column(Integer, default=1)
    available_copies = Column(Integer, default=1)
    published_year = Column(Integer, nullable=True)
    created_at = Column(DateTime, default=datetime.now)

    category = relationship("Category", back_populates="books")
    borrowings = relationship("Borrowing", back_populates="book", cascade="all, delete-orphan")
    reservations = relationship("Reservation", back_populates="book", cascade="all, delete-orphan")


class Borrowing(Base):
    __tablename__ = "borrowings"

    id = Column(Integer, primary_key=True, index=True)
    member_id = Column(Integer, ForeignKey("members.id"))
    book_id = Column(Integer, ForeignKey("books.id"))
    borrowed_at = Column(DateTime, default=datetime.now)
    due_date = Column(Date)
    returned_at = Column(DateTime, nullable=True)
    status = Column(Enum(BorrowingStatus), default=BorrowingStatus.active)

    member = relationship("Member", back_populates="borrowings")
    book = relationship("Book", back_populates="borrowings")
    fine = relationship("Fine", back_populates="borrowing", uselist=False, cascade="all, delete-orphan")


class Reservation(Base):
    __tablename__ = "reservations"

    id = Column(Integer, primary_key=True, index=True)
    member_id = Column(Integer, ForeignKey("members.id"))
    book_id = Column(Integer, ForeignKey("books.id"))
    reserved_at = Column(DateTime, default=datetime.now)
    expiry_date = Column(DateTime)
    status = Column(Enum(ReservationStatus), default=ReservationStatus.pending)

    member = relationship("Member", back_populates="reservations")
    book = relationship("Book", back_populates="reservations")


class Fine(Base):
    __tablename__ = "fines"

    id = Column(Integer, primary_key=True, index=True)
    borrowing_id = Column(Integer, ForeignKey("borrowings.id"), unique=True)
    member_id = Column(Integer, ForeignKey("members.id"))
    amount = Column(Float)
    is_paid = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.now)

    borrowing = relationship("Borrowing", back_populates="fine")
    member = relationship("Member", back_populates="fines")
