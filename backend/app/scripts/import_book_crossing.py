from app.application.services import import_seed_csvs
from app.domain.models import Base
from app.infrastructure.config import get_settings
from app.infrastructure.database import SessionLocal, engine


def main():
    Base.metadata.create_all(bind=engine)
    try:
        with SessionLocal() as db:
            import_seed_csvs(db, get_settings().book_crossing_dir)
    except FileNotFoundError as exc:
        raise SystemExit(str(exc)) from exc
    print("Book-Crossing books imported.")


if __name__ == "__main__":
    main()
