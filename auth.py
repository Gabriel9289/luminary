
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from jose import JWTError, jwt
from passlib.context import CryptContext
from pydantic import BaseModel
from datetime import datetime, timedelta
from typing import Optional
from dotenv import load_dotenv
import os, shutil, uuid

from database import get_db
from models import User

load_dotenv()

SECRET_KEY                  = os.getenv("SECRET_KEY")
ALGORITHM                   = os.getenv("ALGORITHM", "HS256")
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", 60))
BASE_URL                    = os.getenv("BASE_URL", "http://127.0.0.1:8000")

router       = APIRouter(prefix="/auth", tags=["Auth"])
pwd_context  = CryptContext(schemes=["bcrypt"], deprecated="auto")
http_bearer  = HTTPBearer()


# --- Schemas ||||||||||||||-------------

class RegisterData(BaseModel):
    username:     str
    email:        str
    password:     str
    display_name: Optional[str] = None

class LoginData(BaseModel):
    email:    str
    password: str


# --- Helpers ||||||||||||||-------------

def hash_password(password: str) -> str:
    return pwd_context.hash(password)

def verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain, hashed)

def create_access_token(data: dict) -> str:
    to_encode = data.copy()
    expire    = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(http_bearer),
    db: Session = Depends(get_db)
) -> User:
    err = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or expired token"
    )
    try:
        payload = jwt.decode(credentials.credentials, SECRET_KEY, algorithms=[ALGORITHM])
        user_id = payload.get("sub")
        if not user_id:
            raise err
    except JWTError:
        raise err

    user = db.query(User).filter(User.id == int(user_id)).first()
    if not user:
        raise err
    return user

def serialize_user(user: User, db: Session, current_user_id: int = None) -> dict:
    from models import Follow
    followers  = db.query(Follow).filter(Follow.following_id == user.id).count()
    following  = db.query(Follow).filter(Follow.follower_id  == user.id).count()
    post_count = db.query(__import__("models").Post).filter(
        __import__("models").Post.owner_id == user.id
    ).count()

    is_following = False
    if current_user_id and current_user_id != user.id:
        is_following = db.query(Follow).filter(
            Follow.follower_id  == current_user_id,
            Follow.following_id == user.id
        ).first() is not None

    return {
        "id":             user.id,
        "username":       user.username,
        "display_name":   user.display_name,
        "bio":            user.bio,
        "avatar_url":     user.avatar_url,
        "follower_count": followers,
        "following_count":following,
        "post_count":     post_count,
        "is_following":   is_following,
        "joined":         user.created_at.isoformat(),
    }


# --- Routes ||||||||||||||--------------

@router.post("/register", status_code=201)
def register(data: RegisterData, db: Session = Depends(get_db)):
    if db.query(User).filter(User.email == data.email).first():
        raise HTTPException(status_code=400, detail="Email already registered")
    if db.query(User).filter(User.username == data.username).first():
        raise HTTPException(status_code=400, detail="Username already taken")

    user = User(
        username        = data.username.strip(),
        email           = data.email.strip(),
        hashed_password = hash_password(data.password),
        display_name    = data.display_name or data.username,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return serialize_user(user, db)


@router.post("/login")
def login(data: LoginData, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == data.email).first()
    if not user or not verify_password(data.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid email or password")

    token = create_access_token({"sub": str(user.id)})
    return {
        "access_token": token,
        "token_type":   "bearer",
        "user":         serialize_user(user, db, user.id)
    }


@router.get("/me")
def me(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return serialize_user(current_user, db, current_user.id)


@router.patch("/me")
def update_profile(
    display_name: Optional[str] = None,
    bio:          Optional[str] = None,
    db:           Session = Depends(get_db),
    current_user: User    = Depends(get_current_user)
):
    if display_name is not None:
        current_user.display_name = display_name
    if bio is not None:
        current_user.bio = bio
    db.commit()
    db.refresh(current_user)
    return serialize_user(current_user, db, current_user.id)


@router.post("/me/avatar")
def upload_avatar(
    file:         UploadFile = File(...),
    db:           Session    = Depends(get_db),
    current_user: User       = Depends(get_current_user)
):
    # Only allow images
    if not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="File must be an image")

    ext      = file.filename.split(".")[-1].lower()
    filename = f"avatar_{current_user.id}_{uuid.uuid4().hex[:8]}.{ext}"
    path     = f"uploads/posts/{filename}"

    with open(path, "wb") as f:
        shutil.copyfileobj(file.file, f)

    current_user.avatar_url = f"{BASE_URL}/uploads/posts/{filename}"
    db.commit()
    return {"avatar_url": current_user.avatar_url}
