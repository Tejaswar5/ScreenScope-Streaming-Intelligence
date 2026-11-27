def test_recommendations_exclude_selected_title(client):
    payload = client.get("/api/recommendations/1").get_json()
    assert payload["success"] is True
    assert all(item["content_id"] != 1 for item in payload["data"])


def test_recommendations_rank_similar_title_first(client):
    payload = client.get("/api/recommendations/1").get_json()
    assert payload["data"]
    assert payload["data"][0]["Title"] == "Island Secrets"


def test_recommendation_contains_explanation_and_score(client):
    item = client.get("/api/recommendations/1").get_json()["data"][0]
    assert 0 <= item["similarity_score"] <= 100
    assert isinstance(item["recommendation_reasons"], list)


def test_recommendations_unknown_id_returns_404(client):
    assert client.get("/api/recommendations/999").status_code == 404
