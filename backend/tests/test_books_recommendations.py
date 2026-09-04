from conftest import login


def test_books_search_and_rating(client):
    books = client.get("/api/v1/books?q=dune")
    assert books.status_code == 200
    assert books.json()["total"] == 1
    tokens = login(client)
    rated = client.post(
        "/api/v1/books/3/ratings",
        json={"rating": 10},
        headers={"Authorization": f"Bearer {tokens['access_token']}"},
    )
    assert rated.status_code == 200
    ratings = client.get("/api/v1/users/me/ratings", headers={"Authorization": f"Bearer {tokens['access_token']}"})
    assert len(ratings.json()) == 2


def test_recommendations_return_real_books(client):
    tokens = login(client)
    response = client.get("/api/v1/recommendations/me", headers={"Authorization": f"Bearer {tokens['access_token']}"})
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["strategy"] in {"hybrid", "popular"}
    assert body["items"]
    assert "book" in body["items"][0]


def test_admin_book_lifecycle(client):
    admin = login(client, "admin@example.com", "admin-password")
    headers = {"Authorization": f"Bearer {admin['access_token']}"}
    created = client.post(
        "/api/v1/admin/books",
        json={"isbn": "four", "title": "Kindred", "author": "Octavia Butler"},
        headers=headers,
    )
    assert created.status_code == 201
    book_id = created.json()["id"]
    patched = client.patch(f"/api/v1/admin/books/{book_id}", json={"publisher": "Beacon"}, headers=headers)
    assert patched.status_code == 200
    deleted = client.delete(f"/api/v1/admin/books/{book_id}", headers=headers)
    assert deleted.status_code == 204
    missing = client.get(f"/api/v1/books/{book_id}")
    assert missing.status_code == 404


def test_user_can_borrow_and_return_book(client):
    tokens = login(client)
    headers = {"Authorization": f"Bearer {tokens['access_token']}"}
    borrowed = client.post("/api/v1/books/3/borrow", headers=headers)
    assert borrowed.status_code == 201, borrowed.text
    assert borrowed.json()["status"] == "active"
    duplicate = client.post("/api/v1/books/3/borrow", headers=headers)
    assert duplicate.status_code == 409
    record_id = borrowed.json()["id"]
    returned = client.patch(f"/api/v1/users/me/history/{record_id}/return", headers=headers)
    assert returned.status_code == 200
    assert returned.json()["status"] == "returned"


def test_profile_update_and_picture_validation(client):
    tokens = login(client)
    headers = {"Authorization": f"Bearer {tokens['access_token']}"}
    updated = client.patch("/api/v1/auth/me", json={"name": "Updated Reader", "bio": "Loves indexes"}, headers=headers)
    assert updated.status_code == 200
    assert updated.json()["bio"] == "Loves indexes"
    bad_upload = client.post(
        "/api/v1/users/me/profile-picture",
        headers=headers,
        files={"file": ("profile.txt", b"not-image", "text/plain")},
    )
    assert bad_upload.status_code == 400
