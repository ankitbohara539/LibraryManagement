from __future__ import annotations

import csv
from io import BytesIO
import uuid
from datetime import datetime, timedelta
from pathlib import Path

from fastapi import HTTPException, UploadFile, status
from sqlalchemy import and_, func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from app.api.schemas import BookCreate, BookUpdate, UserCreate, UserUpdate
from app.domain.models import Book, BorrowHistory, Rating, RefreshToken, User, UserRole
from app.domain.models import UserStatus
from app.infrastructure.config import BACKEND_DIR, ROOT_DIR, get_settings
from app.infrastructure.security import (
    create_access_token,
    create_refresh_token,
    hash_password,
    hash_token,
    verify_password,
)


def paginate(query, db: Session, page: int, page_size: int):
    page = max(page, 1)
    page_size = min(max(page_size, 1), 100)
    total = db.scalar(select(func.count()).select_from(query.subquery())) or 0
    items = db.scalars(query.offset((page - 1) * page_size).limit(page_size)).all()
    return {"total": total, "items": items}


class AuthService:
    def __init__(self, db: Session):
        self.db = db

    def register(self, data: UserCreate) -> User:
        existing = self.db.scalar(select(User).where(User.email == data.email.lower()))
        if existing:
            raise HTTPException(status.HTTP_409_CONFLICT, "Email is already registered")
        user = User(name=data.name, email=data.email.lower(), password_hash=hash_password(data.password))
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)
        return user

    def login(self, email: str, password: str):
        user = self.db.scalar(select(User).where(User.email == email.lower()))
        if user is None or not verify_password(password, user.password_hash):
            raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid email or password")
        if user.status != UserStatus.ACTIVE:
            raise HTTPException(status.HTTP_403_FORBIDDEN, "User account is suspended")
        return self.issue_tokens(user)

    def issue_tokens(self, user: User):
        token, token_hash = create_refresh_token()
        settings = get_settings()
        refresh = RefreshToken(
            user_id=user.id,
            token_hash=token_hash,
            expires_at=datetime.utcnow() + timedelta(days=settings.refresh_token_days),
        )
        self.db.add(refresh)
        self.db.commit()
        return {
            "access_token": create_access_token(str(user.id), user.role.value),
            "refresh_token": token,
            "token_type": "bearer",
        }

    def refresh(self, refresh_token: str):
        token_hash = hash_token(refresh_token)
        stored = self.db.scalar(select(RefreshToken).where(RefreshToken.token_hash == token_hash))
        if stored is None or stored.revoked_at is not None or stored.expires_at <= datetime.utcnow():
            raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid refresh token")
        user = self.db.get(User, stored.user_id)
        if user is None:
            raise HTTPException(status.HTTP_401_UNAUTHORIZED, "User not found")
        if user.status != UserStatus.ACTIVE:
            stored.revoked_at = datetime.utcnow()
            self.db.commit()
            raise HTTPException(status.HTTP_403_FORBIDDEN, "User account is suspended")
        stored.revoked_at = datetime.utcnow()
        self.db.commit()
        return self.issue_tokens(user)

    def logout(self, refresh_token: str):
        stored = self.db.scalar(select(RefreshToken).where(RefreshToken.token_hash == hash_token(refresh_token)))
        if stored and stored.revoked_at is None:
            stored.revoked_at = datetime.utcnow()
            self.db.commit()


