class AnalyticsApplicationService:
    def __init__(self, runtime): self.runtime = runtime
    def overview(self, filters=None): return self.runtime.analytics.overview(filters or {})
