# The Card Catalog

The Card Catalog is a library management and Book-Crossing hybrid recommendation app. It includes a FastAPI backend, MySQL persistence, JWT authentication, role-based access control, a Vite React frontend, profile images, borrowing/return tracking, and an admin dashboard.

## Features

- Public Home, About, Contact, Login, and Registration pages.
- JWT access tokens plus hashed rotating refresh tokens.
- USER and ADMIN authorization enforced by FastAPI dependencies.
- Searchable catalog with title, author, genre, and ISBN search.
- Sorting by title, newest added, and rating.
- Genre filtering with multi-select controls.
- Book ratings from 1 to 10.
- Personalized and popular recommendations.
- Borrow and return books with timestamp tracking.
- User profile editing with bio, location, and optimized profile picture upload.
- Admin stats, user status management, book CRUD, CSV import, recommendation rebuild, and borrowing record tracking.

## Tech Stack

- Backend: FastAPI, SQLAlchemy, Alembic, Pydantic
- Database: MySQL
- Auth: JWT access tokens, refresh-token rotation, bcrypt password hashing
- Recommender: Python, pandas, NumPy, scikit-learn, SciPy
- Frontend: React, Vite, Tailwind CSS, lucide-react
- Tests: Pytest, Vitest, React Testing Library

## Project Structure

```text
.
+-- backend/
|   +-- alembic/
|   +-- app/
|   |   +-- api/
|   |   +-- application/
|   |   +-- domain/
|   |   +-- infrastructure/
|   |   +-- scripts/
|   +-- book_crossing/
|   +-- requirements.txt
+-- frontend/
|   +-- src/
|   +-- package.json
+-- .env
+-- .env.example
+-- docker-compose.yml
```

## Environment

Create `.env` in the project root:

```powershell
Copy-Item .env.example .env
```

Required values:

```env
DATABASE_URL=mysql+pymysql://root:root@127.0.0.1:3306/card_catalog
JWT_SECRET=replace-with-a-long-random-secret
FRONTEND_URL=http://localhost:5173
ADMIN_NAME=Admin Librarian
ADMIN_EMAIL=admin@example.com
ADMIN_PASSWORD=change-this-admin-password
BOOK_CROSSING_DIR=book_crossing
BOOK_CROSSING_USER_ID_OFFSET=1000000
```

Use the `DATABASE_URL` credentials that match your local MySQL. If you run the full Docker Compose stack, the backend container overrides this with the Compose MySQL service URL.

## Windows Setup

Run from the project root:

```powershell
cd D:\LibraryManagement\LibraryManagement
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r backend\requirements.txt
```

Run migrations and seed/import data:

```powershell
cd backend
..\.venv\Scripts\python.exe -m alembic upgrade head
..\.venv\Scripts\python.exe -m app.scripts.seed_admin
..\.venv\Scripts\python.exe -m app.scripts.import_book_crossing
..\.venv\Scripts\python.exe -m app.scripts.seed_test_users
```

Start the backend:

```powershell
..\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

Start the frontend in a second terminal:

```powershell
cd D:\LibraryManagement\LibraryManagement\frontend
npm install
npm.cmd run dev
```

Open `http://127.0.0.1:5173`.

## macOS / Linux Setup

```bash
cd /path/to/LibraryManagement
cp .env.example .env
python -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements.txt
cd backend
python -m alembic upgrade head
python -m app.scripts.seed_admin
python -m app.scripts.import_book_crossing
python -m app.scripts.seed_test_users
python -m uvicorn app.main:app --reload
```

In a second terminal:

```bash
cd /path/to/LibraryManagement/frontend
npm install
npm run dev
```

## Docker

```bash
cp .env.example .env
docker compose up --build
```

Services:

- Frontend: `http://127.0.0.1:5173`
- Backend: `http://127.0.0.1:8000`
- API docs: `http://127.0.0.1:8000/docs`
- MySQL: `127.0.0.1:3306`

## Database And Migrations

Alembic is inside `backend`, so run migration commands from that folder:

```powershell
cd D:\LibraryManagement\LibraryManagement\backend
..\.venv\Scripts\python.exe -m alembic upgrade head
```

Current migrations:

- `0001_initial_schema`: users, books, ratings, borrow history, refresh tokens
- `0002_profiles_books_borrowing`: profile fields, book genre/description/timestamps, borrow update timestamp

## Admin Account

Set these values in `.env`:

```env
ADMIN_EMAIL=admin@example.com
ADMIN_PASSWORD=your-secure-password
```

Then run:

```powershell
cd D:\LibraryManagement\LibraryManagement\backend
..\.venv\Scripts\python.exe -m app.scripts.seed_admin
```

The seed command creates the admin if it does not exist. It does not hard-code the password.

## Test Users

After importing books, create demo login users with ratings and borrowing history:

```powershell
cd D:\LibraryManagement\LibraryManagement\backend
..\.venv\Scripts\python.exe -m app.scripts.seed_test_users
```

Demo accounts:

```text
reader@example.com / test-password
critic@example.com / test-password
```

## Book-Crossing CSV Import

Place these files inside `backend/book_crossing/`:

```text
books.csv
users.csv
ratings.csv
history.csv
```

Then run:

```powershell
cd D:\LibraryManagement\LibraryManagement\backend
..\.venv\Scripts\python.exe -m app.scripts.import_book_crossing
```

The importer loads books, generated Book-Crossing patron users, ratings, and borrow history. Imported patron user IDs are offset by `BOOK_CROSSING_USER_ID_OFFSET` so they do not collide with real application users.

## Running Tests

Backend:

```powershell
cd D:\LibraryManagement\LibraryManagement\backend
..\.venv\Scripts\python.exe -m pytest
```

Frontend:

```powershell
cd D:\LibraryManagement\LibraryManagement\frontend
npm.cmd test
npm.cmd run build
```

## API Reference

All endpoints are under `/api/v1`.

### Auth

- `POST /auth/register`
- `POST /auth/login`
- `POST /auth/refresh`
- `POST /auth/logout`
- `GET /auth/me`
- `PATCH /auth/me`

### Books And Users

- `GET /books?q=&genre=&sort=&page=&page_size=`
- `GET /books/genres`
- `GET /books/{book_id}`
- `POST /books/{book_id}/ratings`
- `POST /books/{book_id}/borrow`
- `GET /users/me/ratings`
- `GET /users/me/history`
- `PATCH /users/me/history/{record_id}/return`
- `POST /users/me/profile-picture`
- `DELETE /users/me/profile-picture`

### Recommendations

- `GET /recommendations/me`
- `GET /recommendations/popular`

### Admin

- `GET /admin/stats`
- `GET /admin/users`
- `PATCH /admin/users/{user_id}/status`
- `POST /admin/books`
- `PATCH /admin/books/{book_id}`
- `DELETE /admin/books/{book_id}`
- `GET /admin/borrows?q=&status=&page=&page_size=`
- `PATCH /admin/borrows/{record_id}/return`
- `POST /admin/import`
- `POST /admin/recommendations/rebuild`

## Security Notes

- Backend authorization is the final authority; frontend route guards are only for user experience.
- Suspended users cannot access protected endpoints, log in, or refresh tokens.
- Refresh tokens are stored only as hashes and are revoked during rotation/logout.
- Profile uploads accept JPEG, PNG, and WebP up to 2MB.
- Uploaded profile images are served from `/uploads`.
