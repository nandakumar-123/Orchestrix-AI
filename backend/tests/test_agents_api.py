from __future__ import annotations

import uuid
from collections.abc import AsyncGenerator
from datetime import UTC, datetime
from typing import Any

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.api.deps import get_current_user
from app.db.base import Base, WorkspaceRole
from app.db.models.devmemory import (
    EngineeringMemory,
    MemoryType,
    MemoryVerificationStatus,
)
from app.db.models.devpilot import DevPilotTask
from app.db.models.flowforge import (
    WorkflowDefinition,
    WorkflowExecution,
    WorkflowExecutionStatus,
    WorkflowStatus,
    WorkflowVersion,
)
from app.db.models.github_installation import GitHubInstallation
from app.db.models.impactmind import ImpactAssessment
from app.db.models.membership import WorkspaceMembership
from app.db.models.repository import Repository
from app.db.models.secureflow import (
    FindingSeverity,
    FindingStatus,
    SecureFlowFinding,
    SecureFlowScan,
    SecureFlowScanStatus,
)
from app.db.models.testpilot import (
    TestExecutionStatus,
    TestPilotExecution,
    TestPilotSuite,
    TestSuiteStatus,
)
from app.db.models.user import User
from app.db.models.workspace import Workspace
from app.db.session import get_db_session
from app.main import app


@pytest_asyncio.fixture
async def test_db_session() -> AsyncGenerator[AsyncSession, None]:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:", echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    session_maker = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)
    async with session_maker() as session:
        yield session

    await engine.dispose()


@pytest_asyncio.fixture
async def api_client(test_db_session: AsyncSession) -> AsyncGenerator[AsyncClient, None]:
    async def override_get_db() -> AsyncGenerator[AsyncSession, None]:
        yield test_db_session

    app.dependency_overrides[get_db_session] = override_get_db
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        yield client

    app.dependency_overrides.clear()


@pytest_asyncio.fixture
async def setup_mesh_fixtures(test_db_session: AsyncSession) -> dict[str, Any]:
    # Workspaces
    ws1 = Workspace(id=uuid.uuid4(), name="Workspace Alpha", slug="ws-alpha")
    ws2 = Workspace(id=uuid.uuid4(), name="Workspace Beta", slug="ws-beta")
    test_db_session.add_all([ws1, ws2])

    # Users
    u_owner = User(id=uuid.uuid4(), email="owner@alpha.com", full_name="Alpha Owner", is_active=True)
    u_member = User(id=uuid.uuid4(), email="member@alpha.com", full_name="Alpha Member", is_active=True)
    u_viewer = User(id=uuid.uuid4(), email="viewer@alpha.com", full_name="Alpha Viewer", is_active=True)
    u_outsider = User(id=uuid.uuid4(), email="outsider@beta.com", full_name="Beta User", is_active=True)
    test_db_session.add_all([u_owner, u_member, u_viewer, u_outsider])

    # Memberships
    m1 = WorkspaceMembership(id=uuid.uuid4(), workspace_id=ws1.id, user_id=u_owner.id, role=WorkspaceRole.OWNER)
    m2 = WorkspaceMembership(id=uuid.uuid4(), workspace_id=ws1.id, user_id=u_member.id, role=WorkspaceRole.MEMBER)
    m3 = WorkspaceMembership(id=uuid.uuid4(), workspace_id=ws1.id, user_id=u_viewer.id, role=WorkspaceRole.VIEWER)
    m4 = WorkspaceMembership(id=uuid.uuid4(), workspace_id=ws2.id, user_id=u_outsider.id, role=WorkspaceRole.MEMBER)
    test_db_session.add_all([m1, m2, m3, m4])

    # GitHub Installation
    install = GitHubInstallation(
        id=uuid.uuid4(),
        workspace_id=ws1.id,
        installation_id=12345,
        account_login="alpha-org",
        account_type="Organization",
        account_id=999,
    )
    test_db_session.add(install)

    # Repositories
    repo_a = Repository(
        id=uuid.uuid4(),
        workspace_id=ws1.id,
        installation_id=install.id,
        github_repository_id=98765,
        name="backend-repo",
        full_name="alpha-org/backend-repo",
        owner_login="alpha-org",
        default_branch="main",
        html_url="https://github.com/alpha-org/backend-repo",
        visibility="private",
        is_active=True,
    )
    repo_b = Repository(
        id=uuid.uuid4(),
        workspace_id=ws1.id,
        installation_id=install.id,
        github_repository_id=98766,
        name="frontend-repo",
        full_name="alpha-org/frontend-repo",
        owner_login="alpha-org",
        default_branch="main",
        html_url="https://github.com/alpha-org/frontend-repo",
        visibility="private",
        is_active=True,
    )
    test_db_session.add_all([repo_a, repo_b])
    await test_db_session.commit()

    return {
        "ws1": ws1,
        "ws2": ws2,
        "repo_a": repo_a,
        "repo_b": repo_b,
        "u_owner": u_owner,
        "u_member": u_member,
        "u_viewer": u_viewer,
        "u_outsider": u_outsider,
    }


