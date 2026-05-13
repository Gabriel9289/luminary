from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from database import Base, engine
import models  # noqa

from auth import router as auth_router
from posts import router as posts_router
from stories import router as stories_router
from interactions import router as interactions_router
from profiles import router as profiles_router

Base.metadata.create_all(bind=engine)

app = FastAPI(title="Luminary API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")

app.include_router(auth_router)
app.include_router(posts_router)
app.include_router(stories_router)
app.include_router(interactions_router)
app.include_router(profiles_router)

@app.get("/")
def root():
    return {"message": "Luminary API is running"}