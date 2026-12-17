from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.routers import analytics, history, predictions, rules
from backend.schemas.models import HealthResponse
from backend.services.history_service import HistoryService
from backend.services.inference_service import TrafficInferenceService
from backend.services.rule_service import RuleAndAnalyticsService


def create_app(lazy_load_models: bool = True) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        rule_service = RuleAndAnalyticsService()
        history_service = HistoryService()
        inference_service = TrafficInferenceService(
            rule_service=rule_service,
            lazy_load=lazy_load_models,
        )
        app.state.rule_service = rule_service
        app.state.history_service = history_service
        app.state.inference_service = inference_service
        yield

    app = FastAPI(
        title="Traffic Vehicle Classification API (CLIP + Apriori CARs)",
        version="1.0.0",
        description="Hệ thống phân loại phương tiện giao thông giải thích được bằng YOLOv8s + CLIP + Luật kết hợp Apriori.",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=[
            "http://localhost:5173",
            "http://127.0.0.1:5173",
            "http://localhost:3000",
            "http://127.0.0.1:3000",
        ],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(predictions.router)
    app.include_router(rules.router)
    app.include_router(analytics.router)
    app.include_router(history.router)

    @app.get("/api/v1/health", response_model=HealthResponse, tags=["System"])
    def health_check():
        rs: RuleAndAnalyticsService = app.state.rule_service
        inf: TrafficInferenceService = app.state.inference_service
        return HealthResponse(
            status="ok",
            model_loaded=inf.is_loaded,
            rules_loaded=rs.is_ready,
            total_rules=len(rs.get_raw_rules()),
            device=inf.device,
        )

    return app


app = create_app(lazy_load_models=True)
