"""Tests for the dataset-grounded AI Analyst API."""
import json
from unittest.mock import patch


def test_chat_status_is_available_without_paid_key(client):
    response = client.get("/api/chat/status")
    assert response.status_code == 200
    payload = response.get_json()["data"]
    assert payload["available"] is True
    assert payload["mode"] == "catalog"
    assert "api_key" not in payload


def test_chat_answers_from_the_loaded_catalog(client):
    response = client.post("/api/chat", json={"message": "How many movies are in the catalog?"}, headers={"X-CSRF-Token": _csrf(client)})
    assert response.status_code == 200
    payload = response.get_json()
    assert payload["success"] is True
    assert "2 movies" in payload["data"]["answer"]
    assert payload["data"]["mode"] == "catalog"


def test_chat_genre_question_uses_actual_catalog_values(client):
    response = client.post("/api/chat", json={"message": "Recommend drama movies"}, headers={"X-CSRF-Token": _csrf(client)})
    assert response.status_code == 200
    answer = response.get_json()["data"]["answer"]
    assert "Ocean Signal" in answer
    assert "City Kitchen" not in answer


def test_chat_rejects_empty_message(client):
    response = client.post("/api/chat", json={"message": "   "}, headers={"X-CSRF-Token": _csrf(client)})
    assert response.status_code == 400


def test_chat_rejects_oversized_message(client):
    response = client.post("/api/chat", json={"message": "x" * 2001}, headers={"X-CSRF-Token": _csrf(client)})
    assert response.status_code == 400


def test_chat_rejects_non_list_history(client):
    response = client.post("/api/chat", json={"message": "hello", "history": "not a list"}, headers={"X-CSRF-Token": _csrf(client)})
    assert response.status_code == 400


def test_ai_analyst_page_loads(client):
    response = client.get("/ai-analyst")
    assert response.status_code == 200
    assert b"Netflix AI Analyst" in response.data
    assert b"chat.js" in response.data


def test_provider_adapter_returns_mocked_openai_response(app):
    from services.ai_service import ChatService

    service = ChatService(
        app.extensions["dataset_service"],
        app.extensions["recommendation_service"],
        app.extensions["analytics_service"],
        provider="openai", api_key="test-key", model="test-model",
    )

    class MockResponse:
        def __enter__(self):
            return self
        def __exit__(self, *_args):
            return False
        def read(self):
            return json.dumps({"choices": [{"message": {"content": "Mocked answer from provider."}}]}).encode()

    with patch("services.ai_service.urlopen", return_value=MockResponse()):
        result = service.answer("Summarize the catalog")
    assert result["mode"] == "ai"
    assert result["answer"] == "Mocked answer from provider."


def test_unavailable_provider_falls_back_to_catalog(app):
    from services.ai_service import ChatService

    service = ChatService(
        app.extensions["dataset_service"],
        app.extensions["recommendation_service"],
        app.extensions["analytics_service"],
        provider="openai", api_key="test-key", model="test-model",
    )
    with patch.object(service, "_call_provider", side_effect=TimeoutError()):
        result = service.answer("How many titles are in the catalog?")
    assert result["mode"] == "catalog_fallback"
    assert "titles" in result["answer"].lower()


def _csrf(client):
    return client.get('/api/csrf').get_json()['data']['csrf_token']


def test_conversation_crud_is_session_scoped_and_csrf_protected(client):
    token = _csrf(client)
    headers = {'X-CSRF-Token': token}
    created = client.post('/api/conversations', json={'id': 'conversation-123', 'title': 'Thrillers'}, headers=headers)
    assert created.status_code == 201
    assert client.get('/api/conversations/conversation-123').status_code == 200
    renamed = client.patch('/api/conversations/conversation-123', json={'title': 'Mystery picks'}, headers=headers)
    assert renamed.status_code == 200
    assert renamed.get_json()['data']['title'] == 'Mystery picks'
    assert client.delete('/api/conversations/conversation-123', headers=headers).status_code == 200


def test_conversation_mutation_rejects_missing_csrf(client):
    response = client.post('/api/conversations', json={'id': 'conversation-123', 'title': 'Test'})
    assert response.status_code == 403


def test_sse_chat_stream_persists_assistant_answer(client):
    token = _csrf(client)
    response = client.post('/api/chat/stream', json={
        'conversation_id': 'conversation-123', 'title': 'Catalog counts',
        'message': 'How many movies are in the catalog?', 'history': [],
    }, headers={'X-CSRF-Token': token})
    assert response.status_code == 200
    assert response.mimetype == 'text/event-stream'
    assert b'event: delta' in response.data and b'event: done' in response.data
    detail = client.get('/api/conversations/conversation-123').get_json()['data']
    assert [m['role'] for m in detail['messages']] == ['user', 'assistant']


def test_dataset_upload_validates_and_preserves_original(client, sample_csv):
    token = _csrf(client)
    with open(sample_csv, 'rb') as handle:
        response = client.post('/api/data/import', data={'file': (handle, 'sample.csv')}, headers={'X-CSRF-Token': token}, content_type='multipart/form-data')
    assert response.status_code == 201
    payload = response.get_json()['data']
    assert payload['rows_loaded'] == 3
    assert payload['quality']['duplicates_removed'] == 0
    assert client.get('/api/data/imports').get_json()['data'][0]['status'] == 'success'


def test_data_management_page_loads(client):
    response = client.get('/data-management')
    assert response.status_code == 200
    assert b'Import dataset' in response.data
