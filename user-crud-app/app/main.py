import os
import shutil
import uuid
from typing import Optional

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .models import User, UserUpdate
from .storage import create_user as storage_create_user
from .storage import delete_user as storage_delete_user
from .storage import get_user as storage_get_user
from .storage import init_storage
from .storage import list_users as storage_list_users
from .storage import update_user as storage_update_user


BASE_DIR = os.path.dirname(__file__)
STATIC_DIR = os.path.join(BASE_DIR, "static")
UPLOADS_DIR = os.path.join(BASE_DIR, "uploads")

app = FastAPI(title="User CRUD App")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"] ,
    allow_headers=["*"] ,
)


@app.on_event("startup")
def _startup() -> None:
    os.makedirs(UPLOADS_DIR, exist_ok=True)
    init_storage()


@app.get("/api/users", response_model=list[User])
def list_users() -> list[User]:
    return storage_list_users()


@app.get("/api/users/{user_id}", response_model=User)

def get_user(user_id: int) -> User:
    user = storage_get_user(user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")
    return user


@app.post("/api/users", response_model=User)

def create_user(
    name: str = Form(...),
    email: str = Form(...),
    avatar: Optional[UploadFile] = File(default=None),
) -> User:
    avatar_url = None
    if avatar is not None:
        if avatar.content_type not in ("image/png", "image/jpeg", "image/webp", "image/gif"):
            raise HTTPException(status_code=400, detail="Avatar must be an image")
        ext = os.path.splitext(avatar.filename or "")[1].lower()
        if ext not in (".png", ".jpg", ".jpeg", ".webp", ".gif"):
            ext = ".png" if avatar.content_type == "image/png" else ".jpg"
        filename = f"{uuid.uuid4().hex}{ext}"
        dest_path = os.path.join(UPLOADS_DIR, filename)
        with open(dest_path, "wb") as f:
            shutil.copyfileobj(avatar.file, f)
        avatar_url = f"/uploads/{filename}"

    try:
        return storage_create_user(name=name, email=email, avatar_url=avatar_url)
    except ValueError as e:
        raise HTTPException(status_code=409, detail=str(e))


@app.put("/api/users/{user_id}", response_model=User)

def update_user(
    user_id: int,
    name: Optional[str] = Form(default=None),
    email: Optional[str] = Form(default=None),
    avatar: Optional[UploadFile] = File(default=None),
) -> User:
    patch = UserUpdate(name=name, email=email)

    new_avatar_url = None

    if avatar is not None:
        if avatar.content_type not in ("image/png", "image/jpeg", "image/webp", "image/gif"):
            raise HTTPException(status_code=400, detail="Avatar must be an image")
        ext = os.path.splitext(avatar.filename or "")[1].lower()
        if ext not in (".png", ".jpg", ".jpeg", ".webp", ".gif"):
            ext = ".png" if avatar.content_type == "image/png" else ".jpg"
        filename = f"{uuid.uuid4().hex}{ext}"
        dest_path = os.path.join(UPLOADS_DIR, filename)
        with open(dest_path, "wb") as f:
            shutil.copyfileobj(avatar.file, f)
        new_avatar_url = f"/uploads/{filename}"

    try:
        updated = storage_update_user(
            user_id=user_id,
            name=patch.name,
            email=str(patch.email) if patch.email is not None else None,
            avatar_url=new_avatar_url,
        )
    except ValueError as e:
        raise HTTPException(status_code=409, detail=str(e))

    if updated is None:
        raise HTTPException(status_code=404, detail="User not found")
    return updated


@app.delete("/api/users/{user_id}")

def delete_user(user_id: int) -> dict:
    ok = storage_delete_user(user_id)
    if not ok:
        raise HTTPException(status_code=404, detail="User not found")
    return {"ok": True}


@app.get("/healthz")

def healthz() -> dict:
    return {"ok": True}


# Mount static routes last so they don't shadow API routes.
app.mount("/uploads", StaticFiles(directory=UPLOADS_DIR), name="uploads")
app.mount("/", StaticFiles(directory=STATIC_DIR, html=True), name="static")
