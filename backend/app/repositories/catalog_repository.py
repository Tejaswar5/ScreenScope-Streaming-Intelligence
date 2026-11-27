"""Read-only catalog access facade around the preserved catalog domain service."""
class CatalogRepository:
    def __init__(self, dataset_service):
        self.dataset = dataset_service
    def list(self, filters=None, page=1, per_page=24):
        return self.dataset.list_content(filters or {}, page=page, per_page=per_page)
    def get(self, content_id: int):
        return self.dataset.get_record(content_id)
    def find_many(self, content_ids: list[int]):
        return self.dataset.get_records(content_ids)
