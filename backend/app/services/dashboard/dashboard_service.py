from __future__ import annotations

import logging
import uuid
from datetime import UTC, datetime

from sqlalchemy import desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.base import IndexingJobStatus
from app.db.models.devmemory import EngineeringMemory, MemoryVerificationStatus
from app.db.models.devpilot import DevPilotTask
from app.db.models.engineering_task import EngineeringTask
from app.db.models.flowforge import (
    WorkflowApproval,
    WorkflowApprovalStatus,
    WorkflowDefinition,
    WorkflowExecution,
    WorkflowExecutionStatus,
    WorkflowStatus,
)
from app.db.models.impactmind import ImpactAssessment
from app.db.models.repository import Repository
from app.db.models.repository_intelligence import IndexingJob
from app.db.models.secureflow import (
    FindingSeverity,
    FindingStatus,
    SecureFlowFinding,
    SecureFlowScan,
)
from app.db.models.testpilot import TestPilotExecution
from app.services.dashboard.schemas import (
    ActivityEventItem,
    AgentStatusSummary,
    DashboardMetrics,
    DashboardOverviewResponse,
    ImpactSummary,
    MemorySummary,
    RepositorySummary,
    SecuritySummary,
    TaskSummaryItem,
    WorkflowSummary,
)

logger = logging.getLogger("orchestrix.services.dashboard")


def _normalize_dt(dt: datetime | None) -> datetime:
    """Normalize datetime to timezone-aware UTC for robust sorting across drivers."""
    if dt is None:
        return datetime.min.replace(tzinfo=UTC)
    if dt.tzinfo is None:
        return dt.replace(tzinfo=UTC)
    return dt


