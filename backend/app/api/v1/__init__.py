from fastapi import APIRouter

from app.api.v1.agents import agents_router
from app.api.v1.auth import auth_router
from app.api.v1.dashboard import dashboard_router
from app.api.v1.devmemory import devmemory_router
from app.api.v1.devpilot import devpilot_router, workspace_devpilot_router
from app.api.v1.endpoints import router as health_router
from app.api.v1.flowforge import flowforge_router
from app.api.v1.github import github_router
from app.api.v1.graph import graph_router
from app.api.v1.impact import impact_router, risk_router
from app.api.v1.indexing import indexing_router
from app.api.v1.secureflow import secureflow_router
from app.api.v1.semantic import semantic_router
from app.api.v1.settings_api import settings_router
from app.api.v1.testpilot import testpilot_router
from app.api.v1.tickets import tickets_router
from app.api.v1.settings_api import settings_router

api_router = APIRouter()
api_router.include_router(health_router)
api_router.include_router(auth_router, prefix="/auth")
api_router.include_router(github_router)
api_router.include_router(indexing_router)
api_router.include_router(semantic_router)
api_router.include_router(graph_router)
api_router.include_router(impact_router)
api_router.include_router(risk_router)
api_router.include_router(devpilot_router)
api_router.include_router(workspace_devpilot_router)
api_router.include_router(testpilot_router)
api_router.include_router(secureflow_router)
api_router.include_router(flowforge_router)
api_router.include_router(devmemory_router)
api_router.include_router(dashboard_router)
api_router.include_router(tickets_router)
api_router.include_router(agents_router)
api_router.include_router(settings_router)
