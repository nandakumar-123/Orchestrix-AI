from __future__ import annotations

import logging
import uuid
from typing import TYPE_CHECKING

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, require_workspace_membership
from app.api.v1.schemas_agents import AgentMeshItem, AgentMeshResponse
from app.db.base import WorkspaceRole
from app.db.models.membership import WorkspaceMembership
from app.db.models.user import User
from app.db.session import get_db_session

if TYPE_CHECKING:
    from app.services.agent_service import AgentMeshService

logger = logging.getLogger("orchestrix.api.agents")

agents_router = APIRouter(prefix="/agents", tags=["agents"])

_agent_mesh_service: AgentMeshService | None = None


def get_agent_mesh_service() -> AgentMeshService:
    global _agent_mesh_service
    if _agent_mesh_service is None:
        from app.services.agent_service import AgentMeshService

        _agent_mesh_service = AgentMeshService()
    return _agent_mesh_service


@agents_router.get(
    "/mesh",
    response_model=AgentMeshResponse,
    status_code=status.HTTP_200_OK,
    summary="Get aggregated AI Agent Mesh status, execution counts, and recent telemetry",
)
async def get_agent_mesh_overview(
    workspace_id: uuid.UUID = Query(..., description="Workspace tenant identifier"),
    repository_id: uuid.UUID | None = Query(default=None, description="Optional repository filter"),
    current_user: User = Depends(get_current_user),
    _membership: WorkspaceMembership = Depends(require_workspace_membership(WorkspaceRole.VIEWER)),
    db: AsyncSession = Depends(get_db_session),
    service: AgentMeshService = Depends(get_agent_mesh_service),
) -> AgentMeshResponse:
    """
    Retrieve real-time operational status, execution metrics, and recent activity
    for all 6 specialist AI agents in the workspace mesh.
    Derives state strictly from authentic database records without fabrication.
    """
    try:
        return await service.get_mesh_overview(
            db=db,
            workspace_id=workspace_id,
            repository_id=repository_id,
        )
    except Exception as e:
        logger.exception(f"Error fetching agent mesh overview: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve agent mesh overview: {e}",
        ) from e


@agents_router.get(
    "/{agent_id}",
    response_model=AgentMeshItem,
    status_code=status.HTTP_200_OK,
    summary="Get detailed telemetry and execution history for a specific specialist agent",
)
async def get_agent_details(
    agent_id: str,
    workspace_id: uuid.UUID = Query(..., description="Workspace tenant identifier"),
    repository_id: uuid.UUID | None = Query(default=None, description="Optional repository filter"),
    current_user: User = Depends(get_current_user),
    _membership: WorkspaceMembership = Depends(require_workspace_membership(WorkspaceRole.VIEWER)),
    db: AsyncSession = Depends(get_db_session),
    service: AgentMeshService = Depends(get_agent_mesh_service),
) -> AgentMeshItem:
    """
    Retrieve detailed operational telemetry, metrics, and recent execution history
    for an individual specialist agent.
    """
    normalized_id = agent_id.strip().lower()
    valid_agents = {"devpilot", "impactmind", "testpilot", "secureflow", "flowforge", "devmemory"}
    if normalized_id not in valid_agents:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Agent '{agent_id}' is not recognized in the AI Agent Mesh. Valid agents: {', '.join(sorted(valid_agents))}",
        )

    mesh = await service.get_mesh_overview(
        db=db,
        workspace_id=workspace_id,
        repository_id=repository_id,
    )
    for agent in mesh.agents:
        if agent.id == normalized_id:
            return agent

    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail=f"Agent '{agent_id}' not found in the mesh",
    )
