from __future__ import annotations

import uuid

import pytest

from app.api.v1.schemas_agents import AgentStatusEnum
from app.db.session import get_async_session_factory
from app.services.agent_service import AgentMeshService

# Live workspace and repository verified in Neon DB
WORKSPACE_ID = uuid.UUID("b0191f43-86a3-42fc-a169-c7c8ba88b433")
REPO_ID = uuid.UUID("5866ba57-370a-459d-ba63-c505e3bc9a72")


@pytest.mark.asyncio
async def test_live_neon_db_agent_mesh_telemetry():
    """
    Live Integration Test:
    Connects to the actual configured Neon PostgreSQL database and validates
    that AgentMeshService computes authentic telemetry across all 6 specialist
    agents from persisted records without fabrication or simulation.
    """
    factory = get_async_session_factory()
    async with factory() as db:
        service = AgentMeshService()
        overview = await service.get_mesh_overview(db, WORKSPACE_ID, REPO_ID)

        # 1. Total agents must always equal the 6 specialist systems
        assert overview.total_agents == 6
        assert len(overview.agents) == 6

        # 2. Check agents by ID
        agents_by_id = {a.id: a for a in overview.agents}
        assert set(agents_by_id.keys()) == {
            "devpilot",
            "impactmind",
            "testpilot",
            "secureflow",
            "flowforge",
            "devmemory",
        }

        # 3. DevPilot validation - authentic status AVAILABLE (latest task CREATED, latest terminal COMPLETED)
        devpilot = agents_by_id["devpilot"]
        assert devpilot.name == "DevPilot"
        assert devpilot.status == AgentStatusEnum.AVAILABLE
        assert devpilot.active_executions == 0
        assert devpilot.completed_executions >= 2
        assert devpilot.failed_executions >= 0
        assert devpilot.total_executions >= 8
        assert "total_tasks" in devpilot.metrics

        # 4. ImpactMind validation - authentic status AVAILABLE
        impactmind = agents_by_id["impactmind"]
        assert impactmind.name == "ImpactMind"
        assert impactmind.status == AgentStatusEnum.AVAILABLE
        assert impactmind.active_executions == 0
        assert impactmind.completed_executions >= 10
        assert impactmind.failed_executions == 0
        assert impactmind.total_executions == impactmind.completed_executions
        assert "total_assessments" in impactmind.metrics
        assert "latest_exposure_score" in impactmind.metrics

        # 5. TestPilot validation - authentic status AVAILABLE (latest execution PASSED after subprocess PATH fix)
        testpilot = agents_by_id["testpilot"]
        assert testpilot.name == "TestPilot"
        assert testpilot.status == AgentStatusEnum.AVAILABLE
        assert testpilot.active_executions == 0
        assert testpilot.completed_executions >= 1
        assert testpilot.failed_executions >= 17
        assert testpilot.total_executions == testpilot.completed_executions + testpilot.failed_executions
        assert "total_suites" in testpilot.metrics
        assert "total_executions" in testpilot.metrics

        # 6. SecureFlow validation - authentic status AVAILABLE (all scans PARTIALLY_COMPLETED)
        secureflow = agents_by_id["secureflow"]
        assert secureflow.name == "SecureFlow"
        assert secureflow.status == AgentStatusEnum.AVAILABLE
        assert secureflow.active_executions == 0
        assert secureflow.completed_executions >= 17
        assert secureflow.failed_executions == 0
        assert secureflow.total_executions == secureflow.completed_executions + secureflow.failed_executions
        assert "total_scans" in secureflow.metrics
        assert "open_findings" in secureflow.metrics

        # 7. DevMemory validation - MUST NEVER have active executions
        devmemory = agents_by_id["devmemory"]
        assert devmemory.name == "DevMemory"
        assert devmemory.status == AgentStatusEnum.IDLE
        assert devmemory.active_executions == 0, "DevMemory must never report active executions"
        assert devmemory.total_executions == 0
        assert "total_memories" in devmemory.metrics

        # 8. FlowForge validation - authentic status IDLE
        flowforge = agents_by_id["flowforge"]
        assert flowforge.name == "FlowForge"
        assert flowforge.status == AgentStatusEnum.IDLE
        assert flowforge.active_executions == 0
        assert flowforge.total_executions == 0
        assert "total_workflows" in flowforge.metrics

        # 9. Total tasks executed across active mesh must not include devmemory knowledge entries
        expected_mesh_tasks = sum(a.total_executions for a in overview.agents if a.id != "devmemory")
        assert overview.total_tasks_executed == expected_mesh_tasks
        assert overview.total_tasks_executed >= 52

        # 10. Repository filtering isolation: a non-existent repo should produce IDLE or zero executions
        isolated_repo_id = uuid.uuid4()
        isolated_overview = await service.get_mesh_overview(db, WORKSPACE_ID, isolated_repo_id)
        assert isolated_overview.total_agents == 6
        for agent in isolated_overview.agents:
            assert agent.active_executions == 0
            assert agent.total_executions == 0
            assert len(agent.recent_history) == 0
            assert agent.status == AgentStatusEnum.IDLE
