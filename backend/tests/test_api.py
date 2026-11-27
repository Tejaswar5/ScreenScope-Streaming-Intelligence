from fastapi.testclient import TestClient
from app.main import app


def test_health_and_dataset_endpoints():
    with TestClient(app) as client:
        health = client.get("/api/v1/health")
        assert health.status_code == 200
        assert health.json()["data"]["dataset_loaded"] is True
        stats = client.get("/api/v1/stats")
        assert stats.status_code == 200
        assert stats.json()["data"]["total_titles"] > 0
        page = client.get("/api/v1/content?page=1&per_page=3")
        assert page.status_code == 200
        assert len(page.json()["data"]["items"]) == 3
        assert client.get("/api/v1/analytics/overview").status_code == 200
        assert client.get("/api/v1/filters").status_code == 200


def test_auth_watchlist_and_conversation_isolation():
    with TestClient(app) as client:
        email = "test-streamiq@example.com"
        register = client.post("/api/v1/auth/register", json={"email": email, "password": "SafePassword123", "display_name": "Test User"})
        if register.status_code == 409:
            login = client.post("/api/v1/auth/login", json={"email": email, "password": "SafePassword123"})
            assert login.status_code == 200
            token = login.json()["data"]["access_token"]
        else:
            assert register.status_code == 201
            token = register.json()["data"]["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        assert client.get("/api/v1/auth/me", headers=headers).status_code == 200
        content = client.get("/api/v1/content?page=1&per_page=1").json()["data"]["items"][0]
        assert client.post(f"/api/v1/watchlist/{content['content_id']}", headers=headers).status_code == 201
        watchlist = client.get("/api/v1/watchlist", headers=headers)
        assert watchlist.status_code == 200 and watchlist.json()["data"]
        conv = client.post("/api/v1/ai/conversations", headers=headers, json={"title":"Test conversation"})
        assert conv.status_code == 201
        cid = conv.json()["data"]["id"]
        assert client.get(f"/api/v1/ai/conversations/{cid}", headers=headers).status_code == 200
        assert client.get(f"/api/v1/ai/conversations/{cid}").status_code == 401
        assert client.get("/api/v1/datasets/imports", headers=headers).status_code == 403


def test_exports():
    with TestClient(app) as client:
        csv_response = client.get("/api/v1/content/export.csv")
        assert csv_response.status_code == 200
        assert "text/csv" in csv_response.headers["content-type"]
        pdf_response = client.get("/api/v1/analytics/report.pdf")
        assert pdf_response.status_code == 200
        assert pdf_response.content.startswith(b"%PDF")


def test_dataset_preview_and_grounded_local_chat():
    with TestClient(app) as client:
        preview = client.get("/api/v1/datasets/preview?limit=4")
        assert preview.status_code == 200
        assert preview.json()["data"]["rows"] > 0
        assert len(preview.json()["data"]["preview"]) == 4
        email = "ai-streamiq-test@example.com"
        response = client.post("/api/v1/auth/register", json={"email": email, "password": "StrongPass987", "display_name": "AI Tester"})
        if response.status_code == 409:
            response = client.post("/api/v1/auth/login", json={"email": email, "password": "StrongPass987"})
        assert response.status_code in (200, 201)
        headers = {"Authorization": f"Bearer {response.json()['data']['access_token']}"}
        chat = client.post("/api/v1/ai/chat/stream", headers=headers, json={"message": "How many movies are in the catalog?"})
        assert chat.status_code == 200
        assert "event: result" in chat.text
        assert "conversation_id" in chat.text
        conversation_list = client.get("/api/v1/ai/conversations", headers=headers)
        assert conversation_list.status_code == 200
        assert conversation_list.json()["data"]


def test_search_detail_recommendations_and_filtered_analytics():
    with TestClient(app) as client:
        search = client.get("/api/v1/search?q=the")
        assert search.status_code == 200
        items = client.get("/api/v1/content?page=1&per_page=1").json()["data"]["items"]
        first_id = items[0]["content_id"]
        assert client.get(f"/api/v1/content/{first_id}").status_code == 200
        recs = client.get(f"/api/v1/recommendations/{first_id}")
        assert recs.status_code == 200
        assert all(row["content_id"] != first_id for row in recs.json()["data"])
        filtered = client.get("/api/v1/analytics/overview?type=Movie")
        assert filtered.status_code == 200
        assert filtered.json()["data"]["stats"]["movies"] == filtered.json()["data"]["stats"]["total_titles"]


def test_dataset_import_is_atomic_and_records_history(tmp_path, monkeypatch):
    import io
    from app.core.config import settings
    from app.db.session import SessionLocal
    from app.models import AppSetting
    from app.repositories.settings_repository import SettingsRepository

    original_upload_dir = settings.upload_dir
    with SessionLocal() as session:
        original_active_path = SettingsRepository(session).get("active_dataset_path")
    settings.upload_dir = str(tmp_path / "imports")
    monkeypatch.setattr(settings, "admin_emails", "import-test@example.com")
    try:
        with TestClient(app) as client:
            email = "import-test@example.com"
            auth = client.post("/api/v1/auth/register", json={"email": email, "password": "StrongImportPass1", "display_name": "Importer"})
            if auth.status_code == 409:
                auth = client.post("/api/v1/auth/login", json={"email": email, "password": "StrongImportPass1"})
            assert auth.status_code in (200, 201)
            headers = {"Authorization": f"Bearer {auth.json()['data']['access_token']}"}
            before = client.get("/api/v1/stats").json()["data"]["total_titles"]
            bad = client.post("/api/v1/datasets/import", headers=headers, files={"file": ("bad.csv", b"wrong,columns\n1,2\n", "text/csv")})
            assert bad.status_code == 400
            assert client.get("/api/v1/stats").json()["data"]["total_titles"] == before
            valid_csv = b"Title,Series or Movie,Genre\nNew Movie,Movie,Drama\nNew Series,Series,Comedy\n"
            good = client.post("/api/v1/datasets/import", headers=headers, files={"file": ("catalog.csv", io.BytesIO(valid_csv), "text/csv")})
            assert good.status_code == 201
            assert good.json()["data"]["rows_loaded"] == 2
            history = client.get("/api/v1/datasets/imports", headers=headers)
            assert history.status_code == 200
            assert {row["status"] for row in history.json()["data"]} >= {"success", "failed"}
    finally:
        with SessionLocal() as session:
            setting = session.get(AppSetting, "active_dataset_path")
            if original_active_path:
                SettingsRepository(session).set("active_dataset_path", original_active_path)
            elif setting:
                session.delete(setting)
                session.commit()
        settings.upload_dir = original_upload_dir


def test_advanced_search_insights_and_forecast_safeguard():
    with TestClient(app) as client:
        semantic = client.get("/api/v1/search/semantic?q=dark%20crime&page=1&per_page=5")
        assert semantic.status_code == 200
        semantic_data = semantic.json()["data"]
        assert semantic_data["mode"] == "tfidf_metadata_relevance"
        assert semantic_data["per_page"] == 5
        assert all("semantic_score" in item for item in semantic_data["items"])

        filtered = client.get("/api/v1/content?min_rating=8&max_rating=9&page=1&per_page=10")
        assert filtered.status_code == 200
        for item in filtered.json()["data"]["items"]:
            assert 8 <= float(item["IMDb Score"]) <= 9

        insights = client.get("/api/v1/analytics/insights")
        assert insights.status_code == 200
        insight_data = insights.json()["data"]
        assert insight_data["total_titles"] > 0
        assert insight_data["top_genres"]
        assert "viewing" in insight_data["interpretation_note"].lower()

        forecast = client.get("/api/v1/analytics/release-forecast?horizon=3")
        assert forecast.status_code == 200
        forecast_data = forecast.json()["data"]
        assert forecast_data["status"] in {"validated", "withheld_unreliable", "insufficient_data"}
        if forecast_data["status"] != "validated":
            assert forecast_data["forecast"] == []
