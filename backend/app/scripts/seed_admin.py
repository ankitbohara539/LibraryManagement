from app.application.services import seed_admin
from app.domain.models import Base
from app.infrastructure.database import SessionLocal, engine


def main():
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        user = seed_admin(db)
        if user is None:
            raise SystemExit("Set ADMIN_PASSWORD before seeding the admin account.")
        print(f"Admin ready: {user.email}")


if __name__ == "__main__":
    main()