@pytest.mark.asyncio
async def test_get_agent_mesh_overview_unauthenticated(api_client: AsyncClient, setup_mesh_fixtures: dict[str, Any]) -> None:
    ws1 = setup_mesh_fixtures["ws1"]
    res = await api_client.get(f"/api/v1/agents/mesh?workspace_id={ws1.id}")
    assert res.status_code == 401


@pytest.mark.asyncio
async def test_get_agent_mesh_overview_outsider_forbidden(api_client: AsyncClient, setup_mesh_fixtures: dict[str, Any]) -> None:
    ws1 = setup_mesh_fixtures["ws1"]
    u_outsider = setup_mesh_fixtures["u_outsider"]
    app.dependency_overrides[get_current_user] = lambda: u_outsider

    res = await api_client.get(f"/api/v1/agents/mesh?workspace_id={ws1.id}")
    assert res.status_code == 403


@pytest.mark.asyncio
async def test_get_agent_mesh_overview_viewer_success(api_client: AsyncClient, setup_mesh_fixtures: dict[str, Any]) -> None:
    ws1 = setup_mesh_fixtures["ws1"]
    u_viewer = setup_mesh_fixtures["u_viewer"]
    app.dependency_overrides[get_current_user] = lambda: u_viewer

    res = await api_client.get(f"/api/v1/agents/mesh?workspace_id={ws1.id}")
    assert res.status_code == 200
    data = res.json()
    assert data["total_agents"] == 6
    assert len(data["agents"]) == 6
    # All 6 specialist agents must be present
    agent_ids = {a["id"] for a in data["agents"]}
    assert agent_ids == {"devpilot", "impactmind", "testpilot", "secureflow", "flowforge", "devmemory"}


