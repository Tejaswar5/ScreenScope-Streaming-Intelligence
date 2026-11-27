from fastapi.testclient import TestClient
from app.main import app


def test_semantic_search_and_advanced_filters():
    with TestClient(app) as client:
        semantic = client.get('/api/v1/search/semantic', params={'q': 'ghost horror thriller'})
        assert semantic.status_code == 200
        payload = semantic.json()['data']
        assert payload['mode'] == 'tfidf_metadata_relevance'
        assert payload['query'] == 'ghost horror thriller'
        assert isinstance(payload['items'], list)
        if payload['items']:
            assert 'semantic_score' in payload['items'][0]
            assert 'semantic_match_note' in payload['items'][0]

        filtered = client.get('/api/v1/content', params={'type': 'Movie', 'min_rating': '8', 'per_page': 20})
        assert filtered.status_code == 200
        for row in filtered.json()['data']['items']:
            assert row['Series or Movie'] == 'Movie'
            assert row['IMDb Score'] >= 8


def test_dynamic_insights_and_conservative_forecast_assessment():
    with TestClient(app) as client:
        insights_response = client.get('/api/v1/analytics/insights')
        assert insights_response.status_code == 200
        insights = insights_response.json()['data']
        assert insights['total_titles'] > 0
        assert insights['rated_titles'] > 0
        assert insights['top_genres']
        assert insights['metadata_gaps']
        assert 'no viewing' in insights['interpretation_note'].lower()

        forecast_response = client.get('/api/v1/analytics/release-forecast?horizon=3')
        assert forecast_response.status_code == 200
        forecast = forecast_response.json()['data']
        assert forecast['status'] in {'validated', 'withheld_unreliable', 'insufficient_data'}
        assert isinstance(forecast['forecast'], list)
        if forecast['status'] != 'validated':
            assert forecast['forecast'] == []
