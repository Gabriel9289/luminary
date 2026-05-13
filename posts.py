
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, BackgroundTasks
from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import Optional
from datetime import datetime
from dotenv import load_dotenv
import os, uuid, re

from PIL import Image  # Pillow

from database import get_db
from models import Post, Like, Save, Hashtag, PostHashtag, Follow, User, Comment
from auth import get_current_user, serialize_user

load_dotenv()

BASE_URL   = os.getenv("BASE_URL", "http://127.0.0.1:8000")
BASE_DIR   = os.path.dirname(os.path.abspath(__file__))
UPLOAD_DIR = os.path.join(BASE_DIR, "uploads")

# Create folders if they don't exist
os.makedirs(os.path.join(UPLOAD_DIR, "posts"),   exist_ok=True)
os.makedirs(os.path.join(UPLOAD_DIR, "stories"), exist_ok=True)

router = APIRouter(prefix="/posts", tags=["Posts"])


# --- Image processor ||||||||||||||-----
# This is the Pillow section — the most important new concept in this chapter.
#
# When a user uploads a photo we do three things:
#   1. Open the image with Pillow
#   2. Resize it so the longest side is max 1080px (Instagram does the same)
#   3. Save it as JPEG with quality=85 — good quality, much smaller file size
#
# This means a 4MB phone photo becomes ~200KB on the server.
# We return the public URL so the frontend can display it with an <img> tag.

def process_and_save_image(file: UploadFile, subfolder: str = "posts") -> str:
    if not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="File must be an image")

    filename  = f"{uuid.uuid4().hex}.jpg"        # always save as jpg
    save_path = os.path.join(UPLOAD_DIR, subfolder, filename)

    img = Image.open(file.file)

    # Convert to RGB — handles PNG with transparency, RGBA, palette mode etc.
    if img.mode != "RGB":
        img = img.convert("RGB")

    # Resize — keep aspect ratio, max 1080px on longest side
    max_size = 1080
    img.thumbnail((max_size, max_size), Image.LANCZOS)

    # Save compressed
    img.save(save_path, "JPEG", quality=85, optimize=True)

    return f"{BASE_URL}/uploads/{subfolder}/{filename}"


# --- Hashtag helpers ||||||||||||||-----

def extract_hashtags(text: str) -> list[str]:
    if not text:
        return []
    return list(set(tag.lower() for tag in re.findall(r"#(\w+)", text)))

def attach_hashtags(post: Post, tags: list[str], db: Session):
    for tag in tags:
        hashtag = db.query(Hashtag).filter(Hashtag.tag == tag).first()
        if not hashtag:
            hashtag = Hashtag(tag=tag)
            db.add(hashtag)
            db.flush()
        db.add(PostHashtag(post_id=post.id, hashtag_id=hashtag.id))


# --- Post serializer ||||||||||||||-----

def serialize_post(post: Post, db: Session, current_user_id: int = None) -> dict:
    like_count    = db.query(Like).filter(Like.post_id == post.id).count()
    comment_count = db.query(Comment).filter(Comment.post_id == post.id).count()

    liked = False
    saved = False

    if current_user_id:
        liked = db.query(Like).filter(
            Like.post_id == post.id,
            Like.user_id == current_user_id
        ).first() is not None

        saved = db.query(Save).filter(
            Save.post_id == post.id,
            Save.user_id == current_user_id
        ).first() is not None

    tags = [ph.hashtag.tag for ph in post.hashtags]

    return {
        "id":            post.id,
        "image_url":     post.image_url,
        "caption":       post.caption,
        "location":      post.location,
        "created_at":    post.created_at.isoformat(),
        "like_count":    like_count,
        "comment_count": comment_count,
        "liked":         liked,
        "saved":         saved,
        "hashtags":      tags,
        "owner": {
            "id":           post.owner.id,
            "username":     post.owner.username,
            "display_name": post.owner.display_name,
            "avatar_url":   post.owner.avatar_url,
        }
    }


# --- Upload post ||||||||||||||---------
# Note: when mixing file uploads with text fields in FastAPI,
# use Form() for text — not a Pydantic model.
# Pydantic models only work with JSON bodies.
# File uploads come as multipart/form-data, so text must use Form() too.

@router.post("/", status_code=201)
def upload_post(
    file:         UploadFile       = File(...),
    caption:      Optional[str]    = Form(None),
    location:     Optional[str]    = Form(None),
    db:           Session          = Depends(get_db),
    current_user: User             = Depends(get_current_user)
):
    image_url = process_and_save_image(file, subfolder="posts")

    post = Post(
        owner_id  = current_user.id,
        image_url = image_url,
        caption   = caption,
        location  = location,
    )
    db.add(post)
    db.commit()
    db.refresh(post)

    tags = extract_hashtags(caption or "")
    if tags:
        attach_hashtags(post, tags, db)
        db.commit()
        db.refresh(post)

    return serialize_post(post, db, current_user.id)