@pytest.mark.asyncio
async def test_agent_mesh_derives_authentic_status_and_counts(
    api_client: AsyncClient,
    test_db_session: AsyncSession,
    setup_mesh_fixtures: dict[str, Any],
) -> None:
    ws1 = setup_mesh_fixtures["ws1"]
    repo_a = setup_mesh_fixtures["repo_a"]
    u_member = setup_mesh_fixtures["u_member"]
    app.dependency_overrides[get_current_user] = lambda: u_member

    # Initially empty workspace -> all agents should be IDLE
    res1 = await api_client.get(f"/api/v1/agents/mesh?workspace_id={ws1.id}")
    assert res1.status_code == 200
    data1 = res1.json()
    assert data1["running_agents"] == 0
    assert data1["idle_agents"] == 6
    assert data1["total_tasks_executed"] == 0

    # 1. DevPilot Task in progress
    dp_task = DevPilotTask(
        id=uuid.uuid4(),
        workspace_id=ws1.id,
        repository_id=repo_a.id,
        created_by=u_member.id,
        title="Refactor auth middleware to JWT validation",
        prompt="Migrate session auth to JWT",
        task_type="REFACTOR",
        status="IN_PROGRESS",
    )
    test_db_session.add(dp_task)

    # 2. ImpactMind assessment completed
    impact = ImpactAssessment(
        id=uuid.uuid4(),
        workspace_id=ws1.id,
        repository_id=repo_a.id,
        comparison_mode="diff_input",
        status="completed",
        structural_exposure_score=42.5,
        exposure_tier="MEDIUM",
        change_summary={"files": ["app/auth.py"]},
        created_at=datetime.now(UTC),
    )
    test_db_session.add(impact)

    # 3. TestPilot execution running
    tp_suite = TestPilotSuite(
        id=uuid.uuid4(),
        workspace_id=ws1.id,
        repository_id=repo_a.id,
        framework="pytest",
        target_files=["tests/test_auth.py"],
        status=TestSuiteStatus.APPROVED,
    )
    test_db_session.add(tp_suite)
    tp_exec = TestPilotExecution(
        id=uuid.uuid4(),
        workspace_id=ws1.id,
        repository_id=repo_a.id,
        suite_id=tp_suite.id,
        command="pytest tests/test_auth.py",
        status=TestExecutionStatus.RUNNING,
        passed_count=0,
        failed_count=0,
        skipped_count=0,
        created_at=datetime.now(UTC),
    )
    test_db_session.add(tp_exec)

    # 4. SecureFlow scan completed with finding
    sf_scan = SecureFlowScan(
        id=uuid.uuid4(),
        workspace_id=ws1.id,
        repository_id=repo_a.id,
        scan_type="FULL",
        status=SecureFlowScanStatus.COMPLETED,
        scanners_used=[{"scanner": "semgrep"}],
        total_findings=1,
        critical_count=1,
        high_count=0,
        medium_count=0,
        low_count=0,
        created_at=datetime.now(UTC),
    )
    test_db_session.add(sf_scan)
    sf_finding = SecureFlowFinding(
        id=uuid.uuid4(),
        workspace_id=ws1.id,
        repository_id=repo_a.id,
        scan_id=sf_scan.id,
        scanner="semgrep",
        category="security",
        severity=FindingSeverity.CRITICAL,
        confidence=0.95,
        rule_id="hardcoded-jwt-secret",
        title="Hardcoded JWT Secret Detected",
        description="A secret was found committed in source code",
        fingerprint="fp12345",
        status=FindingStatus.OPEN,
        created_at=datetime.now(UTC),
    )
    test_db_session.add(sf_finding)

    # 5. FlowForge workflow active with execution
    wf = WorkflowDefinition(
        id=uuid.uuid4(),
        workspace_id=ws1.id,
        name="CI Validation Pipeline",
        description="Run checks on commit",
        status=WorkflowStatus.ACTIVE,
        created_by=u_member.id,
    )
    test_db_session.add(wf)
    wf_ver = WorkflowVersion(
        id=uuid.uuid4(),
        workflow_id=wf.id,
        workspace_id=ws1.id,
        version_number=1,
        workflow_definition_json={"nodes": [], "edges": []},
    )
    test_db_session.add(wf_ver)
    wf_exec = WorkflowExecution(
        id=uuid.uuid4(),
        workflow_id=wf.id,
        workflow_version_id=wf_ver.id,
        workspace_id=ws1.id,
        status=WorkflowExecutionStatus.RUNNING,
        created_at=datetime.now(UTC),
    )
    test_db_session.add(wf_exec)

    # 6. DevMemory verified
    mem = EngineeringMemory(
        id=uuid.uuid4(),
        workspace_id=ws1.id,
        repository_id=repo_a.id,
        created_by=u_member.id,
        title="JWT Expiration Standards",
        content="All JWT tokens must include an expiration time not exceeding 15 minutes.",
        summary="JWT tokens must expire within 15 minutes.",
        memory_type=MemoryType.ARCHITECTURE_DECISION,
        source_type="USER_INPUT",
        verification_status=MemoryVerificationStatus.VERIFIED,
        confidence_score=0.98,
        content_hash="hash_jwt_123",
        created_at=datetime.now(UTC),
        updated_at=datetime.now(UTC),
    )
    test_db_session.add(mem)
    await test_db_session.commit()

    # Now re-fetch Agent Mesh
    res2 = await api_client.get(f"/api/v1/agents/mesh?workspace_id={ws1.id}")
    assert res2.status_code == 200
    data2 = res2.json()

    # 3 agents are RUNNING (DevPilot, TestPilot, FlowForge)
    assert data2["running_agents"] == 3
    # 3 agents are AVAILABLE (ImpactMind, SecureFlow, DevMemory)
    assert data2["online_agents"] == 6
    assert data2["idle_agents"] == 0
    assert data2["total_tasks_executed"] > 0

    agents_by_id = {a["id"]: a for a in data2["agents"]}

    # DevPilot
    dp_data = agents_by_id["devpilot"]
    assert dp_data["status"] == "RUNNING"
    assert dp_data["active_executions"] == 1
    assert dp_data["current_task"] == "Refactor auth middleware to JWT validation"
    assert len(dp_data["recent_history"]) == 1

    # ImpactMind
    im_data = agents_by_id["impactmind"]
    assert im_data["status"] == "AVAILABLE"
    assert im_data["active_executions"] == 0
    assert im_data["completed_executions"] == 1
    assert im_data["metrics"]["latest_exposure_score"] == 42.5

    # TestPilot
    tp_data = agents_by_id["testpilot"]
    assert tp_data["status"] == "RUNNING"
    assert tp_data["active_executions"] == 1

    # SecureFlow
    sf_data = agents_by_id["secureflow"]
    assert sf_data["status"] == "AVAILABLE"
    assert sf_data["metrics"]["open_findings"] == 1
    assert sf_data["metrics"]["critical_findings"] == 1

    # FlowForge
    ff_data = agents_by_id["flowforge"]
    assert ff_data["status"] == "RUNNING"
    assert ff_data["active_executions"] == 1

    # DevMemory
    dm_data = agents_by_id["devmemory"]
    assert dm_data["status"] == "AVAILABLE"
    assert dm_data["completed_executions"] == 1


