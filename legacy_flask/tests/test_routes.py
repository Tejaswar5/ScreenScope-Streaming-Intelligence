def test_home_route(client):
    response = client.get("/")
    assert response.status_code == 200
    assert b"Discover your next" in response.data


def test_discover_route(client):
    response = client.get("/discover?q=island")
    assert response.status_code == 200
    assert b"Ocean Signal" in response.data


def test_discover_series_filter(client):
    response = client.get("/discover?type=Series")
    assert response.status_code == 200
    assert b"Island Secrets" in response.data
    assert b"Ocean Signal" not in response.data


def test_content_detail_route(client):
    response = client.get("/content/1")
    assert response.status_code == 200
    assert b"Ocean Signal" in response.data


def test_missing_content_returns_404(client):
    response = client.get("/content/999")
    assert response.status_code == 404


def test_analytics_page(client):
    response = client.get("/analytics")
    assert response.status_code == 200
    assert b"Movies vs TV shows" in response.data


def test_health_api(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.get_json()["data"]["status"] == "ok"
    assert response.get_json()["data"]["dataset_loaded"] is True


def test_stats_api(client):
    payload = client.get("/api/stats").get_json()
    assert payload["success"] is True
    assert payload["data"]["total_titles"] == 3


def test_search_requires_query(client):
    response = client.get("/api/search")
    assert response.status_code == 400


def test_content_api_not_found(client):
    response = client.get("/api/content/999")
    assert response.status_code == 404


def test_filters_api(client):
    payload = client.get("/api/filters").get_json()
    assert "Drama" in payload["data"]["genres"]


def test_missing_dataset_keeps_ui_available_and_api_degraded(tmp_path):
    from app import create_app

    class MissingDatasetConfig:
        TESTING = True
        SECRET_KEY = "test-key"
        DATASET_PATH = str(tmp_path / "missing.csv")
        ITEMS_PER_PAGE = 24
        MAX_ITEMS_PER_PAGE = 100
        DEBUG = False
        LOG_LEVEL = "CRITICAL"

    missing_app = create_app(MissingDatasetConfig)
    missing_client = missing_app.test_client()
    assert missing_client.get("/").status_code == 200
    assert missing_client.get("/api/health").status_code == 503


def test_my_list_and_recommendations_pages(client):
    assert client.get("/my-list").status_code == 200
    assert client.get("/recommendations").status_code == 200


def test_latest_sort_uses_netflix_added_date(client):
    payload = client.get("/api/content?sort=latest&page=1&per_page=3").get_json()["data"]["items"]
    assert payload[0]["Title"] == "City Kitchen"


def test_content_ids_lookup_preserves_order(client):
    payload = client.get("/api/content?ids=3,1,999").get_json()["data"]
    assert [item["content_id"] for item in payload] == [3, 1]


def test_personalized_recommendations_api(client):
    response = client.get("/api/recommendations/personalized?genres=Drama&types=Movie&limit=5")
    assert response.status_code == 200
    payload = response.get_json()["data"]["items"]
    assert payload
    assert all(item["Series or Movie"] == "Movie" for item in payload)
    assert all("preference_match_score" in item for item in payload)


def test_csv_export_endpoint(client):
    response = client.get("/api/content/export.csv?genre=Drama")
    assert response.status_code == 200
    assert response.mimetype == "text/csv"
    assert b"Ocean Signal" in response.data


def test_filtered_analytics_respects_filters(client):
    payload = client.get("/api/analytics/overview?type=Movie").get_json()["data"]
    assert payload["stats"]["total_titles"] == 2
    assert payload["stats"]["movies"] == 2


def test_pdf_report_endpoint(client):
    response = client.get("/api/analytics/report.pdf")
    assert response.status_code == 200
    assert response.mimetype == "application/pdf"
    assert response.data.startswith(b"%PDF")


def test_content_rating_filter_uses_exact_label(client):
    payload = client.get("/api/content?view_rating=PG&per_page=20").get_json()["data"]["items"]
    assert payload
    assert all(item.get("View Rating", "").casefold() == "pg" for item in payload)


def test_netflix_added_year_filter(client):
    payload = client.get("/api/content?added_year=2021&per_page=20").get_json()["data"]
    assert payload["total"] == 3
    assert all(item["Netflix Release Date"].endswith("2021") for item in payload["items"])
