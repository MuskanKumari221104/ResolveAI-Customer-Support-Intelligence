from fastapi import Header, HTTPException
from sqlalchemy.orm import Session
from .models import User

def current_user(x_user_id: int | None = Header(default=None), db: Session = None):
    if x_user_id is None:
        raise HTTPException(status_code=401, detail="Please log in first.")
    user = db.query(User).filter(User.id == x_user_id).first()
    if not user:
        raise HTTPException(status_code=401, detail="Invalid demo session.")
    return user