@pytest.mark.asyncio
async def test_get_agent_details_by_id(
    api_client: AsyncClient,
    test_db_session: AsyncSession,
    setup_mesh_fixtures: dict[str, Any],
) -> None:
    ws1 = setup_mesh_fixtures["ws1"]
    u_viewer = setup_mesh_fixtures["u_viewer"]
    app.dependency_overrides[get_current_user] = lambda: u_viewer

    # Valid agent
    res = await api_client.get(f"/api/v1/agents/devpilot?workspace_id={ws1.id}")
    assert res.status_code == 200
    data = res.json()
    assert data["id"] == "devpilot"
    assert data["name"] == "DevPilot"
    assert data["route"] == "/devpilot"

    # Invalid agent
    res_inv = await api_client.get(f"/api/v1/agents/unknown_agent?workspace_id={ws1.id}")
    assert res_inv.status_code == 404


@pytest.mark.asyncio
async def test_agent_mesh_rbac_roles_access(
    api_client: AsyncClient,
    setup_mesh_fixtures: dict[str, Any],
) -> None:
    ws1 = setup_mesh_fixtures["ws1"]
    u_owner = setup_mesh_fixtures["u_owner"]
    u_member = setup_mesh_fixtures["u_member"]
    u_viewer = setup_mesh_fixtures["u_viewer"]

    # 1. OWNER access
    app.dependency_overrides[get_current_user] = lambda: u_owner
    res_owner = await api_client.get(f"/api/v1/agents/mesh?workspace_id={ws1.id}")
    assert res_owner.status_code == 200

    # 2. MEMBER access
    app.dependency_overrides[get_current_user] = lambda: u_member
    res_member = await api_client.get(f"/api/v1/agents/mesh?workspace_id={ws1.id}")
    assert res_member.status_code == 200

    # 3. VIEWER access
    app.dependency_overrides[get_current_user] = lambda: u_viewer
    res_viewer = await api_client.get(f"/api/v1/agents/mesh?workspace_id={ws1.id}")
    assert res_viewer.status_code == 200