# --- Get single post ||||||||||||||-----

@router.get("/{post_id}")
def get_post(
    post_id:      int,
    db:           Session = Depends(get_db),
    current_user: User    = Depends(get_current_user)
):
    post = db.query(Post).filter(Post.id == post_id).first()
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")
    return serialize_post(post, db, current_user.id)


# --- Delete post ||||||||||||||---------

@router.delete("/{post_id}", status_code=204)
def delete_post(
    post_id:      int,
    db:           Session = Depends(get_db),
    current_user: User    = Depends(get_current_user)
):
    post = db.query(Post).filter(Post.id == post_id).first()
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")
    if post.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not your post")
 
    # Delete image file from disk
    try:
        filename = post.image_url.split("/uploads/")[-1]
        path     = os.path.join(UPLOAD_DIR, filename)
        if os.path.exists(path):
            os.remove(path)
    except Exception:
        pass

    db.delete(post)
    db.commit()


# --- Home feed ||||||||||||||-----------

@router.get("/feed/home")
def home_feed(
    skip:         int     = 0,
    limit:        int     = 12,
    db:           Session = Depends(get_db),
    current_user: User    = Depends(get_current_user)
):
    following_ids = db.query(Follow.following_id).filter(
        Follow.follower_id == current_user.id
    ).subquery()

    posts = (
        db.query(Post)
        .filter(Post.owner_id.in_(following_ids))
        .order_by(Post.created_at.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )
    return [serialize_post(p, db, current_user.id) for p in posts]


# --- Explore feed ||||||||||||||--------

@router.get("/feed/explore")
def explore_feed(
    skip:         int     = 0,
    limit:        int     = 12,
    db:           Session = Depends(get_db),
    current_user: User    = Depends(get_current_user)
):
    posts = (
        db.query(Post)
        .order_by(Post.created_at.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )
    return [serialize_post(p, db, current_user.id) for p in posts]


# --- Search by hashtag ||||||||||||||---

@router.get("/search/hashtag")
def search_hashtag(
    tag:          str,
    db:           Session = Depends(get_db),
    current_user: User    = Depends(get_current_user)
):
    hashtag = db.query(Hashtag).filter(Hashtag.tag == tag.lower().strip("#")).first()
    if not hashtag:
        return []

    posts = [ph.post for ph in hashtag.posts]
    posts.sort(key=lambda p: p.created_at, reverse=True)
    return [serialize_post(p, db, current_user.id) for p in posts]


# --- Like / Unlike ||||||||||||||-------

@router.post("/{post_id}/like")
def toggle_like(
    post_id:      int,
    db:           Session = Depends(get_db),
    current_user: User    = Depends(get_current_user)
):
    post = db.query(Post).filter(Post.id == post_id).first()
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")

    existing = db.query(Like).filter(
        Like.post_id == post_id,
        Like.user_id == current_user.id
    ).first()

    if existing:
        db.delete(existing)
        liked = False
    else:
        db.add(Like(user_id=current_user.id, post_id=post_id))
        liked = True

    db.commit()
    count = db.query(Like).filter(Like.post_id == post_id).count()
    return {"liked": liked, "like_count": count}


# --- Save / Unsave ||||||||||||||-------

@router.post("/{post_id}/save")
def toggle_save(
    post_id:      int,
    db:           Session = Depends(get_db),
    current_user: User    = Depends(get_current_user)
):
    post = db.query(Post).filter(Post.id == post_id).first()
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")

    existing = db.query(Save).filter(
        Save.post_id == post_id,
        Save.user_id == current_user.id
    ).first()

    if existing:
        db.delete(existing)
        saved = False
    else:
        db.add(Save(user_id=current_user.id, post_id=post_id))
        saved = True

    db.commit()
    return {"saved": saved}


# --- My saved posts ||||||||||||||------

@router.get("/me/saved")
def my_saved(
    db:           Session = Depends(get_db),
    current_user: User    = Depends(get_current_user)
):
    saves = (
        db.query(Save)
        .filter(Save.user_id == current_user.id)
        .order_by(Save.created_at.desc())
        .all()
    )
    return [serialize_post(s.post, db, current_user.id) for s in saves]


# --- Trending hashtags ||||||||||||||---

@router.get("/hashtags/trending")
def trending(db: Session = Depends(get_db)):
    results = (
        db.query(Hashtag.tag, func.count(PostHashtag.id).label("count"))
        .join(PostHashtag, PostHashtag.hashtag_id == Hashtag.id)
        .group_by(Hashtag.tag)
        .order_by(func.count(PostHashtag.id).desc())
        .limit(15)
        .all()
    )
    return [{"tag": r.tag, "count": r.count} for r in results]