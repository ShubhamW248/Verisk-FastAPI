from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from models import User, Category, Book
from schemas import CategoryResponse, CategoryUpdate, CategoryBase
from dependencies import get_db, get_admin_user

router = APIRouter(prefix="/categories", tags=["Categories"])


@router.post("", response_model=CategoryResponse)
def create_category(req: CategoryBase, admin: User = Depends(get_admin_user), db: Session = Depends(get_db)):
    """
    Create new category (admin only)
    """
    existing = db.query(Category).filter(Category.name == req.name).first()
    if existing:
        raise HTTPException(status_code=400, detail="Category name already exists")
    
    cat = Category(
        name=req.name,
        description=req.description,
        daily_fine_amount=req.daily_fine_amount
    )
    db.add(cat)
    db.commit()
    db.refresh(cat)
    return cat


@router.get("", response_model=List[CategoryResponse])
def list_categories(db: Session = Depends(get_db)):
    """
    List all categories
    """
    cats = db.query(Category).all()
    return cats


@router.get("/{cat_id}", response_model=CategoryResponse)
def get_category(cat_id: int, db: Session = Depends(get_db)):
    """
    Get single category
    """
    cat = db.query(Category).filter(Category.id == cat_id).first()
    if not cat:
        raise HTTPException(status_code=404, detail="Category not found")
    return cat


@router.put("/{cat_id}", response_model=CategoryResponse)
def update_category(cat_id: int, req: CategoryUpdate, admin: User = Depends(get_admin_user), db: Session = Depends(get_db)):
    """
    Update category (admin only)
    """
    cat = db.query(Category).filter(Category.id == cat_id).first()
    if not cat:
        raise HTTPException(status_code=404, detail="Category not found")
    
    if req.name:
        existing = db.query(Category).filter(Category.name == req.name, Category.id != cat_id).first()
        if existing:
            raise HTTPException(status_code=400, detail="Category name already exists")
        cat.name = req.name
    
    if req.description is not None:
        cat.description = req.description
    
    if req.daily_fine_amount:
        cat.daily_fine_amount = req.daily_fine_amount
    
    db.commit()
    db.refresh(cat)
    return cat


@router.delete("/{cat_id}")
def delete_category(cat_id: int, admin: User = Depends(get_admin_user), db: Session = Depends(get_db)):
    """
    Delete category (admin only)
    """
    cat = db.query(Category).filter(Category.id == cat_id).first()
    if not cat:
        raise HTTPException(status_code=404, detail="Category not found")
    
    # Check if any books use this category
    books = db.query(Book).filter(Book.category_id == cat_id).first()
    if books:
        raise HTTPException(status_code=400, detail="Category has books, cannot delete")
    
    db.delete(cat)
    db.commit()
    return {"message": "Category deleted"}