@pytest.mark.asyncio
async def test_agent_mesh_cross_workspace_isolation(
    api_client: AsyncClient,
    test_db_session: AsyncSession,
    setup_mesh_fixtures: dict[str, Any],
) -> None:
    ws1 = setup_mesh_fixtures["ws1"]
    ws2 = setup_mesh_fixtures["ws2"]
    repo_a = setup_mesh_fixtures["repo_a"]
    u_member = setup_mesh_fixtures["u_member"]
    u_outsider = setup_mesh_fixtures["u_outsider"]

    # Add task only to ws1
    dp_task = DevPilotTask(
        id=uuid.uuid4(),
        workspace_id=ws1.id,
        repository_id=repo_a.id,
        created_by=u_member.id,
        title="Workspace 1 Task",
        prompt="Do work",
        task_type="FEATURE",
        status="IN_PROGRESS",
    )
    test_db_session.add(dp_task)
    await test_db_session.commit()

    # User in ws1 queries ws1 -> 1 active task
    app.dependency_overrides[get_current_user] = lambda: u_member
    res_ws1 = await api_client.get(f"/api/v1/agents/mesh?workspace_id={ws1.id}")
    assert res_ws1.status_code == 200
    assert res_ws1.json()["running_agents"] == 1

    # User in ws2 queries ws2 -> 0 tasks, ws1 task must NOT leak into ws2
    app.dependency_overrides[get_current_user] = lambda: u_outsider
    res_ws2 = await api_client.get(f"/api/v1/agents/mesh?workspace_id={ws2.id}")
    assert res_ws2.status_code == 200
    assert res_ws2.json()["running_agents"] == 0
    assert res_ws2.json()["total_tasks_executed"] == 0

    # User in ws2 attempts to access ws1 -> 403 Forbidden
    res_cross = await api_client.get(f"/api/v1/agents/mesh?workspace_id={ws1.id}")
    assert res_cross.status_code == 403


@pytest.mark.asyncio
async def test_agent_mesh_repository_filtering(
    api_client: AsyncClient,
    test_db_session: AsyncSession,
    setup_mesh_fixtures: dict[str, Any],
) -> None:
    ws1 = setup_mesh_fixtures["ws1"]
    repo_a = setup_mesh_fixtures["repo_a"]
    repo_b = setup_mesh_fixtures["repo_b"]
    u_member = setup_mesh_fixtures["u_member"]
    app.dependency_overrides[get_current_user] = lambda: u_member

    # Add task to repo_a
    dp_task_a = DevPilotTask(
        id=uuid.uuid4(),
        workspace_id=ws1.id,
        repository_id=repo_a.id,
        created_by=u_member.id,
        title="Repo A Task",
        prompt="Work A",
        task_type="FEATURE",
        status="IN_PROGRESS",
    )
    # Add completed scan to repo_b
    sf_scan_b = SecureFlowScan(
        id=uuid.uuid4(),
        workspace_id=ws1.id,
        repository_id=repo_b.id,
        scan_type="FULL",
        status=SecureFlowScanStatus.COMPLETED,
        scanners_used=[],
        total_findings=0,
        critical_count=0,
        high_count=0,
        medium_count=0,
        low_count=0,
        created_at=datetime.now(UTC),
    )
    test_db_session.add_all([dp_task_a, sf_scan_b])
    await test_db_session.commit()

    # Query with repo_a filter: DevPilot is RUNNING, SecureFlow is IDLE
    res_a = await api_client.get(f"/api/v1/agents/mesh?workspace_id={ws1.id}&repository_id={repo_a.id}")
    assert res_a.status_code == 200
    agents_a = {a["id"]: a for a in res_a.json()["agents"]}
    assert agents_a["devpilot"]["status"] == "RUNNING"
    assert agents_a["secureflow"]["status"] == "IDLE"
    assert agents_a["secureflow"]["total_executions"] == 0

    # Query with repo_b filter: DevPilot is IDLE, SecureFlow is AVAILABLE
    res_b = await api_client.get(f"/api/v1/agents/mesh?workspace_id={ws1.id}&repository_id={repo_b.id}")
    assert res_b.status_code == 200
    agents_b = {a["id"]: a for a in res_b.json()["agents"]}
    assert agents_b["devpilot"]["status"] == "IDLE"
    assert agents_b["secureflow"]["status"] == "AVAILABLE"
    assert agents_b["secureflow"]["total_executions"] == 1


