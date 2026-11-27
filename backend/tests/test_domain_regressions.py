import pandas as pd
from app.domain_services.data_service import DatasetService
from app.domain_services.analytics_service import AnalyticsService
from app.domain_services.recommendation_service import RecommendationService
from app.domain_services.ai_service import ChatService


def sample_dataset():
    return DatasetService(pd.DataFrame([
        {"Title":"Ocean Signal", "Genre":"Drama, Mystery", "Tags":"island, secret", "Series or Movie":"Movie", "Country":"United States", "Director":"A. Director", "Actors":"Actor One, Actor Two", "IMDb Score":8.2, "IMDb Votes":1200, "Release Date":"12-Dec-20", "Netflix Release Date":"3/4/2021", "Summary":"A hidden signal reaches an island community."},
        {"Title":"Island Secrets", "Genre":"Drama, Mystery", "Tags":"island, mystery", "Series or Movie":"Series", "Country":"United States", "Director":"A. Director", "Actors":"Actor One, Actor Three", "IMDb Score":7.9, "IMDb Votes":900, "Release Date":"2-Jan-19", "Netflix Release Date":"3/5/2021", "Summary":"A mystery unfolds in a remote island community."},
        {"Title":"City Kitchen", "Genre":"Comedy", "Tags":"food, family", "Series or Movie":"Movie", "Country":"India", "Director":"B. Director", "Actors":"Actor Four", "IMDb Score":6.5, "IMDb Votes":400, "Release Date":"1-Jan-18", "Netflix Release Date":"3/6/2021", "Summary":"A family opens a busy city restaurant."},
    ]))


def test_preserved_dataset_filtering_and_statistics():
    dataset = sample_dataset()
    assert dataset.stats()["total_titles"] == 3
    assert dataset.stats()["movies"] == 2
    assert dataset.stats()["tv_shows"] == 1
    filtered = dataset.list_content({"type":"Movie", "genre":"Drama"}, page=1, per_page=10)
    assert filtered["total"] == 1
    assert filtered["items"][0]["Title"] == "Ocean Signal"


def test_preserved_analytics_aggregations():
    payload = AnalyticsService(sample_dataset()).overview()
    assert payload["stats"]["total_titles"] == 3
    assert "Drama" in payload["top_genres"]["labels"]
    assert sum(payload["netflix_additions"]["values"]) == 3


def test_preserved_tfidf_recommendation_excludes_source_and_explains_match():
    dataset = sample_dataset()
    recommendations = RecommendationService(dataset).recommend(1, 5)
    assert recommendations
    assert recommendations[0]["Title"] == "Island Secrets"
    assert all(row["content_id"] != 1 for row in recommendations)
    assert recommendations[0]["recommendation_reasons"]


def test_local_ai_answer_is_grounded_in_catalog_snapshot():
    dataset = sample_dataset()
    analytics = AnalyticsService(dataset)
    recommender = RecommendationService(dataset)
    response = ChatService(dataset, recommender, analytics).answer("How many movies are in the catalog?")
    assert response["mode"] == "catalog"
    assert "2 movies" in response["answer"]
    assert response["sources"][0]["type"] == "dataset_snapshot"
