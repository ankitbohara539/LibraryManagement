from fastapi import APIRouter, Depends, File, Query, Request, UploadFile
from sqlalchemy.orm import Session

from app.api.dependencies import require_admin
from app.api.schemas import BookCreate, BookRead, BookUpdate, BorrowRead, StatusUpdate, UserRead
from app.application.services import AdminService
from app.domain.models import User
from app.infrastructure.database import get_db

router = APIRouter(prefix="/admin", tags=["admin"], dependencies=[Depends(require_admin)])


@router.get("/stats")
def stats(db: Session = Depends(get_db)):
    return AdminService(db).stats()


@router.get("/users")
def users(page: int = Query(1, ge=1), page_size: int = Query(24, ge=1, le=100), db: Session = Depends(get_db)):
    return AdminService(db).users(page, page_size)


@router.patch("/users/{user_id}/status", response_model=UserRead)
def set_user_status(user_id: int, payload: StatusUpdate, db: Session = Depends(get_db)):
    return AdminService(db).set_status(user_id, payload.status)


@router.post("/books", response_model=BookRead, status_code=201)
def create_book(payload: BookCreate, db: Session = Depends(get_db)):
    return AdminService(db).create_book(payload)


@router.patch("/books/{book_id}", response_model=BookRead)
def update_book(book_id: int, payload: BookUpdate, db: Session = Depends(get_db)):
    return AdminService(db).update_book(book_id, payload)


@router.delete("/books/{book_id}", status_code=204)
def delete_book(book_id: int, db: Session = Depends(get_db)):
    AdminService(db).soft_delete_book(book_id)


@router.get("/borrows")
def borrow_records(
    q: str | None = None,
    status: str | None = Query(default=None, pattern="^(active|returned)$"),
    page: int = Query(1, ge=1),
    page_size: int = Query(24, ge=1, le=100),
    db: Session = Depends(get_db),
):
    return AdminService(db).borrow_records(q, status, page, page_size)


@router.patch("/borrows/{record_id}/return")
def return_borrow_record(record_id: int, db: Session = Depends(get_db)):
    return AdminService(db).return_borrow_record(record_id)


@router.post("/import")
async def import_books(file: UploadFile = File(...), db: Session = Depends(get_db)):
    return await AdminService(db).import_books_csv(file)


@router.post("/recommendations/rebuild")
def rebuild_recommendations(request: Request):
    request.app.state.recommender.rebuild()
    return {"status": "rebuilt"}
