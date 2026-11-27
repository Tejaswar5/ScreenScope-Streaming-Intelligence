from services.persistence import Persistence


def test_conversations_are_persisted_and_scoped_to_browser_session(tmp_path):
    store = Persistence(str(tmp_path / 'state.sqlite3'))
    store.save_message('browser-a', 'conversation-123', 'Thrillers', 'user', 'Recommend thrillers')
    store.save_message('browser-a', 'conversation-123', 'Thrillers', 'assistant', 'Here are titles')
    assert len(store.list_conversations('browser-a')) == 1
    assert store.get_conversation('browser-a', 'conversation-123')['messages'][1]['content'] == 'Here are titles'
    assert store.get_conversation('browser-b', 'conversation-123') is None
    assert not store.delete_conversation('browser-b', 'conversation-123')
    assert store.delete_conversation('browser-a', 'conversation-123')


def test_sqlite_rate_limit_is_shared_between_store_instances(tmp_path):
    path = str(tmp_path / 'state.sqlite3')
    first = Persistence(path)
    second = Persistence(path)
    assert first.allow('same-client', limit=1)
    assert not second.allow('same-client', limit=1)


def test_import_history_and_active_dataset_metadata(tmp_path):
    store = Persistence(str(tmp_path / 'state.sqlite3'))
    import_id = store.log_import('catalog.csv', 'success', 12, 10, {'duplicates': 2})
    assert store.imports()[0]['id'] == import_id
    assert store.imports()[0]['report']['duplicates'] == 2
    store.set_meta('active_dataset_path', '/tmp/catalog.csv')
    assert store.get_meta('active_dataset_path') == '/tmp/catalog.csv'