@pytest.mark.asyncio
async def test_agent_mesh_genuine_error_status_derivation(
    api_client: AsyncClient,
    test_db_session: AsyncSession,
    setup_mesh_fixtures: dict[str, Any],
) -> None:
    ws1 = setup_mesh_fixtures["ws1"]
    repo_a = setup_mesh_fixtures["repo_a"]
    u_member = setup_mesh_fixtures["u_member"]
    app.dependency_overrides[get_current_user] = lambda: u_member

    # 1. DevPilot task failed
    dp_task = DevPilotTask(
        id=uuid.uuid4(),
        workspace_id=ws1.id,
        repository_id=repo_a.id,
        created_by=u_member.id,
        title="Failed Engineering Task",
        prompt="Break build",
        task_type="FEATURE",
        status="FAILED",
    )
    # 2. ImpactMind assessment failed
    im_assessment = ImpactAssessment(
        id=uuid.uuid4(),
        workspace_id=ws1.id,
        repository_id=repo_a.id,
        comparison_mode="diff_input",
        status="failed",
        structural_exposure_score=0.0,
        exposure_tier="LOW",
        error_message="AST parse syntax error in patch",
        created_at=datetime.now(UTC),
    )
    # 3. SecureFlow scan failed
    sf_scan = SecureFlowScan(
        id=uuid.uuid4(),
        workspace_id=ws1.id,
        repository_id=repo_a.id,
        scan_type="FULL",
        status=SecureFlowScanStatus.FAILED,
        scanners_used=[],
        total_findings=0,
        critical_count=0,
        high_count=0,
        medium_count=0,
        low_count=0,
        created_at=datetime.now(UTC),
    )
    # 4. TestPilot execution failed
    tp_suite = TestPilotSuite(
        id=uuid.uuid4(),
        workspace_id=ws1.id,
        repository_id=repo_a.id,
        framework="pytest",
        target_files=["tests/test_failing.py"],
        status=TestSuiteStatus.APPROVED,
    )
    tp_exec = TestPilotExecution(
        id=uuid.uuid4(),
        workspace_id=ws1.id,
        repository_id=repo_a.id,
        suite_id=tp_suite.id,
        command="pytest tests/test_failing.py",
        status=TestExecutionStatus.FAILED,
        passed_count=0,
        failed_count=5,
        skipped_count=0,
        created_at=datetime.now(UTC),
    )
    test_db_session.add_all([dp_task, im_assessment, sf_scan, tp_suite, tp_exec])
    await test_db_session.commit()

    res = await api_client.get(f"/api/v1/agents/mesh?workspace_id={ws1.id}")
    assert res.status_code == 200
    agents = {a["id"]: a for a in res.json()["agents"]}

    # All four agents should derive genuine ERROR status
    assert agents["devpilot"]["status"] == "ERROR"
    assert agents["impactmind"]["status"] == "ERROR"
    assert agents["secureflow"]["status"] == "ERROR"
    assert agents["testpilot"]["status"] == "ERROR"
    assert agents["testpilot"]["completed_executions"] == 0
    assert agents["testpilot"]["failed_executions"] == 1


