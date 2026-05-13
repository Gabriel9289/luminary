from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List

from database import get_db
from models import Comment, Post, User
from auth import get_current_user
from pydantic import BaseModel

router = APIRouter(tags=["Interactions"])


class CommentCreate(BaseModel):
    body: str


def serialize_comment(c: Comment) -> dict:
    return {
        "id":         c.id,
        "body":       c.body,
        "created_at": c.created_at.isoformat(),
        "author": {
            "id":           c.author.id,
            "username":     c.author.username,
            "display_name": c.author.display_name,
            "avatar_url":   c.author.avatar_url,
        }
    }


# --- Comments ||||||||||||||------------

@router.post("/posts/{post_id}/comments", status_code=201)
def add_comment(
    post_id:      int,
    data:         CommentCreate,
    db:           Session = Depends(get_db),
    current_user: User    = Depends(get_current_user)
):
    post = db.query(Post).filter(Post.id == post_id).first()
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")

    comment = Comment(
        post_id   = post_id,
        author_id = current_user.id,
        body      = data.body.strip()
    )
    db.add(comment)
    db.commit()
    db.refresh(comment)
    return serialize_comment(comment)


@router.get("/posts/{post_id}/comments")
def get_comments(post_id: int, db: Session = Depends(get_db),
                 current_user: User = Depends(get_current_user)):
    post = db.query(Post).filter(Post.id == post_id).first()
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")

    comments = (
        db.query(Comment)
        .filter(Comment.post_id == post_id)
        .order_by(Comment.created_at.asc())
        .all()
    )
    return [serialize_comment(c) for c in comments]


@router.delete("/comments/{comment_id}", status_code=204)
def delete_comment(
    comment_id:   int,
    db:           Session = Depends(get_db),
    current_user: User    = Depends(get_current_user)
):
    comment = db.query(Comment).filter(Comment.id == comment_id).first()
    if not comment:
        raise HTTPException(status_code=404, detail="Comment not found")
    if comment.author_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not your comment")
    db.delete(comment)
    db.commit()