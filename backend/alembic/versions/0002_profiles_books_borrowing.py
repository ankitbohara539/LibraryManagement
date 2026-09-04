"""profiles books borrowing

Revision ID: 0002_profiles_books_borrowing
Revises: 0001_initial_schema
Create Date: 2026-09-04
"""

from alembic import op
import sqlalchemy as sa

revision = "0002_profiles_books_borrowing"
down_revision = "0001_initial_schema"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("users", sa.Column("bio", sa.Text(), nullable=True))
    op.add_column("users", sa.Column("location", sa.String(length=255), nullable=False, server_default=""))
    op.add_column("users", sa.Column("profile_image_url", sa.Text(), nullable=True))
    op.add_column("books", sa.Column("genre", sa.String(length=120), nullable=False, server_default="General"))
    op.add_column("books", sa.Column("description", sa.Text(), nullable=True))
    op.add_column("books", sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")))
    op.add_column("books", sa.Column("updated_at", sa.DateTime(), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")))
    op.add_column("borrow_history", sa.Column("updated_at", sa.DateTime(), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")))
    op.create_index(op.f("ix_books_genre"), "books", ["genre"], unique=False)
    op.execute("UPDATE users SET bio = '' WHERE bio IS NULL")
    op.execute("UPDATE users SET profile_image_url = '' WHERE profile_image_url IS NULL")
    op.execute("UPDATE books SET description = '' WHERE description IS NULL")
    op.alter_column("users", "bio", existing_type=sa.Text(), nullable=False)
    op.alter_column("users", "profile_image_url", existing_type=sa.Text(), nullable=False)
    op.alter_column("books", "description", existing_type=sa.Text(), nullable=False)


def downgrade():
    op.drop_index(op.f("ix_books_genre"), table_name="books")
    op.drop_column("borrow_history", "updated_at")
    op.drop_column("books", "updated_at")
    op.drop_column("books", "created_at")
    op.drop_column("books", "description")
    op.drop_column("books", "genre")
    op.drop_column("users", "profile_image_url")
    op.drop_column("users", "location")
    op.drop_column("users", "bio")
