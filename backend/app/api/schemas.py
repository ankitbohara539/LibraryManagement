from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, EmailStr, Field

from app.domain.models import UserRole, UserStatus


class Page(BaseModel):
    total: int
    items: list


class TokenPair(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class UserCreate(BaseModel):
    name: str = Field(min_length=2, max_length=160)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class RefreshRequest(BaseModel):
    refresh_token: str


class UserRead(BaseModel):
    id: int
    name: str
    email: EmailStr
    role: UserRole
    status: UserStatus
    bio: str = ""
    location: str = ""
    profile_image_url: str = ""
    created_at: datetime

    model_config = {"from_attributes": True}


class UserUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=160)
    bio: str | None = Field(default=None, max_length=2000)
    location: str | None = Field(default=None, max_length=255)


class StatusUpdate(BaseModel):
    status: UserStatus


class BookCreate(BaseModel):
    isbn: str = Field(min_length=1, max_length=32)
    title: str = Field(min_length=1, max_length=512)
    author: str = ""
    publisher: str = ""
    publication_year: int | None = Field(default=None, ge=0, le=3000)
    genre: str = Field(default="General", max_length=120)
    description: str = ""
    image_url: str = ""


class BookUpdate(BaseModel):
    isbn: str | None = Field(default=None, min_length=1, max_length=32)
    title: str | None = Field(default=None, min_length=1, max_length=512)
    author: str | None = None
    publisher: str | None = None
    publication_year: int | None = Field(default=None, ge=0, le=3000)
    genre: str | None = Field(default=None, max_length=120)
    description: str | None = None
    image_url: str | None = None


class BookRead(BaseModel):
    id: int
    isbn: str
    title: str
    author: str
    publisher: str
    publication_year: int | None
    genre: str
    description: str
    image_url: str
    created_at: datetime | None = None
    updated_at: datetime | None = None

    model_config = {"from_attributes": True}


class RatingWrite(BaseModel):
    rating: int = Field(ge=1, le=10)


class RatingRead(BaseModel):
    id: int
    book: BookRead
    rating: int
    created_at: datetime

    model_config = {"from_attributes": True}


class HistoryRead(BaseModel):
    id: int
    book: BookRead
    borrowed_at: datetime
    returned_at: datetime | None
    updated_at: datetime

    model_config = {"from_attributes": True}


class Recommendation(BaseModel):
    book: BookRead
    hybrid_score: float
    content_score: float = 0
    collaborative_score: float = 0
    history_score: float = 0
    popularity_score: float = 0
    reason: str


class RecommendationResponse(BaseModel):
    cold_start: bool
    strategy: str
    items: list[Recommendation]


class BorrowRead(BaseModel):
    id: int
    user: UserRead
    book: BookRead
    borrowed_at: datetime
    returned_at: datetime | None
    updated_at: datetime
    status: str


class BorrowRecordRead(BaseModel):
    id: int
    book: BookRead
    borrowed_at: datetime
    returned_at: datetime | None
    updated_at: datetime
    status: str


class GenreList(BaseModel):
    items: list[str]
