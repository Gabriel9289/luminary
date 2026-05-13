
from sqlalchemy import (
    Column, Integer, String, Text, Boolean,
    ForeignKey, DateTime, UniqueConstraint
)
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from database import Base


# --- User ||||||||||||||----------------

class User(Base):
    __tablename__ = "users"

    id              = Column(Integer, primary_key=True, index=True)
    username        = Column(String(50),  unique=True, nullable=False, index=True)
    email           = Column(String(255), unique=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    display_name    = Column(String(100), nullable=True)
    bio             = Column(Text,        nullable=True)
    avatar_url      = Column(String(500), nullable=True)
    is_active       = Column(Boolean, default=True)
    created_at      = Column(DateTime(timezone=True), server_default=func.now())

    posts         = relationship("Post",    back_populates="owner",      cascade="all, delete-orphan")
    stories       = relationship("Story",   back_populates="owner",      cascade="all, delete-orphan")
    comments      = relationship("Comment", back_populates="author",     cascade="all, delete-orphan")
    likes         = relationship("Like",    back_populates="user",       cascade="all, delete-orphan")
    saves         = relationship("Save",    back_populates="user",       cascade="all, delete-orphan")
    sent_messages = relationship("Message", foreign_keys="Message.sender_id",
                                 back_populates="sender",   cascade="all, delete-orphan")
    recv_messages = relationship("Message", foreign_keys="Message.receiver_id",
                                 back_populates="receiver")
    following     = relationship("Follow",  foreign_keys="Follow.follower_id",
                                 back_populates="follower", cascade="all, delete-orphan")
    followers     = relationship("Follow",  foreign_keys="Follow.following_id",
                                 back_populates="following")


# --- Post ||||||||||||||----------------

class Post(Base):
    __tablename__ = "posts"

    id         = Column(Integer, primary_key=True, index=True)
    owner_id   = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    image_url  = Column(String(500), nullable=False)
    caption    = Column(Text,        nullable=True)
    location   = Column(String(200), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    owner    = relationship("User",    back_populates="posts")
    comments = relationship("Comment", back_populates="post", cascade="all, delete-orphan")
    likes    = relationship("Like",    back_populates="post", cascade="all, delete-orphan")
    saves    = relationship("Save",    back_populates="post", cascade="all, delete-orphan")
    hashtags = relationship("PostHashtag", back_populates="post", cascade="all, delete-orphan")


# --- Story ||||||||||||||---------------

class Story(Base):
    __tablename__ = "stories"

    id         = Column(Integer, primary_key=True, index=True)
    owner_id   = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    image_url  = Column(String(500), nullable=False)
    caption    = Column(String(200), nullable=True)
    # expires_at is set to created_at + 24 hours in the router
    expires_at = Column(DateTime(timezone=True), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    owner = relationship("User", back_populates="stories")


# --- Comment ||||||||||||||-------------

class Comment(Base):
    __tablename__ = "comments"

    id         = Column(Integer, primary_key=True, index=True)
    post_id    = Column(Integer, ForeignKey("posts.id",  ondelete="CASCADE"), nullable=False)
    author_id  = Column(Integer, ForeignKey("users.id",  ondelete="CASCADE"), nullable=False)
    body       = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    post   = relationship("Post", back_populates="comments")
    author = relationship("User", back_populates="comments")


# --- Like ||||||||||||||----------------

class Like(Base):
    __tablename__ = "likes"
    __table_args__ = (UniqueConstraint("user_id", "post_id", name="unique_like"),)

    id         = Column(Integer, primary_key=True, index=True)
    user_id    = Column(Integer, ForeignKey("users.id",  ondelete="CASCADE"), nullable=False)
    post_id    = Column(Integer, ForeignKey("posts.id",  ondelete="CASCADE"), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    user = relationship("User", back_populates="likes")
    post = relationship("Post", back_populates="likes")


# --- Save ||||||||||||||----------------

class Save(Base):
    __tablename__ = "saves"
    __table_args__ = (UniqueConstraint("user_id", "post_id", name="unique_save"),)

    id         = Column(Integer, primary_key=True, index=True)
    user_id    = Column(Integer, ForeignKey("users.id",  ondelete="CASCADE"), nullable=False)
    post_id    = Column(Integer, ForeignKey("posts.id",  ondelete="CASCADE"), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    user = relationship("User", back_populates="saves")
    post = relationship("Post", back_populates="saves")


# --- Follow ||||||||||||||--------------

class Follow(Base):
    __tablename__ = "follows"
    __table_args__ = (UniqueConstraint("follower_id", "following_id", name="unique_follow"),)

    id           = Column(Integer, primary_key=True, index=True)
    follower_id  = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    following_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    created_at   = Column(DateTime(timezone=True), server_default=func.now())

    follower  = relationship("User", foreign_keys=[follower_id],  back_populates="following")
    following = relationship("User", foreign_keys=[following_id], back_populates="followers")


# --- Hashtag ||||||||||||||-------------

class Hashtag(Base):
    __tablename__ = "hashtags"

    id  = Column(Integer, primary_key=True, index=True)
    tag = Column(String(100), unique=True, nullable=False, index=True)

    posts = relationship("PostHashtag", back_populates="hashtag",
                         cascade="all, delete-orphan")


class PostHashtag(Base):
    __tablename__ = "post_hashtags"

    id         = Column(Integer, primary_key=True, index=True)
    post_id    = Column(Integer, ForeignKey("posts.id",    ondelete="CASCADE"), nullable=False)
    hashtag_id = Column(Integer, ForeignKey("hashtags.id", ondelete="CASCADE"), nullable=False)

    post    = relationship("Post",    back_populates="hashtags")
    hashtag = relationship("Hashtag", back_populates="posts")


# --- Message ||||||||||||||-------------

class Message(Base):
    __tablename__ = "messages"

    id          = Column(Integer, primary_key=True, index=True)
    sender_id   = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    receiver_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    body        = Column(Text, nullable=False)
    is_read     = Column(Boolean, default=False)
    created_at  = Column(DateTime(timezone=True), server_default=func.now())

    sender   = relationship("User", foreign_keys=[sender_id],   back_populates="sent_messages")
    receiver = relationship("User", foreign_keys=[receiver_id], back_populates="recv_messages")
