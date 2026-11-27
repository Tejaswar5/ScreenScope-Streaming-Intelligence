class RecommendationApplicationService:
    def __init__(self, runtime): self.runtime = runtime
    def similar(self, content_id: int, limit: int = 8): return self.runtime.recommender.recommend(content_id, limit)
    def personalized(self, genres=None, content_types=None, limit=12):
        return self.runtime.recommender.recommend_for_preferences(genres, content_types, limit)
