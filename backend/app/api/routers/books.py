from fastapi import APIRouter, Depends, File, Query, UploadFile
from sqlalchemy.orm import Session

from app.api.dependencies import require_user
from app.api.schemas import BookRead, BorrowRecordRead, GenreList, HistoryRead, RatingRead, RatingWrite, UserRead
from app.application.services import CatalogService
from app.domain.models import User
from app.infrastructure.database import get_db

router = APIRouter(tags=["books"])


@router.get("/books")
def list_books(
    q: str | None = None,
    genre: list[str] | None = Query(default=None),
    sort: str = Query("title", pattern="^(title|date|rating)$"),
    page: int = Query(1, ge=1),
    page_size: int = Query(24, ge=1, le=100),
    db: Session = Depends(get_db),
):
    return CatalogService(db).list_books(q, page, page_size, genre, sort)


@router.get("/books/genres", response_model=GenreList)
def genres(db: Session = Depends(get_db)):
    return {"items": CatalogService(db).genres()}


@router.get("/books/{book_id}", response_model=BookRead)
def get_book(book_id: int, db: Session = Depends(get_db)):
    return CatalogService(db).get_book(book_id)


@router.post("/books/{book_id}/ratings", response_model=RatingRead)
def rate_book(book_id: int, payload: RatingWrite, user: User = Depends(require_user), db: Session = Depends(get_db)):
    return CatalogService(db).rate_book(user, book_id, payload.rating)


@router.post("/books/{book_id}/borrow", response_model=BorrowRecordRead, status_code=201)
def borrow_book(book_id: int, user: User = Depends(require_user), db: Session = Depends(get_db)):
    return CatalogService(db).borrow_book(user, book_id)


@router.get("/users/me/ratings", response_model=list[RatingRead])
def my_ratings(user: User = Depends(require_user), db: Session = Depends(get_db)):
    return CatalogService(db).user_ratings(user)


@router.get("/users/me/history", response_model=list[HistoryRead])
def my_history(user: User = Depends(require_user), db: Session = Depends(get_db)):
    return CatalogService(db).user_history(user)


@router.patch("/users/me/history/{record_id}/return", response_model=BorrowRecordRead)
def return_book(record_id: int, user: User = Depends(require_user), db: Session = Depends(get_db)):
    return CatalogService(db).return_book(user, record_id)


@router.post("/users/me/profile-picture", response_model=UserRead)
async def upload_profile_picture(
    file: UploadFile = File(...),
    user: User = Depends(require_user),
    db: Session = Depends(get_db),
):
    return await CatalogService(db).upload_profile_image(user, file)


@router.delete("/users/me/profile-picture", response_model=UserRead)
def remove_profile_picture(user: User = Depends(require_user), db: Session = Depends(get_db)):
    return CatalogService(db).remove_profile_image(user)
