from enum import Enum


class UserRole(str, Enum):
    admin = "admin"
    member = "member"


class BorrowingStatus(str, Enum):
    active = "active"
    returned = "returned"
    overdue = "overdue"


class ReservationStatus(str, Enum):
    pending = "pending"
    fulfilled = "fulfilled"
    cancelled = "cancelled"
