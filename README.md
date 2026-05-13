# Luminary 📸

A full-stack Instagram-inspired photo sharing platform built with FastAPI and PostgreSQL.

![Python](https://img.shields.io/badge/Python-3.11-blue?logo=python)
![FastAPI](https://img.shields.io/badge/FastAPI-0.111-009688?logo=fastapi)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-336791?logo=postgresql)
![Pillow](https://img.shields.io/badge/Pillow-10.3-ec4899)
![JavaScript](https://img.shields.io/badge/JavaScript-ES6-f7df1e?logo=javascript)

## Features

- JWT authentication — register, login, protected routes
- Photo upload with server-side compression via Pillow
- Image resized to max 1080px, saved as optimised JPEG
- Stories with 24-hour auto-expiry
- Background task cleanup — expired stories purged silently
- Home feed — posts from people you follow
- Explore feed — all posts
- Like & unlike posts
- Save & unsave posts
- Comments — post and delete your own
- Hashtag extraction from captions — automatic
- Hashtag search and trending hashtags
- Follow / unfollow users
- User profiles with post grid
- Followers & following lists with modal
- Edit profile — display name, bio, avatar
- Direct messages between users
- Dark mode / light mode toggle
- Responsive design

## Tech Stack

| Layer | Technology |
|---|---|
| Backend | Python, FastAPI, SQLAlchemy ORM |
| Database | PostgreSQL |
| Image Processing | Pillow (resize, compress, convert) |
| Auth | JWT (python-jose), bcrypt (passlib) |
| Background Tasks | FastAPI BackgroundTasks |
| Frontend | HTML5, CSS3, Vanilla JavaScript |
| Server | Uvicorn |

## Project Structure

```
luminary/
├── backend/
│   ├── main.py           # App entry, router registration, static files
│   ├── database.py       # SQLAlchemy engine, session, Base
│   ├── models.py         # All 10 database models
│   ├── auth.py           # Register, login, JWT, profile update
│   ├── posts.py          # Upload, feed, search, like, save, hashtags
│   ├── stories.py        # Upload, feed, expiry, background purge
│   ├── interactions.py   # Comments CRUD
│   ├── profiles.py       # Follow, profile, DMs, suggestions
│   ├── uploads/
│   │   ├── posts/        # Uploaded post images
│   │   └── stories/      # Uploaded story images
│   ├── .env.example
│   └── requirements.txt
└── frontend/
    ├── index.html        # Feed, stories bar, upload modal
    ├── login.html        # Register + login
    ├── post.html         # Post detail + comments
    ├── profile.html      # Profile grid + edit + followers
    └── static/
        ├── css/main.css
        └── js/api.js
```

## API Endpoints

### Auth
| Method | Endpoint | Description |
|---|---|---|
| POST | `/auth/register` | Create account |
| POST | `/auth/login` | Login, returns JWT + user |
| GET | `/auth/me` | Current user |
| PATCH | `/auth/me` | Update display name and bio |
| POST | `/auth/me/avatar` | Upload avatar |

### Posts
| Method | Endpoint | Description |
|---|---|---|
| POST | `/posts/` | Upload post (multipart) |
| GET | `/posts/{id}` | Get single post |
| DELETE | `/posts/{id}` | Delete your post |
| GET | `/posts/feed/home` | Posts from followed users |
| GET | `/posts/feed/explore` | All posts |
| GET | `/posts/search/hashtag?tag=` | Posts by hashtag |
| POST | `/posts/{id}/like` | Like / unlike toggle |
| POST | `/posts/{id}/save` | Save / unsave toggle |
| GET | `/posts/me/saved` | My saved posts |
| GET | `/posts/hashtags/trending` | Top 15 trending hashtags |

### Stories
| Method | Endpoint | Description |
|---|---|---|
| POST | `/stories/` | Upload story (24h expiry) |
| GET | `/stories/feed` | Stories from followed users |
| GET | `/stories/user/{username}` | Stories for a user |
| DELETE | `/stories/{id}` | Delete your story |

### Interactions
| Method | Endpoint | Description |
|---|---|---|
| POST | `/posts/{id}/comments` | Add comment |
| GET | `/posts/{id}/comments` | Get comments |
| DELETE | `/comments/{id}` | Delete your comment |

### Profiles
| Method | Endpoint | Description |
|---|---|---|
| GET | `/users/{username}` | Profile with counts |
| GET | `/users/{username}/posts` | User's posts |
| POST | `/users/{username}/follow` | Follow / unfollow toggle |
| GET | `/users/{username}/followers` | Followers list |
| GET | `/users/{username}/following` | Following list |
| GET | `/users/suggestions/follow` | Follow suggestions |
| GET | `/users/{username}/messages` | Get DMs with user |
| POST | `/users/{username}/messages` | Send DM |

## Getting Started

```bash
# 1. Clone
git clone https://github.com/Gabriel9289/luminary.git
cd luminary/backend

# 2. Virtual environment
python -m venv venv
venv\Scripts\activate

# 3. Install
pip install -r requirements.txt

# 4. Configure
cp .env.example .env
# Edit .env with your credentials

# 5. Create database
# In PostgreSQL: CREATE DATABASE luminary;

# 6. Run
uvicorn main:app --reload
```

Open `http://127.0.0.1:8000/docs` for API docs.
Open `frontend/index.html` to use the app.

## How Image Processing Works

Every uploaded photo goes through Pillow before being saved:

1. Open the file with `Image.open()`
2. Convert to RGB — handles PNG transparency, RGBA, palette images
3. Resize to max 1080px on the longest side, preserving aspect ratio
4. Save as JPEG at quality 85 with optimisation

A 4MB phone photo becomes ~150–300KB on the server.

## Database Models

`User` · `Post` · `Story` · `Comment` · `Like` · `Save` · `Follow` · `Hashtag` · `PostHashtag` · `Message`

## Author

**Gabriel** — Pretoria, South Africa
Self-taught backend developer · Python · FastAPI · PostgreSQL · Pillow
[GitHub](https://github.com/Gabriel9289)