class CatalogService:
    def __init__(self, db: Session):
        self.db = db

    def list_books(
        self,
        search: str | None,
        page: int,
        page_size: int,
        genres: list[str] | None = None,
        sort: str = "title",
    ):
        query = select(Book).where(Book.is_deleted.is_(False))
        if search:
            term = f"%{search}%"
            query = query.where(
                or_(Book.title.like(term), Book.author.like(term), Book.genre.like(term), Book.isbn.like(term))
            )
        if genres:
            query = query.where(Book.genre.in_(genres))
        sort_map = {
            "title": Book.title.asc(),
            "date": Book.created_at.desc(),
            "rating": func.coalesce(func.avg(Rating.rating), 0).desc(),
        }
        if sort == "rating":
            query = query.outerjoin(Rating).group_by(Book.id)
        query = query.order_by(sort_map.get(sort, Book.title.asc()))
        result = paginate(query, self.db, page, page_size)
        result["items"] = [serialize_book(book) for book in result["items"]]
        return result

    def genres(self):
        rows = self.db.execute(
            select(Book.genre).where(Book.is_deleted.is_(False), Book.genre != "").distinct().order_by(Book.genre)
        ).all()
        return [genre for (genre,) in rows]

    def get_book(self, book_id: int) -> Book:
        book = self.db.get(Book, book_id)
        if book is None or book.is_deleted:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Book not found")
        return book

    def rate_book(self, user: User, book_id: int, rating_value: int) -> Rating:
        self.get_book(book_id)
        rating = self.db.scalar(select(Rating).where(Rating.user_id == user.id, Rating.book_id == book_id))
        if rating:
            rating.rating = rating_value
        else:
            rating = Rating(user_id=user.id, book_id=book_id, rating=rating_value)
            self.db.add(rating)
        self.db.commit()
        return self.db.scalar(
            select(Rating).options(joinedload(Rating.book)).where(Rating.user_id == user.id, Rating.book_id == book_id)
        )

    def user_ratings(self, user: User):
        return self.db.scalars(
            select(Rating).options(joinedload(Rating.book)).where(Rating.user_id == user.id).order_by(Rating.created_at.desc())
        ).all()

    def user_history(self, user: User):
        records = self.db.scalars(
            select(BorrowHistory)
            .options(joinedload(BorrowHistory.book))
            .where(BorrowHistory.user_id == user.id)
            .order_by(BorrowHistory.borrowed_at.desc())
        ).all()
        return [serialize_borrow_record(record) for record in records]

    def borrow_book(self, user: User, book_id: int):
        self.get_book(book_id)
        active = self.db.scalar(
            select(BorrowHistory).where(
                BorrowHistory.user_id == user.id,
                BorrowHistory.book_id == book_id,
                BorrowHistory.returned_at.is_(None),
            )
        )
        if active:
            raise HTTPException(status.HTTP_409_CONFLICT, "You already have this book borrowed")
        record = BorrowHistory(user_id=user.id, book_id=book_id)
        self.db.add(record)
        self.db.commit()
        record = self.db.scalar(
            select(BorrowHistory).options(joinedload(BorrowHistory.book)).where(BorrowHistory.id == record.id)
        )
        return serialize_borrow_record(record)

    def return_book(self, user: User, record_id: int):
        record = self.db.scalar(
            select(BorrowHistory)
            .options(joinedload(BorrowHistory.book))
            .where(BorrowHistory.id == record_id, BorrowHistory.user_id == user.id)
        )
        if record is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Borrowing record not found")
        if record.returned_at is None:
            record.returned_at = datetime.utcnow()
            self.db.commit()
            self.db.refresh(record)
        return serialize_borrow_record(record)

    def update_profile(self, user: User, data: UserUpdate) -> User:
        for key, value in data.model_dump(exclude_unset=True).items():
            setattr(user, key, value)
        self.db.commit()
        self.db.refresh(user)
        return user

    async def upload_profile_image(self, user: User, upload: UploadFile) -> User:
        settings = get_settings()
        if upload.content_type not in {"image/jpeg", "image/png", "image/webp"}:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "Profile picture must be JPEG, PNG, or WebP")
        content = await upload.read()
        if len(content) > settings.max_profile_image_bytes:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "Profile picture must be 2MB or smaller")
        extension = {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp"}[upload.content_type]
        upload_root = _resolve_upload_dir(settings.upload_dir) / "profile_images"
        upload_root.mkdir(parents=True, exist_ok=True)
        filename = f"user-{user.id}-{uuid.uuid4().hex}{extension}"
        path = upload_root / filename
        content = _optimize_image(content, upload.content_type) or content
        with path.open("wb") as file:
            file.write(content)
        user.profile_image_url = f"/uploads/profile_images/{filename}"
        self.db.commit()
        self.db.refresh(user)
        return user

    def remove_profile_image(self, user: User) -> User:
        user.profile_image_url = ""
        self.db.commit()
        self.db.refresh(user)
        return user


class AdminService:
    def __init__(self, db: Session):
        self.db = db

    def stats(self):
        return {
            "users": self.db.scalar(select(func.count(User.id))) or 0,
            "books": self.db.scalar(select(func.count(Book.id)).where(Book.is_deleted.is_(False))) or 0,
            "ratings": self.db.scalar(select(func.count(Rating.id))) or 0,
            "loans": self.db.scalar(select(func.count(BorrowHistory.id))) or 0,
        }

    def users(self, page: int, page_size: int):
        result = paginate(select(User).order_by(User.created_at.desc()), self.db, page, page_size)
        result["items"] = [serialize_user(user) for user in result["items"]]
        return result

    def set_status(self, user_id: int, status_value):
        user = self.db.get(User, user_id)
        if user is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "User not found")
        user.status = status_value
        self.db.commit()
        self.db.refresh(user)
        return user

    def create_book(self, data: BookCreate) -> Book:
        book = Book(**data.model_dump())
        self.db.add(book)
        try:
            self.db.commit()
        except IntegrityError:
            self.db.rollback()
            raise HTTPException(status.HTTP_409_CONFLICT, "A book with this ISBN already exists") from None
        self.db.refresh(book)
        return book

    def update_book(self, book_id: int, data: BookUpdate) -> Book:
        book = self.db.get(Book, book_id)
        if book is None or book.is_deleted:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Book not found")
        for key, value in data.model_dump(exclude_unset=True).items():
            setattr(book, key, value)
        try:
            self.db.commit()
        except IntegrityError:
            self.db.rollback()
            raise HTTPException(status.HTTP_409_CONFLICT, "A book with this ISBN already exists") from None
        self.db.refresh(book)
        return book

    def soft_delete_book(self, book_id: int):
        book = self.db.get(Book, book_id)
        if book is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Book not found")
        book.is_deleted = True
        self.db.commit()

    def borrow_records(self, search: str | None, status_filter: str | None, page: int, page_size: int):
        query = (
            select(BorrowHistory)
            .options(joinedload(BorrowHistory.book), joinedload(BorrowHistory.user))
            .join(BorrowHistory.book)
            .join(BorrowHistory.user)
        )
        if search:
            term = f"%{search}%"
            query = query.where(or_(Book.title.like(term), Book.author.like(term), User.name.like(term), User.email.like(term)))
        if status_filter == "active":
            query = query.where(BorrowHistory.returned_at.is_(None))
        elif status_filter == "returned":
            query = query.where(BorrowHistory.returned_at.is_not(None))
        query = query.order_by(BorrowHistory.borrowed_at.desc())
        result = paginate(query, self.db, page, page_size)
        result["items"] = [serialize_admin_borrow(record) for record in result["items"]]
        return result

    def return_borrow_record(self, record_id: int):
        record = self.db.scalar(
            select(BorrowHistory)
            .options(joinedload(BorrowHistory.book), joinedload(BorrowHistory.user))
            .where(BorrowHistory.id == record_id)
        )
        if record is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Borrowing record not found")
        if record.returned_at is None:
            record.returned_at = datetime.utcnow()
            self.db.commit()
            self.db.refresh(record)
        return serialize_admin_borrow(record)

    async def import_books_csv(self, upload: UploadFile) -> dict:
        if not upload.filename or not upload.filename.lower().endswith(".csv"):
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "Only CSV uploads are accepted")
        content = (await upload.read()).decode("utf-8-sig")
        rows = csv.DictReader(content.splitlines(), delimiter="|")
        created = 0
        updated = 0
        for row in rows:
            isbn = (row.get("ISBN") or row.get("isbn") or "").strip()
            title = (row.get("Book_Title") or row.get("title") or "").strip()
            if not isbn or not title:
                continue
            book = self.db.scalar(select(Book).where(Book.isbn == isbn))
            payload = {
                "isbn": isbn,
                "title": title,
                "author": (row.get("Book_Author") or row.get("author") or "").strip(),
                "publisher": (row.get("Publisher") or row.get("publisher") or "").strip(),
                "publication_year": _int_or_none(row.get("Year_Of_Publication") or row.get("publication_year")),
                "image_url": (row.get("Image_URL_M") or row.get("image_url") or "").strip(),
            }
            if book:
                for key, value in payload.items():
                    setattr(book, key, value)
                updated += 1
            else:
                self.db.add(Book(**payload))
                created += 1
        self.db.commit()
        return {"created": created, "updated": updated}


