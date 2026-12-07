from __future__ import annotations

import logging
import uuid
from datetime import UTC, datetime

from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.schemas_agents import (
    AgentExecutionSummary,
    AgentMeshItem,
    AgentMeshResponse,
    AgentStatusEnum,
)
from app.db.models.devmemory import EngineeringMemory, MemoryVerificationStatus
from app.db.models.devpilot import DevPilotTask
from app.db.models.flowforge import (
    WorkflowDefinition,
    WorkflowExecution,
    WorkflowExecutionStatus,
    WorkflowStatus,
)
from app.db.models.impactmind import ImpactAssessment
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
)

logger = logging.getLogger("orchestrix.services.agent_mesh")


def _normalize_dt(dt: datetime | None) -> datetime:
    """Normalize datetime to timezone-aware UTC for robust comparisons across drivers."""
    if dt is None:
        return datetime.min.replace(tzinfo=UTC)
    if dt.tzinfo is None:
        return dt.replace(tzinfo=UTC)
    return dt


class AgentMeshService:
    """
    Coordinates and computes authentic operational status, execution counts,
    and historical telemetry for all specialist AI agents in the mesh.
    Never fabricates state; derives metrics strictly from persisted records.
    """

    async def get_mesh_overview(
        self,
        db: AsyncSession,
        workspace_id: uuid.UUID,
        repository_id: uuid.UUID | None = None,
    ) -> AgentMeshResponse:
        agents: list[AgentMeshItem] = []

        # Determine active connected repositories for workspace-wide operational telemetry
        active_repo_ids: list[uuid.UUID] | None = None
        if repository_id is None:
            active_repos_stmt = select(Repository.id).where(
                Repository.workspace_id == workspace_id,
                Repository.is_active.is_(True),
            )
            active_repos_res = await db.execute(active_repos_stmt)
            active_repo_ids = [row[0] for row in active_repos_res.all()]

        # =====================================================================
        # 1. DevPilot — Autonomous AI Software Engineer
        # =====================================================================
        if repository_id:
            dp_stmt = (
                select(DevPilotTask)
                .where(
                    DevPilotTask.workspace_id == workspace_id,
                    DevPilotTask.repository_id == repository_id,
                )
                .order_by(desc(DevPilotTask.updated_at), desc(DevPilotTask.created_at))
            )
            dp_res = await db.execute(dp_stmt)
            dp_tasks = list(dp_res.scalars().all())
        elif active_repo_ids:
            dp_stmt = (
                select(DevPilotTask)
                .where(
                    DevPilotTask.workspace_id == workspace_id,
                    DevPilotTask.repository_id.in_(active_repo_ids),
                )
                .order_by(desc(DevPilotTask.updated_at), desc(DevPilotTask.created_at))
            )
            dp_res = await db.execute(dp_stmt)
            dp_tasks = list(dp_res.scalars().all())
        else:
            dp_tasks = []

        dp_active_statuses = {
            "PLANNING",
            "GENERATING",
            "VALIDATING",
            "IN_PROGRESS",
            "ANALYZING",
            "REVIEWING",
            "APPLYING",
        }
        dp_active = sum(
            1
            for t in dp_tasks
            if (t.status.value if hasattr(t.status, "value") else str(t.status)).upper()
            in dp_active_statuses
        )
        dp_completed = sum(
            1
            for t in dp_tasks
            if (t.status.value if hasattr(t.status, "value") else str(t.status)).upper()
            == "COMPLETED"
        )
        dp_failed = sum(
            1
            for t in dp_tasks
            if (t.status.value if hasattr(t.status, "value") else str(t.status)).upper()
            == "FAILED"
        )
        dp_latest_time = max((t.updated_at for t in dp_tasks), default=None)
        dp_current = next(
            (
                t.title
                for t in dp_tasks
                if (t.status.value if hasattr(t.status, "value") else str(t.status)).upper()
                in dp_active_statuses
            ),
            None,
        )

        dp_status = (
            AgentStatusEnum.RUNNING
            if dp_active > 0
            else (
                AgentStatusEnum.ERROR
                if dp_tasks and (dp_tasks[0].status.value if hasattr(dp_tasks[0].status, "value") else str(dp_tasks[0].status)).upper() == "FAILED"
                else (AgentStatusEnum.AVAILABLE if len(dp_tasks) > 0 else AgentStatusEnum.IDLE)
            )
        )

        dp_history = [
            AgentExecutionSummary(
                id=str(t.id),
                title=t.title,
                status=t.status.value if hasattr(t.status, "value") else str(t.status),
                created_at=t.created_at,
                completed_at=t.updated_at if (hasattr(t, "status") and str(t.status) in ("COMPLETED", "FAILED")) else None,
                details=f"Type: {t.task_type} | Base SHA: {(t.base_commit_sha[:7] if t.base_commit_sha else 'HEAD')}",
            )
            for t in dp_tasks[:5]
        ]

        agents.append(
            AgentMeshItem(
                id="devpilot",
                name="DevPilot",
                role="Autonomous Software Engineer",
                purpose="Plans, writes, and implements code changes autonomously with human approval gates.",
                icon_name="Code2",
                route="/devpilot",
                status=dp_status,
                active_executions=dp_active,
                completed_executions=dp_completed,
                failed_executions=dp_failed,
                total_executions=len(dp_tasks),
                last_execution_time=dp_latest_time,
                current_task=dp_current,
                capabilities=[
                    "Autonomous Code Generation",
                    "Deterministic Plan Verification",
                    "AST Validation",
                    "Human-in-the-Loop Review",
                ],
                metrics={
                    "total_tasks": len(dp_tasks),
                    "active_tasks": dp_active,
                    "completed_tasks": dp_completed,
                    "failed_tasks": dp_failed,
                },
                recent_history=dp_history,
            )
        )

        # =====================================================================
        # 2. ImpactMind — Change Blast Radius & Regression Analyst
        # =====================================================================
        if repository_id:
            im_stmt = (
                select(ImpactAssessment)
                .where(
                    ImpactAssessment.workspace_id == workspace_id,
                    ImpactAssessment.repository_id == repository_id,
                )
                .order_by(desc(ImpactAssessment.created_at))
            )
            im_res = await db.execute(im_stmt)
            assessments = list(im_res.scalars().all())
        elif active_repo_ids:
            im_stmt = (
                select(ImpactAssessment)
                .where(
                    ImpactAssessment.workspace_id == workspace_id,
                    ImpactAssessment.repository_id.in_(active_repo_ids),
                )
                .order_by(desc(ImpactAssessment.created_at))
            )
            im_res = await db.execute(im_stmt)
            assessments = list(im_res.scalars().all())
        else:
            assessments = []

        im_active = sum(1 for a in assessments if str(a.status).lower() in ("analyzing", "pending"))
        im_completed = sum(1 for a in assessments if str(a.status).lower() == "completed")
        im_failed = sum(1 for a in assessments if str(a.status).lower() == "failed")
        im_latest_time = max((a.created_at for a in assessments), default=None)
        latest_assessment = assessments[0] if assessments else None

        im_current = None
        if im_active > 0:
            active_im = next((a for a in assessments if str(a.status).lower() in ("analyzing", "pending")), None)
            if active_im:
                im_current = f"Analyzing impact: {active_im.comparison_mode}"
        elif latest_assessment:
            im_current = f"Latest exposure: {latest_assessment.exposure_tier} ({latest_assessment.structural_exposure_score:.1f})"

        im_status = (
            AgentStatusEnum.RUNNING
            if im_active > 0
            else (
                AgentStatusEnum.ERROR
                if assessments and str(assessments[0].status).lower() == "failed"
                else (AgentStatusEnum.AVAILABLE if len(assessments) > 0 else AgentStatusEnum.IDLE)
            )
        )

        im_history = [
            AgentExecutionSummary(
                id=str(a.id),
                title=f"Impact Analysis ({a.exposure_tier})",
                status=str(a.status).upper(),
                created_at=a.created_at,
                completed_at=a.completed_at,
                details=f"Score: {a.structural_exposure_score:.1f} | Mode: {a.comparison_mode}",
            )
            for a in assessments[:5]
        ]

        agents.append(
            AgentMeshItem(
                id="impactmind",
                name="ImpactMind",
                role="Change Blast Radius Analyst",
                purpose="Computes AST blast radius, contract breaking change exposure, and regression targets.",
                icon_name="Activity",
                route="/impact",
                status=im_status,
                active_executions=im_active,
                completed_executions=im_completed,
                failed_executions=im_failed,
                total_executions=len(assessments),
                last_execution_time=im_latest_time,
                current_task=im_current,
                capabilities=[
                    "AST Blast Radius Analysis",
                    "Contract Breaking Change Detection",
                    "Downstream Dependency Mapping",
                    "Ranked Regression Selection",
                ],
                metrics={
                    "total_assessments": len(assessments),
                    "latest_exposure_score": latest_assessment.structural_exposure_score if latest_assessment else None,
                    "latest_exposure_tier": latest_assessment.exposure_tier if latest_assessment else None,
                    "latest_status": latest_assessment.status if latest_assessment else None,
                },
                recent_history=im_history,
            )
        )

        # =====================================================================
        # 3. TestPilot — Autonomous Quality Assurance
        # =====================================================================
        if repository_id:
            tp_exec_stmt = (
                select(TestPilotExecution)
                .where(
                    TestPilotExecution.workspace_id == workspace_id,
                    TestPilotExecution.repository_id == repository_id,
                )
                .order_by(desc(TestPilotExecution.created_at))
            )
            tp_exec_res = await db.execute(tp_exec_stmt)
            test_execs = list(tp_exec_res.scalars().all())

            tp_suite_stmt = select(TestPilotSuite).where(
                TestPilotSuite.workspace_id == workspace_id,
                TestPilotSuite.repository_id == repository_id,
            )
            tp_suite_res = await db.execute(tp_suite_stmt)
            test_suites = list(tp_suite_res.scalars().all())
        elif active_repo_ids:
            tp_exec_stmt = (
                select(TestPilotExecution)
                .where(
                    TestPilotExecution.workspace_id == workspace_id,
                    TestPilotExecution.repository_id.in_(active_repo_ids),
                )
                .order_by(desc(TestPilotExecution.created_at))
            )
            tp_exec_res = await db.execute(tp_exec_stmt)
            test_execs = list(tp_exec_res.scalars().all())

            tp_suite_stmt = select(TestPilotSuite).where(
                TestPilotSuite.workspace_id == workspace_id,
                TestPilotSuite.repository_id.in_(active_repo_ids),
            )
            tp_suite_res = await db.execute(tp_suite_stmt)
            test_suites = list(tp_suite_res.scalars().all())
        else:
            test_execs = []
            test_suites = []

        tp_active = sum(1 for te in test_execs if te.status == TestExecutionStatus.RUNNING)
        tp_completed = sum(1 for te in test_execs if te.status == TestExecutionStatus.PASSED)
        tp_failed = sum(1 for te in test_execs if te.status in (TestExecutionStatus.FAILED, TestExecutionStatus.ERROR, TestExecutionStatus.TIMED_OUT))
        tp_latest_time = max(
            [te.created_at for te in test_execs] + [ts.created_at for ts in test_suites],
            default=None,
        )

        tp_current = None
        if tp_active > 0:
            tp_current = "Executing test suite in isolated runner"
        elif test_execs:
            tp_current = f"Last execution: {test_execs[0].status.value if hasattr(test_execs[0].status, 'value') else test_execs[0].status} ({test_execs[0].passed_count} passed)"

        tp_status = (
            AgentStatusEnum.RUNNING
            if tp_active > 0
            else (
                AgentStatusEnum.ERROR
                if test_execs and test_execs[0].status in (TestExecutionStatus.FAILED, TestExecutionStatus.ERROR, TestExecutionStatus.TIMED_OUT)
                else (AgentStatusEnum.AVAILABLE if (len(test_execs) > 0 or len(test_suites) > 0) else AgentStatusEnum.IDLE)
            )
        )

        tp_history = [
            AgentExecutionSummary(
                id=str(te.id),
                title=f"Suite Run ({te.status.value if hasattr(te.status, 'value') else te.status})",
                status=te.status.value if hasattr(te.status, "value") else str(te.status),
                created_at=te.created_at,
                completed_at=te.executed_at or te.created_at,
                details=f"Passed: {te.passed_count} | Failed: {te.failed_count} | Skipped: {te.skipped_count}",
            )
            for te in test_execs[:5]
        ]

        total_passed = sum(te.passed_count for te in test_execs)
        total_tests = total_passed + sum(te.failed_count for te in test_execs) + sum(te.skipped_count for te in test_execs)
        pass_rate = round((total_passed / total_tests) * 100, 1) if total_tests > 0 else 0.0

        agents.append(
            AgentMeshItem(
                id="testpilot",
                name="TestPilot",
                role="Autonomous Quality Assurance",
                purpose="Generates multi-framework test suites, runs sandboxed test executions, and diagnoses regressions.",
                icon_name="CheckCircle",
                route="/testing",
                status=tp_status,
                active_executions=tp_active,
                completed_executions=tp_completed,
                failed_executions=tp_failed,
                total_executions=len(test_execs),
                last_execution_time=tp_latest_time,
                current_task=tp_current,
                capabilities=[
                    "Multi-Framework Test Generation",
                    "Automated Execution Sandbox",
                    "Failure Diagnostics",
                    "Coverage Tracking",
                ],
                metrics={
                    "total_suites": len(test_suites),
                    "total_executions": len(test_execs),
                    "pass_rate_percentage": pass_rate,
                    "passed_tests": total_passed,
                },
                recent_history=tp_history,
            )
        )

        # =====================================================================
        # 4. SecureFlow — Vulnerability & Secret Defense
        # =====================================================================
        if repository_id:
            sf_scans_stmt = (
                select(SecureFlowScan)
                .where(
                    SecureFlowScan.workspace_id == workspace_id,
                    SecureFlowScan.repository_id == repository_id,
                )
                .order_by(desc(SecureFlowScan.created_at))
            )
            sf_scans_res = await db.execute(sf_scans_stmt)
            sf_scans = list(sf_scans_res.scalars().all())

            sf_findings_stmt = select(SecureFlowFinding).where(
                SecureFlowFinding.workspace_id == workspace_id,
                SecureFlowFinding.repository_id == repository_id,
            )
            sf_findings_res = await db.execute(sf_findings_stmt)
            findings = list(sf_findings_res.scalars().all())
        elif active_repo_ids:
            sf_scans_stmt = (
                select(SecureFlowScan)
                .where(
                    SecureFlowScan.workspace_id == workspace_id,
                    SecureFlowScan.repository_id.in_(active_repo_ids),
                )
                .order_by(desc(SecureFlowScan.created_at))
            )
            sf_scans_res = await db.execute(sf_scans_stmt)
            sf_scans = list(sf_scans_res.scalars().all())

            sf_findings_stmt = select(SecureFlowFinding).where(
                SecureFlowFinding.workspace_id == workspace_id,
                SecureFlowFinding.repository_id.in_(active_repo_ids),
            )
            sf_findings_res = await db.execute(sf_findings_stmt)
            findings = list(sf_findings_res.scalars().all())
        else:
            sf_scans = []
            findings = []

        sf_active = sum(1 for s in sf_scans if s.status == SecureFlowScanStatus.RUNNING)
        sf_completed = sum(
            1
            for s in sf_scans
            if s.status in (SecureFlowScanStatus.COMPLETED, SecureFlowScanStatus.PARTIALLY_COMPLETED)
        )
        sf_failed = sum(1 for s in sf_scans if s.status == SecureFlowScanStatus.FAILED)
        sf_latest_time = max((s.created_at for s in sf_scans), default=None)

        sf_current = None
        if sf_active > 0:
            sf_current = "Running security analysis engines"
        elif sf_scans:
            sf_current = f"Last scan: {sf_scans[0].status.value if hasattr(sf_scans[0].status, 'value') else sf_scans[0].status} ({sf_scans[0].total_findings} findings)"

        sf_status = (
            AgentStatusEnum.RUNNING
            if sf_active > 0
            else (
                AgentStatusEnum.ERROR
                if sf_scans and sf_scans[0].status == SecureFlowScanStatus.FAILED
                else (AgentStatusEnum.AVAILABLE if len(sf_scans) > 0 else AgentStatusEnum.IDLE)
            )
        )

        sf_history = [
            AgentExecutionSummary(
                id=str(s.id),
                title=f"Security Scan ({s.scan_type})",
                status=s.status.value if hasattr(s.status, "value") else str(s.status),
                created_at=s.started_at or s.created_at,
                completed_at=s.completed_at,
                details=f"Findings: {s.total_findings} (Critical: {s.critical_count}, High: {s.high_count})",
            )
            for s in sf_scans[:5]
        ]

        open_findings_count = sum(
            1 for f in findings if f.status in (FindingStatus.OPEN, FindingStatus.CONFIRMED)
        )
        critical_count = sum(
            1
            for f in findings
            if f.severity == FindingSeverity.CRITICAL
            and f.status in (FindingStatus.OPEN, FindingStatus.CONFIRMED)
        )
        high_count = sum(
            1
            for f in findings
            if f.severity == FindingSeverity.HIGH
            and f.status in (FindingStatus.OPEN, FindingStatus.CONFIRMED)
        )

        agents.append(
            AgentMeshItem(
                id="secureflow",
                name="SecureFlow",
                role="Vulnerability & Secret Defense",
                purpose="Deterministic vulnerability detection, secret hunting, and automated remediation workflows.",
                icon_name="Shield",
                route="/security",
                status=sf_status,
                active_executions=sf_active,
                completed_executions=sf_completed,
                failed_executions=sf_failed,
                total_executions=len(sf_scans),
                last_execution_time=sf_latest_time,
                current_task=sf_current,
                capabilities=[
                    "Multi-Engine Security Scanning",
                    "Deterministic Secret Detection",
                    "SAST & Dependency Auditing",
                    "One-Click Remediation",
                ],
                metrics={
                    "total_scans": len(sf_scans),
                    "open_findings": open_findings_count,
                    "critical_findings": critical_count,
                    "high_findings": high_count,
                },
                recent_history=sf_history,
            )
        )

        # =====================================================================
        # 5. FlowForge — Workflow Orchestrator
        # =====================================================================
        wf_stmt = select(WorkflowDefinition).where(WorkflowDefinition.workspace_id == workspace_id)
        wf_res = await db.execute(wf_stmt)
        workflows = list(wf_res.scalars().all())

        exec_stmt = select(WorkflowExecution).where(WorkflowExecution.workspace_id == workspace_id).order_by(desc(WorkflowExecution.created_at))
        exec_res = await db.execute(exec_stmt)
        executions = list(exec_res.scalars().all())

        ff_active = sum(1 for e in executions if e.status == WorkflowExecutionStatus.RUNNING)
        ff_completed = sum(1 for e in executions if e.status == WorkflowExecutionStatus.COMPLETED)
        ff_failed = sum(1 for e in executions if e.status in (WorkflowExecutionStatus.FAILED, WorkflowExecutionStatus.TIMED_OUT))
        ff_latest_time = max(
            [e.created_at for e in executions] + [w.created_at for w in workflows],
            default=None,
        )

        ff_current = None
        if ff_active > 0:
            ff_current = f"{ff_active} active workflow execution(s)"
        elif executions:
            ff_current = f"Last run: {executions[0].status.value if hasattr(executions[0].status, 'value') else executions[0].status}"

        ff_status = (
            AgentStatusEnum.RUNNING
            if ff_active > 0
            else (
                AgentStatusEnum.ERROR
                if executions and executions[0].status in (WorkflowExecutionStatus.FAILED, WorkflowExecutionStatus.TIMED_OUT)
                else (AgentStatusEnum.AVAILABLE if (len(executions) > 0 or len(workflows) > 0) else AgentStatusEnum.IDLE)
            )
        )

        ff_history = [
            AgentExecutionSummary(
                id=str(e.id),
                title=f"Workflow Run ({e.status.value if hasattr(e.status, 'value') else e.status})",
                status=e.status.value if hasattr(e.status, "value") else str(e.status),
                created_at=e.started_at or e.created_at,
                completed_at=e.completed_at,
                details=f"Workflow ID: {str(e.workflow_id)[:8]} | Status: {e.status}",
            )
            for e in executions[:5]
        ]

        active_workflows_count = sum(1 for w in workflows if w.status == WorkflowStatus.ACTIVE)

        agents.append(
            AgentMeshItem(
                id="flowforge",
                name="FlowForge",
                role="Workflow Orchestrator",
                purpose="DAG-based autonomous workflow execution, approval gates, and multi-agent coordination.",
                icon_name="GitFork",
                route="/workflows",
                status=ff_status,
                active_executions=ff_active,
                completed_executions=ff_completed,
                failed_executions=ff_failed,
                total_executions=len(executions),
                last_execution_time=ff_latest_time,
                current_task=ff_current,
                capabilities=[
                    "DAG-Based Workflow Orchestration",
                    "Event-Driven Automation",
                    "Approval Gates",
                    "Cross-Agent Pipelines",
                ],
                metrics={
                    "total_workflows": len(workflows),
                    "active_workflows": active_workflows_count,
                    "total_executions": len(executions),
                    "running_executions": ff_active,
                },
                recent_history=ff_history,
            )
        )

        # =====================================================================
        # 6. DevMemory — Persistent Engineering Knowledge
        # =====================================================================
        mem_stmt = select(EngineeringMemory).where(EngineeringMemory.workspace_id == workspace_id)
        if repository_id:
            mem_stmt = mem_stmt.where(EngineeringMemory.repository_id == repository_id)
        mem_stmt = mem_stmt.order_by(desc(EngineeringMemory.updated_at))
        mem_res = await db.execute(mem_stmt)
        memories = list(mem_res.scalars().all())

        dm_verified = sum(1 for m in memories if m.verification_status == MemoryVerificationStatus.VERIFIED)
        dm_unverified = sum(1 for m in memories if m.verification_status == MemoryVerificationStatus.UNVERIFIED)
        dm_outdated = sum(1 for m in memories if m.verification_status == MemoryVerificationStatus.OUTDATED)
        dm_latest_time = max((m.updated_at for m in memories), default=None)

        dm_current = None
        if memories:
            dm_current = f"{dm_verified} verified / {len(memories)} memories indexed"

        dm_status = (
            AgentStatusEnum.AVAILABLE if len(memories) > 0 else AgentStatusEnum.IDLE
        )

        dm_history = [
            AgentExecutionSummary(
                id=str(m.id),
                title=m.title or (m.summary[:60] if m.summary else "Engineering Memory"),
                status=m.verification_status.value if hasattr(m.verification_status, "value") else str(m.verification_status),
                created_at=m.created_at,
                completed_at=m.updated_at,
                details=f"Type: {m.memory_type} | Conf: {m.confidence_score:.2f}",
            )
            for m in memories[:5]
        ]

        agents.append(
            AgentMeshItem(
                id="devmemory",
                name="DevMemory",
                role="Engineering Knowledge Graph",
                purpose="Persistent semantic memory, architectural decisions, and convention retrieval across sessions.",
                icon_name="Brain",
                route="/memory",
                status=dm_status,
                active_executions=0,
                completed_executions=dm_verified,
                failed_executions=dm_outdated,
                total_executions=len(memories),
                last_execution_time=dm_latest_time,
                current_task=dm_current,
                capabilities=[
                    "Long-Term Semantic Memory",
                    "Architectural Decision Tracking",
                    "Pattern Recognition",
                    "Dual-Layer Verification",
                ],
                metrics={
                    "total_memories": len(memories),
                    "verified_memories": dm_verified,
                    "unverified_memories": dm_unverified,
                    "outdated_memories": dm_outdated,
                },
                recent_history=dm_history,
            )
        )

        # =====================================================================
        # Mesh Aggregates
        # =====================================================================
        # An agent is considered online if engaged (RUNNING, AVAILABLE, or ERROR) rather than IDLE
        online_count = sum(1 for a in agents if a.status != AgentStatusEnum.IDLE)
        running_count = sum(1 for a in agents if a.status == AgentStatusEnum.RUNNING)
        idle_count = sum(1 for a in agents if a.status == AgentStatusEnum.IDLE)
        # Autonomous tasks executed are the sum of executions performed by the active specialist agents
        # (DevMemory entries are knowledge items, not task executions)
        total_tasks = sum(a.total_executions for a in agents if a.id != "devmemory")

        return AgentMeshResponse(
            workspace_id=workspace_id,
            repository_id=repository_id,
            total_agents=len(agents),
            online_agents=online_count,
            running_agents=running_count,
            idle_agents=idle_count,
            total_tasks_executed=total_tasks,
            agents=agents,
        )
