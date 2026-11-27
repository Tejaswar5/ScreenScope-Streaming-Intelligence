from dataclasses import dataclass
from pathlib import Path
from threading import RLock
from app.core.config import settings
from app.domain_services.data_service import DatasetService
from app.domain_services.recommendation_service import RecommendationService
from app.domain_services.analytics_service import AnalyticsService
from app.domain_services.ai_service import ChatService

@dataclass
class RuntimeServices:
    dataset: DatasetService
    recommender: RecommendationService
    analytics: AnalyticsService
    chat: ChatService
    source_path: str
    lock: RLock

    @classmethod
    def load(cls, source_path: str | None = None):
        path = source_path or settings.dataset_path
        dataset = DatasetService.from_csv(path)
        recommender = RecommendationService(dataset)
        analytics = AnalyticsService(dataset)
        chat = ChatService(dataset, recommender, analytics, provider=settings.ai_provider,
            api_key=settings.ai_api_key, model=settings.ai_model, base_url=settings.ai_base_url,
            timeout=settings.ai_timeout_seconds)
        return cls(dataset, recommender, analytics, chat, str(Path(path).resolve()), RLock())

    def replace_dataset(self, candidate: DatasetService, path: str):
        recommender = RecommendationService(candidate)
        analytics = AnalyticsService(candidate)
        chat = ChatService(candidate, recommender, analytics, provider=settings.ai_provider,
            api_key=settings.ai_api_key, model=settings.ai_model, base_url=settings.ai_base_url,
            timeout=settings.ai_timeout_seconds)
        with self.lock:
            self.dataset, self.recommender, self.analytics, self.chat = candidate, recommender, analytics, chat
            self.source_path = str(Path(path).resolve())