def seed_admin(db: Session) -> User | None:
    settings = get_settings()
    if not settings.admin_password:
        return None
    user = db.scalar(select(User).where(User.email == settings.admin_email.lower()))
    if user:
        return user
    user = User(
        name=settings.admin_name,
        email=settings.admin_email.lower(),
        password_hash=hash_password(settings.admin_password),
        role=UserRole.ADMIN,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def seed_test_users(db: Session) -> list[User]:
    password = hash_password("test-password")
    users = [
        _upsert_test_user(db, "reader@example.com", "Reader Test", password, "General reader account"),
        _upsert_test_user(db, "critic@example.com", "Critic Test", password, "Ratings-heavy test account"),
    ]
    book_ids = [book_id for (book_id,) in db.execute(select(Book.id).where(Book.is_deleted.is_(False)).order_by(Book.id).limit(12)).all()]
    if len(book_ids) >= 6:
        _seed_user_activity(db, users[0], book_ids[:6], [9, 8, 7, 6, 8, 9])
        _seed_user_activity(db, users[1], book_ids[3:9], [6, 7, 9, 10, 8, 7])
    db.commit()
    return users


def _upsert_test_user(db: Session, email: str, name: str, password_hash: str, bio: str) -> User:
    user = db.scalar(select(User).where(User.email == email))
    if user:
        user.name = name
        user.password_hash = password_hash
        user.status = UserStatus.ACTIVE
        user.bio = bio
        db.commit()
        db.refresh(user)
        return user
    user = User(
        name=name,
        email=email,
        password_hash=password_hash,
        role=UserRole.USER,
        status=UserStatus.ACTIVE,
        bio=bio,
        location="Test Library",
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def _seed_user_activity(db: Session, user: User, book_ids: list[int], ratings: list[int]):
    for book_id, rating_value in zip(book_ids, ratings):
        exists = db.scalar(select(Rating).where(Rating.user_id == user.id, Rating.book_id == book_id))
        if exists:
            exists.rating = rating_value
        else:
            db.add(Rating(user_id=user.id, book_id=book_id, rating=rating_value))
    active_book_id = book_ids[0]
    returned_book_id = book_ids[1]
    active = db.scalar(
        select(BorrowHistory).where(
            BorrowHistory.user_id == user.id,
            BorrowHistory.book_id == active_book_id,
            BorrowHistory.returned_at.is_(None),
        )
    )
    if active is None:
        db.add(BorrowHistory(user_id=user.id, book_id=active_book_id))
    returned = db.scalar(
        select(BorrowHistory).where(
            BorrowHistory.user_id == user.id,
            BorrowHistory.book_id == returned_book_id,
            BorrowHistory.returned_at.is_not(None),
        )
    )
    if returned is None:
        db.add(BorrowHistory(user_id=user.id, book_id=returned_book_id, returned_at=datetime.utcnow()))


def import_seed_csvs(db: Session, data_dir: str):
    settings = get_settings()
    path = _resolve_data_dir(data_dir)
    books = path / "books.csv"
    if not books.exists():
        raise FileNotFoundError(f"Book-Crossing CSVs not found at {path}")
    existing_book_ids = {book_id for (book_id,) in db.execute(select(Book.id)).all()}
    existing_isbns = {isbn.lower() for (isbn,) in db.execute(select(Book.isbn)).all() if isbn}
    new_books = []
    with books.open(encoding="utf-8", newline="") as file:
        for row in csv.DictReader(file, delimiter="|"):
            isbn = (row.get("ISBN") or "").strip()[:32]
            if not isbn or not row.get("Book_Title"):
                continue
            book_id = _int_or_none(row.get("Book_ID"))
            if book_id is None or book_id in existing_book_ids or isbn.lower() in existing_isbns:
                continue
            existing_book_ids.add(book_id)
            existing_isbns.add(isbn.lower())
            new_books.append(
                Book(
                    id=book_id,
                    isbn=isbn,
                    title=row["Book_Title"][:512],
                    author=(row.get("Book_Author") or "")[:255],
                    publisher=(row.get("Publisher") or "")[:255],
                    publication_year=_int_or_none(row.get("Year_Of_Publication")),
                    image_url=row.get("Image_URL_M") or "",
                )
            )
    db.add_all(new_books)
    db.commit()
    import_book_crossing_users(db, path, settings.book_crossing_user_id_offset)
    import_book_crossing_ratings(db, path, settings.book_crossing_user_id_offset)
    import_book_crossing_history(db, path, settings.book_crossing_user_id_offset)


def import_book_crossing_users(db: Session, path: Path, user_offset: int):
    users_path = path / "users.csv"
    if not users_path.exists():
        return
    existing_user_ids = {user_id for (user_id,) in db.execute(select(User.id).where(User.id >= user_offset)).all()}
    placeholder_hash = hash_password("book-crossing-imported-user")
    new_users = []
    with users_path.open(encoding="utf-8", newline="") as file:
        for row in csv.DictReader(file, delimiter="|"):
            source_id = _int_or_none(row.get("User_ID"))
            if source_id is None:
                continue
            user_id = user_offset + source_id
            if user_id in existing_user_ids:
                continue
            new_users.append(
                User(
                    id=user_id,
                    name=f"Book-Crossing Patron {source_id}",
                    email=f"bookcrossing+{source_id}@example.local",
                    password_hash=placeholder_hash,
                    role=UserRole.USER,
                )
            )
    db.add_all(new_users)
    db.commit()


def import_book_crossing_ratings(db: Session, path: Path, user_offset: int):
    ratings_path = path / "ratings.csv"
    if not ratings_path.exists():
        return
    existing_books = {book_id for (book_id,) in db.execute(select(Book.id)).all()}
    existing_users = {user_id for (user_id,) in db.execute(select(User.id).where(User.id >= user_offset)).all()}
    existing_ratings = {
        (user_id, book_id)
        for user_id, book_id in db.execute(select(Rating.user_id, Rating.book_id).where(Rating.user_id >= user_offset)).all()
    }
    new_ratings = []
    with ratings_path.open(encoding="utf-8", newline="") as file:
        for row in csv.DictReader(file, delimiter="|"):
            source_user_id = _int_or_none(row.get("User_ID"))
            book_id = _int_or_none(row.get("Book_ID"))
            rating_value = _int_or_none(row.get("Rating"))
            if source_user_id is None or book_id not in existing_books or rating_value is None:
                continue
            user_id = user_offset + source_user_id
            if user_id not in existing_users or (user_id, book_id) in existing_ratings:
                continue
            existing_ratings.add((user_id, book_id))
            new_ratings.append(Rating(user_id=user_id, book_id=book_id, rating=max(1, min(10, rating_value))))
            if len(new_ratings) >= 5000:
                db.add_all(new_ratings)
                db.commit()
                new_ratings.clear()
    db.add_all(new_ratings)
    db.commit()


def import_book_crossing_history(db: Session, path: Path, user_offset: int):
    history_path = path / "history.csv"
    if not history_path.exists():
        return
    existing_books = {book_id for (book_id,) in db.execute(select(Book.id)).all()}
    existing_users = {user_id for (user_id,) in db.execute(select(User.id).where(User.id >= user_offset)).all()}
    existing_history_count = db.scalar(select(func.count(BorrowHistory.id)).where(BorrowHistory.user_id >= user_offset)) or 0
    if existing_history_count:
        return
    new_history = []
    with history_path.open(encoding="utf-8", newline="") as file:
        for row in csv.DictReader(file, delimiter="|"):
            source_user_id = _int_or_none(row.get("User_ID"))
            book_id = _int_or_none(row.get("Book_ID"))
            if source_user_id is None or book_id not in existing_books:
                continue
            user_id = user_offset + source_user_id
            if user_id not in existing_users:
                continue
            new_history.append(BorrowHistory(user_id=user_id, book_id=book_id))
            if len(new_history) >= 5000:
                db.add_all(new_history)
                db.commit()
                new_history.clear()
    db.add_all(new_history)
    db.commit()


def _int_or_none(value):
    try:
        return int(float(value))
    except (TypeError, ValueError):
        return None


def _resolve_data_dir(data_dir: str) -> Path:
    path = Path(data_dir)
    if path.is_absolute() or path.exists():
        return path
    backend_path = BACKEND_DIR / path
    if backend_path.exists():
        return backend_path
    root_path = ROOT_DIR / path
    if root_path.exists():
        return root_path
    return path


def _resolve_upload_dir(upload_dir: str) -> Path:
    path = Path(upload_dir)
    if path.is_absolute():
        return path
    return BACKEND_DIR / path


def _optimize_image(content: bytes, content_type: str) -> bytes | None:
    try:
        from PIL import Image
    except ImportError:
        return None
    with Image.open(BytesIO(content)) as image:
        image.thumbnail((512, 512))
        output = BytesIO()
        if content_type == "image/png":
            image.save(output, format="PNG", optimize=True)
        elif content_type == "image/webp":
            image.save(output, format="WEBP", quality=82, method=6)
        else:
            image.convert("RGB").save(output, format="JPEG", quality=82, optimize=True)
        return output.getvalue()


def serialize_book(book: Book) -> dict:
    return {
        "id": book.id,
        "isbn": book.isbn,
        "title": book.title,
        "author": book.author,
        "publisher": book.publisher,
        "publication_year": book.publication_year,
        "genre": book.genre,
        "description": book.description,
        "image_url": book.image_url,
        "created_at": book.created_at,
        "updated_at": book.updated_at,
    }


def serialize_user(user: User) -> dict:
    return {
        "id": user.id,
        "name": user.name,
        "email": user.email,
        "role": user.role,
        "status": user.status,
        "bio": user.bio,
        "location": user.location,
        "profile_image_url": user.profile_image_url,
        "created_at": user.created_at,
    }


def serialize_borrow_record(record: BorrowHistory) -> dict:
    return {
        "id": record.id,
        "book": serialize_book(record.book),
        "borrowed_at": record.borrowed_at,
        "returned_at": record.returned_at,
        "updated_at": record.updated_at,
        "status": "returned" if record.returned_at else "active",
    }


def serialize_admin_borrow(record: BorrowHistory) -> dict:
    return {
        **serialize_borrow_record(record),
        "user": serialize_user(record.user),
    }