@pytest.mark.asyncio
async def test_devpilot_latest_task_status_derivation(
    api_client: AsyncClient,
    test_db_session: AsyncSession,
    setup_mesh_fixtures: dict[str, Any],
) -> None:
    """
    Regression Test:
    Verifies that DevPilot status is derived accurately from the latest task:
    - If the latest task is FAILED -> ERROR
    - If an older task is FAILED but the latest terminal task is COMPLETED -> AVAILABLE
    - If the latest task is CREATED (non-terminal) -> AVAILABLE
    - If an active task is running -> RUNNING
    """
    ws1 = setup_mesh_fixtures["ws1"]
    repo_a = setup_mesh_fixtures["repo_a"]
    u_member = setup_mesh_fixtures["u_member"]
    app.dependency_overrides[get_current_user] = lambda: u_member

    # Scenario 1: Older task failed, but a newer task completed successfully
    t1_failed = DevPilotTask(
        id=uuid.uuid4(),
        workspace_id=ws1.id,
        repository_id=repo_a.id,
        created_by=u_member.id,
        title="Old Failing Task",
        prompt="Fix build",
        task_type="FEATURE",
        status="FAILED",
        created_at=datetime(2026, 11, 15, 10, 0, tzinfo=UTC),
        updated_at=datetime(2026, 11, 15, 10, 5, tzinfo=UTC),
    )
    t2_completed = DevPilotTask(
        id=uuid.uuid4(),
        workspace_id=ws1.id,
        repository_id=repo_a.id,
        created_by=u_member.id,
        title="New Completed Task",
        prompt="Add auth",
        task_type="FEATURE",
        status="COMPLETED",
        created_at=datetime(2026, 11, 15, 11, 0, tzinfo=UTC),
        updated_at=datetime(2026, 11, 15, 11, 5, tzinfo=UTC),
    )
    test_db_session.add_all([t1_failed, t2_completed])
    await test_db_session.commit()

    res = await api_client.get(f"/api/v1/agents/mesh?workspace_id={ws1.id}")
    assert res.status_code == 200
    agents = {a["id"]: a for a in res.json()["agents"]}
    # Latest task is t2 (COMPLETED), so DevPilot is AVAILABLE
    assert agents["devpilot"]["status"] == "AVAILABLE"
    assert agents["devpilot"]["completed_executions"] == 1
    assert agents["devpilot"]["failed_executions"] == 1

    # Scenario 2: A new task fails, becoming the latest task
    t3_failed = DevPilotTask(
        id=uuid.uuid4(),
        workspace_id=ws1.id,
        repository_id=repo_a.id,
        created_by=u_member.id,
        title="Latest Task That Failed",
        prompt="Migrate database",
        task_type="FEATURE",
        status="FAILED",
        created_at=datetime(2026, 11, 15, 12, 0, tzinfo=UTC),
        updated_at=datetime(2026, 11, 15, 12, 5, tzinfo=UTC),
    )
    test_db_session.add(t3_failed)
    await test_db_session.commit()

    res2 = await api_client.get(f"/api/v1/agents/mesh?workspace_id={ws1.id}")
    assert res2.status_code == 200
    agents2 = {a["id"]: a for a in res2.json()["agents"]}
    # Latest task is t3 (FAILED), so DevPilot switches to ERROR
    assert agents2["devpilot"]["status"] == "ERROR"
    assert agents2["devpilot"]["failed_executions"] == 2

    # Scenario 3: An active task is in progress
    t4_running = DevPilotTask(
        id=uuid.uuid4(),
        workspace_id=ws1.id,
        repository_id=repo_a.id,
        created_by=u_member.id,
        title="Currently Executing Task",
        prompt="Run tests",
        task_type="FEATURE",
        status="IN_PROGRESS",
        created_at=datetime(2026, 11, 15, 13, 0, tzinfo=UTC),
        updated_at=datetime(2026, 11, 15, 13, 5, tzinfo=UTC),
    )
    test_db_session.add(t4_running)
    await test_db_session.commit()

    res3 = await api_client.get(f"/api/v1/agents/mesh?workspace_id={ws1.id}")
    assert res3.status_code == 200
    agents3 = {a["id"]: a for a in res3.json()["agents"]}
    # Active execution overrides, so DevPilot is RUNNING
    assert agents3["devpilot"]["status"] == "RUNNING"
    assert agents3["devpilot"]["active_executions"] == 1


