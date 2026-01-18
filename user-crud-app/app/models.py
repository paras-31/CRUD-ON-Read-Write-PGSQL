from typing import Optional

from pydantic import BaseModel, EmailStr, Field


class User(BaseModel):
    id: int
    name: str
    email: EmailStr
    avatar_url: Optional[str] = None


class UserCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    email: EmailStr


class UserUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=200)
    email: Optional[EmailStr] = None
