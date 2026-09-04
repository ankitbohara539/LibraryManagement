from app.application.services import seed_test_users
from app.domain.models import Base
from app.infrastructure.database import SessionLocal, engine


def main():
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        users = seed_test_users(db)
        emails = [user.email for user in users]
    print("Test users ready:")
    for email in emails:
        print(f"- {email} / test-password")


if __name__ == "__main__":
    main()