class DashboardService:
    """Aggregates authentic workspace and repository metrics for dashboard consumption."""

    def __init__(self, db: AsyncSession | None = None) -> None:
        self.db = db

    async def get_overview(
        self,
        workspace_id: uuid.UUID,
        repository_id: uuid.UUID | None = None,
        db: AsyncSession | None = None,
        activity_limit: int = 15,
    ) -> DashboardOverviewResponse:
        session = db or self.db
        if session is None:
            raise ValueError("AsyncSession must be provided to DashboardService or get_overview")
        now = datetime.now(UTC)

        # ---------------------------------------------------------------------
        # 1. Repositories (Only active repositories)
        # ---------------------------------------------------------------------
        repo_stmt = select(Repository).where(
            Repository.workspace_id == workspace_id,
            Repository.is_active.is_(True),
        )
        if repository_id:
            repo_stmt = repo_stmt.where(Repository.id == repository_id)
        repo_result = await session.execute(repo_stmt)
        repos = list(repo_result.scalars().all())

        repo_summaries: list[RepositorySummary] = []
        indexed_repo_count = 0

        # Map all workspace repos (including historical) to name, tagging disconnected repositories
        all_repo_stmt = select(Repository.id, Repository.name, Repository.is_active).where(
            Repository.workspace_id == workspace_id
        )
        all_repo_res = await session.execute(all_repo_stmt)
        repo_name_map: dict[uuid.UUID, str] = {
            row[0]: (row[1] if row[2] else f"{row[1]} (Disconnected)")
            for row in all_repo_res.all()
        }
        active_repo_ids = [r.id for r in repos]

        for r in repos:
            # Latest indexing job for this repository
            idx_stmt = (
                select(IndexingJob)
                .where(
                    IndexingJob.repository_id == r.id,
                    IndexingJob.workspace_id == workspace_id,
                )
                .order_by(desc(IndexingJob.created_at))
                .limit(1)
            )
            idx_res = await session.execute(idx_stmt)
            latest_idx = idx_res.scalar_one_or_none()

            idx_status = "NOT_STARTED"
            last_indexed = None
            if latest_idx:
                idx_status = latest_idx.status.value if hasattr(latest_idx.status, "value") else str(latest_idx.status)
                last_indexed = latest_idx.completed_at or latest_idx.created_at
                if idx_status == IndexingJobStatus.COMPLETED:
                    indexed_repo_count += 1

            repo_summaries.append(
                RepositorySummary(
                    id=r.id,
                    name=r.name,
                    owner=r.owner_login,
                    default_branch=r.default_branch,
                    primary_language=r.language,
                    indexing_status=idx_status,
                    last_indexed_at=last_indexed,
                    is_private=(r.visibility == "private"),
                )
            )

        # ---------------------------------------------------------------------
        # 2. FlowForge Workflows & Executions
        # ---------------------------------------------------------------------
        wf_stmt = select(WorkflowDefinition).where(WorkflowDefinition.workspace_id == workspace_id)
        wf_res = await session.execute(wf_stmt)
        workflows = list(wf_res.scalars().all())

        total_wf = len(workflows)
        active_wf = sum(1 for w in workflows if w.status == WorkflowStatus.ACTIVE)
        paused_wf = sum(1 for w in workflows if w.status == WorkflowStatus.PAUSED)
        draft_wf = sum(1 for w in workflows if w.status == WorkflowStatus.DRAFT)

        # Executions
        exec_stmt = (
            select(WorkflowExecution)
            .where(WorkflowExecution.workspace_id == workspace_id)
            .order_by(desc(WorkflowExecution.created_at))
        )
        exec_res = await session.execute(exec_stmt)
        executions = list(exec_res.scalars().all())

        running_execs = sum(1 for e in executions if e.status == WorkflowExecutionStatus.RUNNING)
        failed_execs = sum(1 for e in executions if e.status in (WorkflowExecutionStatus.FAILED, WorkflowExecutionStatus.TIMED_OUT))

        # Workflow Approvals
        wf_appr_stmt = select(func.count(WorkflowApproval.id)).where(
            WorkflowApproval.workspace_id == workspace_id,
            WorkflowApproval.status == WorkflowApprovalStatus.PENDING,
        )
        wf_appr_res = await session.execute(wf_appr_stmt)
        wf_pending_approvals = wf_appr_res.scalar() or 0

        workflow_summary = WorkflowSummary(
            total_workflows=total_wf,
            active_workflows=active_wf,
            paused_workflows=paused_wf,
            draft_workflows=draft_wf,
            recent_executions=len(executions),
            running_executions=running_execs,
            failed_executions=failed_execs,
            pending_approvals=wf_pending_approvals,
        )

        # ---------------------------------------------------------------------
        # 3. DevMemory Statistics
        # ---------------------------------------------------------------------
        mem_stmt = select(EngineeringMemory).where(EngineeringMemory.workspace_id == workspace_id)
        if repository_id:
            mem_stmt = mem_stmt.where(EngineeringMemory.repository_id == repository_id)
        mem_res = await session.execute(mem_stmt)
        memories = list(mem_res.scalars().all())

        total_mems = len(memories)
        verified_mems = sum(1 for m in memories if m.verification_status == MemoryVerificationStatus.VERIFIED)
        unverified_mems = sum(1 for m in memories if m.verification_status == MemoryVerificationStatus.UNVERIFIED)
        outdated_mems = sum(1 for m in memories if m.verification_status == MemoryVerificationStatus.OUTDATED)
        archived_mems = sum(1 for m in memories if m.verification_status == MemoryVerificationStatus.ARCHIVED)

        memory_summary = MemorySummary(
            total_count=total_mems,
            verified_count=verified_mems,
            unverified_count=unverified_mems,
            outdated_count=outdated_mems,
            archived_count=archived_mems,
        )

        # ---------------------------------------------------------------------
        # 4. SecureFlow Security Statistics
        # ---------------------------------------------------------------------
        # Operational security findings are scoped to active connected repositories
        if active_repo_ids:
            sec_find_stmt = select(SecureFlowFinding).where(
                SecureFlowFinding.workspace_id == workspace_id,
                SecureFlowFinding.repository_id.in_(active_repo_ids),
            )
            sec_find_res = await session.execute(sec_find_stmt)
            findings = list(sec_find_res.scalars().all())
        else:
            findings = []

        open_findings = sum(1 for f in findings if f.status == FindingStatus.OPEN)
        confirmed_findings = sum(1 for f in findings if f.status == FindingStatus.CONFIRMED)
        accepted_risks = sum(1 for f in findings if f.status == FindingStatus.ACCEPTED_RISK)
        resolved_findings = sum(1 for f in findings if f.status == FindingStatus.RESOLVED)

        severity_counts = {
            FindingSeverity.CRITICAL.value: 0,
            FindingSeverity.HIGH.value: 0,
            FindingSeverity.MEDIUM.value: 0,
            FindingSeverity.LOW.value: 0,
            FindingSeverity.UNKNOWN.value: 0,
        }
        for f in findings:
            if f.status in (FindingStatus.OPEN, FindingStatus.CONFIRMED):
                sev_key = f.severity.value if hasattr(f.severity, "value") else str(f.severity)
                severity_counts[sev_key] = severity_counts.get(sev_key, 0) + 1

        # Latest scan info (strictly scoped to active connected repos)
        sf_scans: list[SecureFlowScan] = []
        total_scans = 0
        scoped_repo_ids = (
            [repository_id] if (repository_id and repository_id in active_repo_ids)
            else ([] if repository_id else active_repo_ids)
        )
        if scoped_repo_ids:
            scan_stmt = (
                select(SecureFlowScan)
                .where(
                    SecureFlowScan.workspace_id == workspace_id,
                    SecureFlowScan.repository_id.in_(scoped_repo_ids),
                )
                .order_by(desc(SecureFlowScan.created_at))
            )
            scan_res = await session.execute(scan_stmt.limit(5))
            sf_scans = list(scan_res.scalars().all())

            total_scans_stmt = select(func.count(SecureFlowScan.id)).where(
                SecureFlowScan.workspace_id == workspace_id,
                SecureFlowScan.repository_id.in_(scoped_repo_ids),
            )
            total_scans_res = await session.execute(total_scans_stmt)
            total_scans = total_scans_res.scalar() or 0
        latest_scan = sf_scans[0] if sf_scans else None

        security_summary = SecuritySummary(
            open_findings=open_findings + confirmed_findings,
            confirmed_findings=confirmed_findings,
            accepted_risks=accepted_risks,
            resolved_findings=resolved_findings,
            severity_distribution=severity_counts,
            scans_count=total_scans,
            last_scan_at=latest_scan.completed_at if latest_scan else None,
            last_scan_status=latest_scan.status.value if (latest_scan and hasattr(latest_scan.status, "value")) else None,
        )

        # ---------------------------------------------------------------------
        # 5. ImpactMind Change Intelligence
        # ---------------------------------------------------------------------
        # Operational impact assessments are scoped to active connected repositories
        if active_repo_ids:
            impact_stmt = (
                select(ImpactAssessment)
                .where(
                    ImpactAssessment.workspace_id == workspace_id,
                    ImpactAssessment.repository_id.in_(active_repo_ids),
                )
                .order_by(desc(ImpactAssessment.created_at))
            )
            impact_res = await session.execute(impact_stmt)
            assessments = list(impact_res.scalars().all())
        else:
            assessments = []

        latest_assessment = assessments[0] if assessments else None
        impact_summary = ImpactSummary(
            total_assessments=len(assessments),
            latest_risk_score=latest_assessment.structural_exposure_score if latest_assessment else None,
            latest_risk_tier=latest_assessment.exposure_tier if latest_assessment else None,
            latest_assessment_at=latest_assessment.completed_at or latest_assessment.created_at if latest_assessment else None,
            latest_changed_files_count=len(latest_assessment.change_summary.get("files", [])) if (latest_assessment and isinstance(latest_assessment.change_summary, dict)) else 0,
            latest_status=latest_assessment.status if latest_assessment else ("no_connected_repositories" if not active_repo_ids else None),
        )

        # ---------------------------------------------------------------------
        # 6. Tasks (DevPilot + EngineeringTask)
        # ---------------------------------------------------------------------
        devpilot_task_stmt = (
            select(DevPilotTask)
            .where(DevPilotTask.workspace_id == workspace_id)
            .order_by(desc(DevPilotTask.updated_at))
        )
        if repository_id:
            devpilot_task_stmt = devpilot_task_stmt.where(DevPilotTask.repository_id == repository_id)
        devpilot_task_res = await session.execute(devpilot_task_stmt)
        dp_tasks = list(devpilot_task_res.scalars().all())

        eng_task_stmt = (
            select(EngineeringTask)
            .where(EngineeringTask.workspace_id == workspace_id)
            .order_by(desc(EngineeringTask.updated_at), desc(EngineeringTask.created_at))
        )
        if repository_id:
            eng_task_stmt = eng_task_stmt.where(EngineeringTask.repository_id == repository_id)
        eng_task_res = await session.execute(eng_task_stmt)
        eng_tasks = list(eng_task_res.scalars().all())

        task_items: list[TaskSummaryItem] = []
        running_tasks_count = 0

        for t in dp_tasks:
            t_status = t.status.value if hasattr(t.status, "value") else str(t.status)
            if t_status in ("PLANNING", "GENERATING", "VALIDATING", "IN_PROGRESS", "ANALYZING", "REVIEWING", "APPLYING"):
                if t.repository_id in active_repo_ids:
                    running_tasks_count += 1
            task_items.append(
                TaskSummaryItem(
                    id=t.id,
                    task_type="devpilot",
                    title=t.title,
                    status=t_status,
                    repository_id=t.repository_id,
                    repository_name=repo_name_map.get(t.repository_id),
                    assigned_agent="DevPilot",
                    updated_at=t.updated_at,
                )
            )

        for et in eng_tasks:
            et_status = et.status.value if hasattr(et.status, "value") else str(et.status)
            if et_status == "IN_PROGRESS":
                if not et.repository_id or et.repository_id in active_repo_ids:
                    running_tasks_count += 1
            task_items.append(
                TaskSummaryItem(
                    id=et.id,
                    task_type="engineering_task",
                    title=et.title,
                    status=et_status,
                    repository_id=et.repository_id,
                    repository_name=repo_name_map.get(et.repository_id) if et.repository_id else None,
                    assigned_agent=et.assigned_agent or "Coordinator",
                    updated_at=et.updated_at or et.created_at,
                )
            )

        # Sort combined tasks by updated_at descending and keep top 8
        task_items.sort(key=lambda item: _normalize_dt(item.updated_at), reverse=True)
        recent_task_slice = task_items[:8]

        # ---------------------------------------------------------------------
        # 7. AI Agent Execution Status (Reconciled with AgentMeshService)
        # ---------------------------------------------------------------------
        from app.services.agent_service import AgentMeshService

        mesh_service = AgentMeshService()
        mesh_overview = await mesh_service.get_mesh_overview(
            db=session,
            workspace_id=workspace_id,
            repository_id=repository_id,
        )

        agent_summaries = [
            AgentStatusSummary(
                agent_id=a.id,
                name=a.name,
                role=a.role,
                status=a.status.value if hasattr(a.status, "value") else str(a.status),
                active_executions=a.active_executions,
                completed_executions=a.completed_executions,
                failed_executions=a.failed_executions,
                last_execution_time=a.last_execution_time,
                current_task=a.current_task,
            )
            for a in mesh_overview.agents
        ]

        # ---------------------------------------------------------------------
        # 8. Activity Stream (aggregated from real events)
        # ---------------------------------------------------------------------
        activities: list[ActivityEventItem] = []

        # From DevPilot tasks
        for t in dp_tasks[:10]:
            t_status = t.status.value if hasattr(t.status, "value") else str(t.status)
            activities.append(
                ActivityEventItem(
                    id=f"dp-{t.id}",
                    event_type="devpilot_task",
                    title=f"DevPilot: {t.title}",
                    description=f"Status: {t_status}",
                    status=t_status.lower(),
                    agent="DevPilot",
                    repository_id=t.repository_id,
                    repository_name=repo_name_map.get(t.repository_id),
                    created_at=t.updated_at,
                )
            )

        # From Workflow executions
        for e in executions[:10]:
            e_status = e.status.value if hasattr(e.status, "value") else str(e.status)
            activities.append(
                ActivityEventItem(
                    id=f"wf-{e.id}",
                    event_type="workflow_execution",
                    title=f"Workflow Run #{str(e.id)[:8]}",
                    description=f"Execution status: {e_status}",
                    status=e_status.lower(),
                    agent="FlowForge",
                    repository_id=None,
                    repository_name=None,
                    created_at=e.completed_at or e.started_at or e.created_at,
                )
            )

        # From Security scans
        for s in sf_scans[:5]:
            s_status = s.status.value if hasattr(s.status, "value") else str(s.status)
            activities.append(
                ActivityEventItem(
                    id=f"sf-{s.id}",
                    event_type="security_scan",
                    title=f"Security Scan ({s.scan_type})",
                    description=f"Status: {s_status}",
                    status=s_status.lower(),
                    agent="SecureFlow",
                    repository_id=s.repository_id,
                    repository_name=repo_name_map.get(s.repository_id),
                    created_at=s.completed_at or s.created_at,
                )
            )

        # From ImpactMind assessments (scoped to active repos)
        for a in assessments[:5]:
            a_status = str(a.status)
            activities.append(
                ActivityEventItem(
                    id=f"im-{a.id}",
                    event_type="impact_assessment",
                    title=f"Impact Assessment ({a.exposure_tier})",
                    description=f"Score: {a.structural_exposure_score:.1f} • Mode: {a.comparison_mode}",
                    status=a_status.lower(),
                    agent="ImpactMind",
                    repository_id=a.repository_id,
                    repository_name=repo_name_map.get(a.repository_id),
                    created_at=a.completed_at or a.created_at,
                )
            )

        # From TestPilot executions (scoped to active repos)
        if scoped_repo_ids:
            tp_stmt = (
                select(TestPilotExecution)
                .where(
                    TestPilotExecution.workspace_id == workspace_id,
                    TestPilotExecution.repository_id.in_(scoped_repo_ids),
                )
                .order_by(desc(TestPilotExecution.created_at))
                .limit(5)
            )
            tp_res = await session.execute(tp_stmt)
            for te in tp_res.scalars().all():
                te_status = te.status.value if hasattr(te.status, "value") else str(te.status)
                activities.append(
                    ActivityEventItem(
                        id=f"tp-{te.id}",
                        event_type="test_execution",
                        title=f"TestPilot Run ({te_status})",
                        description=f"Passed: {te.passed_count} • Failed: {te.failed_count} • Skipped: {te.skipped_count}",
                        status=te_status.lower(),
                        agent="TestPilot",
                        repository_id=te.repository_id,
                        repository_name=repo_name_map.get(te.repository_id),
                        created_at=te.executed_at or te.created_at,
                    )
                )

        # From Indexing jobs
        for r in repos:
            idx_stmt = (
                select(IndexingJob)
                .where(
                    IndexingJob.repository_id == r.id,
                    IndexingJob.workspace_id == workspace_id,
                )
                .order_by(desc(IndexingJob.created_at))
                .limit(2)
            )
            idx_res = await session.execute(idx_stmt)
            for ij in idx_res.scalars().all():
                ij_status = ij.status.value if hasattr(ij.status, "value") else str(ij.status)
                activities.append(
                    ActivityEventItem(
                        id=f"idx-{ij.id}",
                        event_type="repo_index",
                        title=f"Repository Indexing: {r.name}",
                        description=f"Indexed branch: {ij.commit_sha[:8] if ij.commit_sha else 'HEAD'}",
                        status=ij_status.lower(),
                        agent="Repository Intelligence",
                        repository_id=r.id,
                        repository_name=r.name,
                        created_at=ij.completed_at or ij.created_at,
                    )
                )

        # Sort activities descending by created_at and paginate to activity_limit
        activities.sort(key=lambda a: _normalize_dt(a.created_at), reverse=True)
        paginated_activities = activities[:activity_limit]

        # ---------------------------------------------------------------------
        # 9. Top-Level Metrics
        # ---------------------------------------------------------------------
        metrics = DashboardMetrics(
            connected_repositories=len(repos),
            indexed_repositories=indexed_repo_count,
            active_workflows=active_wf,
            workflow_executions=len(executions),
            pending_approvals=wf_pending_approvals,
            total_memories=total_mems,
            verified_memories=verified_mems,
            open_security_findings=open_findings + confirmed_findings,
            running_tasks=running_tasks_count,
            total_tasks=len(task_items),
            impact_assessments=len(assessments),
        )

        return DashboardOverviewResponse(
            workspace_id=workspace_id,
            repository_filter_id=repository_id,
            generated_at=now,
            metrics=metrics,
            repositories=repo_summaries,
            agents=agent_summaries,
            tasks=recent_task_slice,
            security=security_summary,
            impact=impact_summary,
            memory=memory_summary,
            workflows=workflow_summary,
            activities=paginated_activities,
        )
