def test_analytics_overview_uses_actual_fixture_data(client):
    payload = client.get("/api/analytics/overview").get_json()["data"]
    assert payload["stats"]["total_titles"] == 3
    assert payload["stats"]["movies"] == 2
    assert payload["stats"]["tv_shows"] == 1
    assert "Drama" in payload["top_genres"]["labels"]


def test_analytics_endpoints(client):
    assert client.get("/api/analytics/genres").status_code == 200
    assert client.get("/api/analytics/countries").status_code == 200
    assert client.get("/api/analytics/years").status_code == 200


def test_missing_optional_fields_are_supported(tmp_path):
    import pandas as pd
    from services.data_service import DatasetService

    path = tmp_path / "minimal.csv"
    pd.DataFrame([{"Title": "Minimal", "Series or Movie": "Movie"}]).to_csv(path, index=False)
    dataset = DatasetService.from_csv(path)
    assert dataset.stats()["total_titles"] == 1
    assert dataset.stats()["total_genres"] == 0


def test_netflix_additions_chart_data_uses_add_date(client):
    payload = client.get("/api/analytics/overview").get_json()["data"]
    assert sum(payload["netflix_additions"]["values"]) == 3


def test_filtered_overview_only_counts_selected_content(client):
    payload = client.get("/api/analytics/overview?type=Series").get_json()["data"]
    assert payload["stats"]["total_titles"] == 1
    assert payload["stats"]["tv_shows"] == 1
