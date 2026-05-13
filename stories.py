from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, BackgroundTasks
from sqlalchemy.orm import Session
from datetime import datetime, timedelta, timezone
from typing import Optional
from dotenv import load_dotenv
import os

from database import get_db
from models import Story, User, Follow
from auth import get_current_user
from posts import process_and_save_image, BASE_DIR

load_dotenv()

BASE_URL   = os.getenv("BASE_URL", "http://127.0.0.1:8000")
UPLOAD_DIR = os.path.join(BASE_DIR, "uploads")

router = APIRouter(prefix="/stories", tags=["Stories"])


# --- Background task — purge expired stories ---->
# FastAPI runs this AFTER sending the response back to the client.
# The user doesn't wait for it — it runs silently in the background.
# We call it on every story upload so expired stories get cleaned up
# naturally over time without needing a separate cron job.

def purge_expired_stories(db: Session):
    now      = datetime.now(timezone.utc)
    expired  = db.query(Story).filter(Story.expires_at <= now).all()

    for story in expired:
        # Delete image file from disk
        try:
            filename = story.image_url.split("/uploads/")[-1]
            path     = os.path.join(UPLOAD_DIR, filename)
            if os.path.exists(path):
                os.remove(path)
        except Exception:
            pass
        db.delete(story)

    if expired:
        db.commit()


# --- Story serializer ||||||||||||||----

def serialize_story(story: Story) -> dict:
    return {
        "id":         story.id,
        "image_url":  story.image_url,
        "caption":    story.caption,
        "expires_at": story.expires_at.isoformat(),
        "created_at": story.created_at.isoformat(),
        "owner": {
            "id":           story.owner.id,
            "username":     story.owner.username,
            "display_name": story.owner.display_name,
            "avatar_url":   story.owner.avatar_url,
        }
    }


# --- Upload story ||||||||||||||--------

@router.post("/", status_code=201)
def upload_story(
    background_tasks: BackgroundTasks,
    file:             UploadFile       = File(...),
    caption:          Optional[str]    = Form(None),
    db:               Session          = Depends(get_db),
    current_user:     User             = Depends(get_current_user)
):
    image_url  = process_and_save_image(file, subfolder="stories")
    expires_at = datetime.now(timezone.utc) + timedelta(hours=24)

    story = Story(
        owner_id   = current_user.id,
        image_url  = image_url,
        caption    = caption,
        expires_at = expires_at,
    )
    db.add(story)
    db.commit()
    db.refresh(story)

    # Clean up expired stories after responding — user doesn't wait for this
    background_tasks.add_task(purge_expired_stories, db)

    return serialize_story(story)


# --- Get stories from people you follow ----------

@router.get("/feed")
def story_feed(
    db:           Session = Depends(get_db),
    current_user: User    = Depends(get_current_user)
):
    now = datetime.now(timezone.utc)

    following_ids = db.query(Follow.following_id).filter(
        Follow.follower_id == current_user.id
    ).subquery()

    stories = (
        db.query(Story)
        .filter(
            Story.owner_id.in_(following_ids),
            Story.expires_at > now           # only non-expired
        )
        .order_by(Story.created_at.desc())
        .all()
    )
    return [serialize_story(s) for s in stories]


# --- Get stories for a specific user ------------

@router.get("/user/{username}")
def user_stories(
    username: str,
    db:       Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    now  = datetime.now(timezone.utc)
    user = db.query(User).filter(User.username == username).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    stories = (
        db.query(Story)
        .filter(
            Story.owner_id  == user.id,
            Story.expires_at > now
        )
        .order_by(Story.created_at.asc())
        .all()
    )
    return [serialize_story(s) for s in stories]


# --- Delete story ||||||||||||||--------

@router.delete("/{story_id}", status_code=204)
def delete_story(
    story_id:     int,
    db:           Session = Depends(get_db),
    current_user: User    = Depends(get_current_user)
):
    story = db.query(Story).filter(Story.id == story_id).first()
    if not story:
        raise HTTPException(status_code=404, detail="Story not found")
    if story.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not your story")

    try:
        filename = story.image_url.split("/uploads/")[-1]
        path     = os.path.join(UPLOAD_DIR, filename)
        if os.path.exists(path):
            os.remove(path)
    except Exception:
        pass

    db.delete(story)
    db.commit()