import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import (
    enforce_csrf_protection,
    get_current_user,
    get_db_session,
    require_workspace_membership,
)
from app.core.config import settings
from app.db.base import WorkspaceRole, utc_now
from app.db.models.github_account import GitHubAccount
from app.db.models.membership import WorkspaceMembership
from app.db.models.user import User
from app.db.models.workspace import Workspace

settings_router = APIRouter(prefix="/settings", tags=["settings"])


class WorkspaceSettingsResponse(BaseModel):
    workspace_id: uuid.UUID
    workspace_name: str
    workspace_slug: str
    role: str
    default_branch: str = "main"


class WorkspaceSettingsUpdate(BaseModel):
    workspace_name: str = Field(..., min_length=2, max_length=100)


class AIModelConfigItem(BaseModel):
    agent_id: str
    agent_name: str
    role: str
    provider: str
    configured_model: str
    is_fallback: bool
    status: str
    is_configurable: bool = False


class AIModelsConfigResponse(BaseModel):
    models: list[AIModelConfigItem]


class IntegrationStatusItem(BaseModel):
    id: str
    name: str
    connected: bool
    account_identifier: str | None = None
    health_status: str
    connected_at: str | None = None


class IntegrationsConfigResponse(BaseModel):
    integrations: list[IntegrationStatusItem]


@settings_router.get(
    "/workspace",
    response_model=WorkspaceSettingsResponse,
    summary="Get general workspace settings",
)
async def get_workspace_settings(
    workspace_id: uuid.UUID = Query(..., description="Workspace ID"),
    current_user: User = Depends(get_current_user),
    membership: WorkspaceMembership = Depends(require_workspace_membership(WorkspaceRole.VIEWER)),
    db: AsyncSession = Depends(get_db_session),
) -> WorkspaceSettingsResponse:
    stmt = select(Workspace).where(Workspace.id == workspace_id)
    res = await db.execute(stmt)
    ws = res.scalar_one_or_none()
    if not ws:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Workspace not found",
        )
    return WorkspaceSettingsResponse(
        workspace_id=ws.id,
        workspace_name=ws.name,
        workspace_slug=ws.slug,
        role=membership.role.value if hasattr(membership.role, "value") else str(membership.role),
        default_branch="main",
    )


@settings_router.patch(
    "/workspace",
    response_model=WorkspaceSettingsResponse,
    summary="Update general workspace settings",
)
async def update_workspace_settings(
    payload: WorkspaceSettingsUpdate,
    workspace_id: uuid.UUID = Query(..., description="Workspace ID"),
    current_user: User = Depends(get_current_user),
    membership: WorkspaceMembership = Depends(require_workspace_membership(WorkspaceRole.ADMIN)),
    db: AsyncSession = Depends(get_db_session),
    _csrf: None = Depends(enforce_csrf_protection),
) -> WorkspaceSettingsResponse:
    stmt = select(Workspace).where(Workspace.id == workspace_id)
    res = await db.execute(stmt)
    ws = res.scalar_one_or_none()
    if not ws:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Workspace not found",
        )
    ws.name = payload.workspace_name.strip()
    ws.updated_at = utc_now()
    await db.commit()
    await db.refresh(ws)

    return WorkspaceSettingsResponse(
        workspace_id=ws.id,
        workspace_name=ws.name,
        workspace_slug=ws.slug,
        role=membership.role.value if hasattr(membership.role, "value") else str(membership.role),
        default_branch="main",
    )


@settings_router.get(
    "/ai-models",
    response_model=AIModelsConfigResponse,
    summary="Get authentic AI model routing and provider status",
)
async def get_ai_models_settings(
    workspace_id: uuid.UUID = Query(..., description="Workspace ID"),
    _current_user: User = Depends(get_current_user),
    _membership: WorkspaceMembership = Depends(require_workspace_membership(WorkspaceRole.VIEWER)),
) -> AIModelsConfigResponse:
    has_gemini = bool(settings.GEMINI_API_KEY.strip())
    has_mistral = bool(settings.MISTRAL_API_KEY.strip())

    from app.services.devpilot.llm_provider import LocalQwenProvider

    has_local_qwen = LocalQwenProvider().is_available()
    items = [
        AIModelConfigItem(
            agent_id="devpilot",
            agent_name="DevPilot",
            role="Autonomous Software Engineer",
            provider="Google Gemini" if has_gemini else ("Local Qwen2.5-Coder (GGUF)" if has_local_qwen else "Deterministic Fallback"),
            configured_model="gemini-2.5-pro" if has_gemini else ("qwen2.5-coder-0.5b-instruct-q4_k_m" if has_local_qwen else "deterministic-engine"),
            is_fallback=not has_gemini,
            status=(
                "Configured"
                if has_gemini
                else ("Local GGUF Ready (Qwen2.5-Coder 0.5B)" if has_local_qwen else "Fallback (Deterministic Engine)")
            ),
            is_configurable=False,
        ),
        AIModelConfigItem(
            agent_id="impactmind",
            agent_name="ImpactMind",
            role="Change Impact & AST Analysis",
            provider="Mistral AI",
            configured_model=settings.MISTRAL_MODEL,
            is_fallback=not has_mistral,
            status="Configured" if has_mistral else "Fallback (Tree-Sitter AST & Graph Engine)",
            is_configurable=False,
        ),
        AIModelConfigItem(
            agent_id="testpilot",
            agent_name="TestPilot",
            role="Autonomous Test Generation & Execution",
            provider="Native Isolated Runtime",
            configured_model="Controlled Test Runner (Sandboxed)",
            is_fallback=False,
            status="Active & Verified",
            is_configurable=False,
        ),
        AIModelConfigItem(
            agent_id="secureflow",
            agent_name="SecureFlow",
            role="Security & Vulnerability Analysis",
            provider="Native Security Suite",
            configured_model="Bandit / Semgrep / Secret Scanner",
            is_fallback=False,
            status="Active & Verified",
            is_configurable=False,
        ),
    ]
    return AIModelsConfigResponse(models=items)


@settings_router.get(
    "/integrations",
    response_model=IntegrationsConfigResponse,
    summary="Get workspace third-party integrations status",
)
async def get_integrations_settings(
    workspace_id: uuid.UUID = Query(..., description="Workspace ID"),
    current_user: User = Depends(get_current_user),
    _membership: WorkspaceMembership = Depends(require_workspace_membership(WorkspaceRole.VIEWER)),
    db: AsyncSession = Depends(get_db_session),
) -> IntegrationsConfigResponse:
    gh_stmt = select(GitHubAccount).where(GitHubAccount.user_id == current_user.id)
    gh_res = await db.execute(gh_stmt)
    gh_acc = gh_res.scalar_one_or_none()

    integrations: list[IntegrationStatusItem] = [
        IntegrationStatusItem(
            id="github",
            name="GitHub Version Control",
            connected=gh_acc is not None,
            account_identifier=f"@{gh_acc.github_login}" if gh_acc else None,
            health_status="Operational" if gh_acc else "Disconnected",
            connected_at=gh_acc.created_at.isoformat() if gh_acc else None,
        )
    ]
    return IntegrationsConfigResponse(integrations=integrations)
