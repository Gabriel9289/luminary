from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional
import shutil, uuid, os

from database import get_db
from models import User, Post, Follow, Save
from auth import get_current_user, serialize_user
from posts import serialize_post, BASE_DIR, BASE_URL

class MessageCreate(BaseModel):
    body:str

router = APIRouter(prefix="/users", tags=["Profiles"])

UPLOAD_DIR = os.path.join(BASE_DIR, "uploads")


# --- Get profile ||||||||||||||---------

@router.get("/{username}")
def get_profile(
    username:     str,
    db:           Session = Depends(get_db),
    current_user: User    = Depends(get_current_user)
):
    user = db.query(User).filter(User.username == username).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return serialize_user(user, db, current_user.id)


# --- Get user posts ||||||||||||||------

@router.get("/{username}/posts")
def get_user_posts(
    username:     str,
    db:           Session = Depends(get_db),
    current_user: User    = Depends(get_current_user)
):
    user = db.query(User).filter(User.username == username).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    posts = (
        db.query(Post)
        .filter(Post.owner_id == user.id)
        .order_by(Post.created_at.desc())
        .all()
    )
    return [serialize_post(p, db, current_user.id) for p in posts]


# --- Follow / Unfollow ||||||||||||||---

@router.post("/{username}/follow")
def toggle_follow(
    username:     str,
    db:           Session = Depends(get_db),
    current_user: User    = Depends(get_current_user)
):
    target = db.query(User).filter(User.username == username).first()
    if not target:
        raise HTTPException(status_code=404, detail="User not found")
    if target.id == current_user.id:
        raise HTTPException(status_code=400, detail="You cannot follow yourself")

    existing = db.query(Follow).filter(
        Follow.follower_id  == current_user.id,
        Follow.following_id == target.id
    ).first()

    if existing:
        db.delete(existing)
        following = False
    else:
        db.add(Follow(follower_id=current_user.id, following_id=target.id))
        following = True

    db.commit()

    follower_count = db.query(Follow).filter(
        Follow.following_id == target.id
    ).count()

    return {
        "following":      following,
        "follower_count": follower_count,
        "message": f"Following @{username}" if following else f"Unfollowed @{username}"
    }


# --- Followers list ||||||||||||||------

@router.get("/{username}/followers")
def get_followers(
    username:     str,
    db:           Session = Depends(get_db),
    current_user: User    = Depends(get_current_user)
):
    user = db.query(User).filter(User.username == username).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    follows = db.query(Follow).filter(Follow.following_id == user.id).all()
    return [serialize_user(f.follower, db, current_user.id) for f in follows]


# --- Following list ||||||||||||||------

@router.get("/{username}/following")
def get_following(
    username:     str,
    db:           Session = Depends(get_db),
    current_user: User    = Depends(get_current_user)
):
    user = db.query(User).filter(User.username == username).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    follows = db.query(Follow).filter(Follow.follower_id == user.id).all()
    return [serialize_user(f.following, db, current_user.id) for f in follows]


# --- Suggestions ||||||||||||||--------

@router.get("/suggestions/follow")
def suggestions(
    db:           Session = Depends(get_db),
    current_user: User    = Depends(get_current_user)
):
    already_following = db.query(Follow.following_id).filter(
        Follow.follower_id == current_user.id
    ).subquery()

    users = (
        db.query(User)
        .filter(
            User.id != current_user.id,
            User.id.not_in(already_following)
        )
        .order_by(User.created_at.desc())
        .limit(6)
        .all()
    )
    return [serialize_user(u, db, current_user.id) for u in users]


# --- Update avatar ||||||||||||||-------

@router.post("/me/avatar")
def update_avatar(
    file:         UploadFile = File(...),
    db:           Session    = Depends(get_db),
    current_user: User       = Depends(get_current_user)
):
    if not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="File must be an image")

    ext      = file.filename.split(".")[-1].lower()
    filename = f"avatar_{current_user.id}_{uuid.uuid4().hex[:8]}.{ext}"
    path     = os.path.join(UPLOAD_DIR, "posts", filename)

    with open(path, "wb") as f:
        shutil.copyfileobj(file.file, f)

    current_user.avatar_url = f"{BASE_URL}/uploads/posts/{filename}"
    db.commit()
    return {"avatar_url": current_user.avatar_url}


# --- Direct messages ||||||||||||||----

@router.get("/{username}/messages")
def get_messages(
    username:     str,
    db:           Session = Depends(get_db),
    current_user: User    = Depends(get_current_user)
):
    from models import Message
    other = db.query(User).filter(User.username == username).first()
    if not other:
        raise HTTPException(status_code=404, detail="User not found")

    messages = (
        db.query(Message)
        .filter(
            ((Message.sender_id   == current_user.id) & (Message.receiver_id == other.id)) |
            ((Message.sender_id   == other.id)         & (Message.receiver_id == current_user.id))
        )
        .order_by(Message.created_at.asc())
        .all()
    )
    return [
        {
            "id":         m.id,
            "body":       m.body,
            "is_read":    m.is_read,
            "created_at": m.created_at.isoformat(),
            "from_me":    m.sender_id == current_user.id,
            "sender": {
                "username":   m.sender.username,
                "avatar_url": m.sender.avatar_url,
            }
        }
        for m in messages
    ]


@router.post("/{username}/messages", status_code=201)
def send_message(
    username:     str,
    data:         MessageCreate,
    db:           Session = Depends(get_db),
    current_user: User    = Depends(get_current_user)
):
    from models import Message
    other = db.query(User).filter(User.username == username).first()
    if not other:
        raise HTTPException(status_code=404, detail="User not found")
    if not data.body.strip():
        raise HTTPException(status_code=400, detail="Message cannot be empty")

    msg = Message(
        sender_id   = current_user.id,
        receiver_id = other.id,
        body        = data.body.strip()
    )
    db.add(msg)
    db.commit()
    db.refresh(msg)

    return {
        "id":         msg.id,
        "body":       msg.body,
        "is_read":    msg.is_read,
        "created_at": msg.created_at.isoformat(),
        "from_me":    True,
    }