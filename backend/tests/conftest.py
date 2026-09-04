import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BACKEND = ROOT / "backend"
sys.path.insert(0, str(BACKEND))

os.environ["DATABASE_URL"] = "sqlite+pysqlite:///:memory:"
os.environ["JWT_SECRET"] = "test-secret"
os.environ["ADMIN_PASSWORD"] = "admin-password"

import pytest
from fastapi.testclient import TestClient

from app.domain.models import Base, Book, BorrowHistory, Rating, User, UserRole
from app.infrastructure.database import SessionLocal, engine
from app.infrastructure.security import hash_password
from app.main import create_app


@pytest.fixture()
def client():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        admin = User(
            name="Admin",
            email="admin@example.com",
            password_hash=hash_password("admin-password"),
            role=UserRole.ADMIN,
        )
        user = User(name="Reader", email="reader@example.com", password_hash=hash_password("reader-password"))
        db.add_all([admin, user])
        db.flush()
        books = [
            Book(id=1, isbn="one", title="Dune", author="Frank Herbert", publisher="Ace", publication_year=1965, image_url=""),
            Book(id=2, isbn="two", title="Foundation", author="Isaac Asimov", publisher="Bantam", publication_year=1951, image_url=""),
            Book(id=3, isbn="three", title="Neuromancer", author="William Gibson", publisher="Ace", publication_year=1984, image_url=""),
        ]
        db.add_all(books)
        db.flush()
        db.add_all(
            [
                Rating(user_id=user.id, book_id=1, rating=9),
                Rating(user_id=admin.id, book_id=2, rating=8),
                BorrowHistory(user_id=user.id, book_id=2),
            ]
        )
        db.commit()
    app = create_app()
    with TestClient(app) as test_client:
        yield test_client


def login(client, email="reader@example.com", password="reader-password"):
    response = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert response.status_code == 200, response.text
    return response.json()
