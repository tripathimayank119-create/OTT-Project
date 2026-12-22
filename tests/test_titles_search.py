"""Admin title/genre/platform CRUD and search tests."""


def _create_genre(client, headers, name="Action", slug="action"):
    return client.post("/api/v1/genres/", json={"name": name, "slug": slug}, headers=headers)


def _create_platform(client, headers, name="Netflix", slug="netflix"):
    return client.post(
        "/api/v1/platforms/",
        json={"name": name, "slug": slug, "logo_url": None, "website_url": "https://netflix.com"},
        headers=headers,
    )


def _create_title(client, headers, genre_ids=None, platform_ids=None, **overrides):
    payload = {
        "title": "The Test Movie",
        "external_id": "tmdb_test_1",
        "content_type": "movie",
        "release_year": 2021,
        "rating": 8.2,
        "language": "en",
        "description": "A movie created by the test suite.",
    }
    payload.update(overrides)
    params = {}
    if genre_ids:
        params["genre_ids"] = genre_ids
    if platform_ids:
        params["platform_ids"] = platform_ids
    return client.post("/api/v1/titles/", json=payload, params=params, headers=headers)


def test_genre_create_and_duplicate(client, admin_headers):
    r = _create_genre(client, admin_headers)
    assert r.status_code == 201, r.text
    assert r.json()["slug"] == "action"

    r = _create_genre(client, admin_headers)
    assert r.status_code == 409

    r = _create_genre(client, admin_headers, name="Drama", slug="drama")
    assert r.status_code == 201


def test_genre_list(client):
    r = client.get("/api/v1/genres/")
    assert r.status_code == 200
    slugs = {g["slug"] for g in r.json()}
    assert {"action", "drama"} <= slugs


def test_non_admin_cannot_create_genre(client, user_headers):
    r = _create_genre(client, user_headers, name="Horror", slug="horror")
    assert r.status_code == 403


def test_platform_create(client, admin_headers):
    r = _create_platform(client, admin_headers)
    assert r.status_code == 201, r.text
    r = _create_platform(client, admin_headers)
    assert r.status_code == 409


def test_title_create_with_relationships(client, admin_headers):
    r = client.get("/api/v1/genres/")
    genre_id = next(g["id"] for g in r.json() if g["slug"] == "action")
    r = client.get("/api/v1/platforms/")
    platform_id = next(p["id"] for p in r.json() if p["slug"] == "netflix")

    r = _create_title(client, admin_headers, genre_ids=[genre_id], platform_ids=[platform_id])
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["title"] == "The Test Movie"
    assert body["genre_ids"] == [genre_id]
    assert body["platform_ids"] == [platform_id]
    assert body["rating"] == 8.2

    # second title with different attributes for search coverage
    r = _create_title(
        client,
        admin_headers,
        title="Another Show",
        external_id="tmdb_test_2",
        content_type="tv",
        release_year=2019,
        rating=6.4,
        language="hi",
        description="A TV show for search tests.",
    )
    assert r.status_code == 201, r.text


def test_non_admin_cannot_create_title(client, user_headers):
    r = _create_title(client, user_headers, external_id="tmdb_nope")
    assert r.status_code == 403


def test_title_list_and_get(client):
    r = client.get("/api/v1/titles/")
    assert r.status_code == 200
    titles = r.json()
    assert len(titles) >= 2

    title_id = titles[0]["id"]
    r = client.get(f"/api/v1/titles/{title_id}")
    assert r.status_code == 200
    assert r.json()["id"] == title_id

    r = client.get("/api/v1/titles/999999")
    assert r.status_code == 404


def test_title_update(client, admin_headers):
    r = client.get("/api/v1/titles/")
    title = next(t for t in r.json() if t["external_id"] == "tmdb_test_1")

    r = client.put(
        f"/api/v1/titles/{title['id']}",
        json={"title": "The Test Movie (Remastered)", "rating": 9.1},
        headers=admin_headers,
    )
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["title"] == "The Test Movie (Remastered)"
    assert body["rating"] == 9.1
    assert body["genre_ids"] == title["genre_ids"]


def test_title_delete(client, admin_headers):
    r = _create_title(client, admin_headers, title="Temp Title", external_id="tmdb_temp")
    assert r.status_code == 201
    temp_id = r.json()["id"]

    r = client.delete(f"/api/v1/titles/{temp_id}", headers=admin_headers)
    assert r.status_code == 204

    r = client.get(f"/api/v1/titles/{temp_id}")
    assert r.status_code == 404

    r = client.delete(f"/api/v1/titles/{temp_id}", headers=admin_headers)
    assert r.status_code == 404


def test_search_by_query(client):
    r = client.get("/api/v1/search/", params={"query": "Remastered"})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["total"] >= 1
    assert all("Remastered" in t["title"] or "Remastered" in (t["description"] or "") for t in body["items"])


def test_search_by_genre(client):
    r = client.get("/api/v1/genres/")
    action_id = next(g["id"] for g in r.json() if g["slug"] == "action")

    r = client.get("/api/v1/search/", params={"genre": "action"})
    assert r.status_code == 200
    body = r.json()
    assert body["total"] >= 1
    assert all(action_id in t["genre_ids"] for t in body["items"])


def test_search_by_content_type_and_year(client):
    r = client.get("/api/v1/search/", params={"content_type": "tv", "year": 2019})
    assert r.status_code == 200
    body = r.json()
    assert body["total"] == 1
    assert body["items"][0]["title"] == "Another Show"


def test_search_rating_range_and_sort(client):
    r = client.get("/api/v1/search/", params={"rating_min": 7, "sort": "rating"})
    assert r.status_code == 200
    body = r.json()
    assert body["total"] >= 1
    ratings = [t["rating"] for t in body["items"]]
    assert ratings == sorted(ratings, reverse=True)
    assert all(x >= 7 for x in ratings)


def test_search_unknown_genre_returns_empty(client):
    r = client.get("/api/v1/search/", params={"genre": "does-not-exist"})
    assert r.status_code == 200
    body = r.json()
    assert body["total"] == 0
    assert body["items"] == []


def test_search_pagination_meta(client):
    r = client.get("/api/v1/search/", params={"limit": 1, "page": 2})
    assert r.status_code == 200
    body = r.json()
    assert body["limit"] == 1
    assert body["page"] == 2
    assert body["total"] >= 2
    assert body["total_pages"] >= 2
