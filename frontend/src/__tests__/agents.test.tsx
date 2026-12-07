import { render, screen, waitFor, fireEvent } from "@testing-library/react";
import { describe, it, expect, vi, beforeEach } from "vitest";
import AgentsPage from "../app/agents/page";
import * as authApi from "@/lib/auth";
import * as githubApi from "@/lib/github";
import * as agentsApi from "@/lib/agents";

const MOCK_USER: authApi.CurrentUser = {
  id: "user-123",
  email: "developer@orchestrix.ai",
  full_name: "Lead Developer",
  avatar_url: null,
  email_verified: true,
  workspaces: [
    {
      workspace_id: "ws-alpha-123",
      name: "Engineering Alpha",
      slug: "eng-alpha",
      role: "MEMBER",
    },
  ],
};

const MOCK_REPOS: githubApi.WorkspaceRepository[] = [
  {
    id: "repo-1",
    workspace_id: "ws-alpha-123",
    installation_id: "inst-1",
    github_repository_id: 10101,
    name: "alpha-core",
    full_name: "org/alpha-core",
    owner_login: "org",
    default_branch: "main",
    html_url: "https://github.com/org/alpha-core",
    visibility: "private",
    is_active: true,
    created_at: new Date().toISOString(),
  },
];

const MOCK_MESH_DATA: agentsApi.AgentMeshResponse = {
  workspace_id: "ws-alpha-123",
  repository_id: null,
  total_agents: 6,
  online_agents: 5,
  running_agents: 2,
  idle_agents: 1,
  total_tasks_executed: 42,
  agents: [
    {
      id: "devpilot",
      name: "DevPilot",
      role: "Autonomous Software Engineer",
      purpose: "Plans, writes, and implements code changes autonomously with human approval gates.",
      icon_name: "Code2",
      route: "/devpilot",
      status: "RUNNING",
      active_executions: 1,
      completed_executions: 10,
      failed_executions: 0,
      total_executions: 11,
      last_execution_time: new Date().toISOString(),
      current_task: "Refactor database pooling",
      capabilities: ["Autonomous Code Generation", "Deterministic Plan Verification"],
      metrics: { total_tasks: 11, active_tasks: 1, completed_tasks: 10 },
      recent_history: [
        {
          id: "exec-dp-1",
          title: "Refactor database pooling",
          status: "IN_PROGRESS",
          created_at: new Date().toISOString(),
          details: "Branch: feature/pooling",
        },
      ],
    },
    {
      id: "impactmind",
      name: "ImpactMind",
      role: "Change Blast Radius Analyst",
      purpose: "Computes AST blast radius, contract breaking change exposure, and regression targets.",
      icon_name: "Activity",
      route: "/impact",
      status: "AVAILABLE",
      active_executions: 0,
      completed_executions: 8,
      failed_executions: 0,
      total_executions: 8,
      last_execution_time: new Date().toISOString(),
      current_task: "Latest exposure: LOW",
      capabilities: ["AST Blast Radius Analysis", "Regression Selection"],
      metrics: { total_assessments: 8, latest_exposure_score: 12.0 },
      recent_history: [
        {
          id: "exec-im-1",
          title: "Impact Analysis (LOW)",
          status: "COMPLETED",
          created_at: new Date().toISOString(),
          details: "Score: 12.0 | Mode: diff_input",
        },
      ],
    },
    {
      id: "testpilot",
      name: "TestPilot",
      role: "Autonomous Quality Assurance",
      purpose: "Generates multi-framework test suites, runs sandboxed test executions, and diagnoses regressions.",
      icon_name: "CheckCircle",
      route: "/testing",
      status: "RUNNING",
      active_executions: 1,
      completed_executions: 15,
      failed_executions: 1,
      total_executions: 16,
      last_execution_time: new Date().toISOString(),
      current_task: "Executing test suite in isolated runner",
      capabilities: ["Multi-Framework Test Generation", "Automated Execution Sandbox"],
      metrics: { total_executions: 16, pass_rate_percentage: 93.8 },
      recent_history: [
        {
          id: "exec-tp-1",
          title: "Suite Run (RUNNING)",
          status: "RUNNING",
          created_at: new Date().toISOString(),
          details: "Passed: 10 | Failed: 0",
        },
      ],
    },
    {
      id: "secureflow",
      name: "SecureFlow",
      role: "Vulnerability & Secret Defense",
      purpose: "Deterministic vulnerability detection, secret hunting, and automated remediation workflows.",
      icon_name: "Shield",
      route: "/security",
      status: "AVAILABLE",
      active_executions: 0,
      completed_executions: 4,
      failed_executions: 0,
      total_executions: 4,
      last_execution_time: new Date().toISOString(),
      current_task: "Last scan: COMPLETED (0 findings)",
      capabilities: ["Multi-Engine Security Scanning", "Secret Detection"],
      metrics: { total_scans: 4, open_findings: 0 },
      recent_history: [],
    },
    {
      id: "flowforge",
      name: "FlowForge",
      role: "Workflow Orchestrator",
      purpose: "DAG-based autonomous workflow execution, approval gates, and multi-agent coordination.",
      icon_name: "GitFork",
      route: "/workflows",
      status: "AVAILABLE",
      active_executions: 0,
      completed_executions: 3,
      failed_executions: 0,
      total_executions: 3,
      last_execution_time: new Date().toISOString(),
      current_task: "Last run: COMPLETED",
      capabilities: ["DAG-Based Workflow Orchestration", "Approval Gates"],
      metrics: { total_workflows: 1, active_workflows: 1 },
      recent_history: [],
    },
    {
      id: "devmemory",
      name: "DevMemory",
      role: "Engineering Knowledge Graph",
      purpose: "Persistent semantic memory, architectural decisions, and convention retrieval across sessions.",
      icon_name: "Brain",
      route: "/memory",
      status: "IDLE",
      active_executions: 0,
      completed_executions: 0,
      failed_executions: 0,
      total_executions: 0,
      last_execution_time: null,
      current_task: null,
      capabilities: ["Long-Term Semantic Memory", "Architectural Decision Tracking"],
      metrics: { total_memories: 0 },
      recent_history: [],
    },
  ],
};

describe("AgentsPage (AI Agent Mesh)", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    vi.spyOn(authApi, "fetchCurrentUser").mockResolvedValue(MOCK_USER);
    vi.spyOn(githubApi, "fetchWorkspaceRepositories").mockResolvedValue(MOCK_REPOS);
    vi.spyOn(agentsApi, "fetchAgentMeshOverview").mockResolvedValue(MOCK_MESH_DATA);
  });

  it("renders live Agent Mesh metrics and authentic specialist agents", async () => {
    render(<AgentsPage />);

    // Wait for data to load
    await waitFor(() => {
      expect(screen.getByTestId("mesh-online-badge")).toBeInTheDocument();
    });

    // Check header online badge
    expect(screen.getByTestId("mesh-online-badge")).toHaveTextContent("5 Online");

    // Check overview cards
    expect(screen.getByTestId("mesh-running-count")).toHaveTextContent("2 currently active");
    expect(screen.getByTestId("mesh-total-tasks")).toHaveTextContent("42 autonomous tasks");

    // Check specialist agents are rendered
    expect(screen.getByTestId("agent-card-devpilot")).toBeInTheDocument();
    expect(screen.getByTestId("agent-card-impactmind")).toBeInTheDocument();
    expect(screen.getByTestId("agent-card-testpilot")).toBeInTheDocument();
    expect(screen.getByTestId("agent-card-secureflow")).toBeInTheDocument();
    expect(screen.getByTestId("agent-card-flowforge")).toBeInTheDocument();
    expect(screen.getByTestId("agent-card-devmemory")).toBeInTheDocument();

    // DevPilot should show running status and current task
    const devpilotCard = screen.getByTestId("agent-card-devpilot");
    expect(devpilotCard).toHaveTextContent("Refactor database pooling");
    expect(devpilotCard).toHaveTextContent("11 total tasks");

    // DevMemory should specifically show memories indexed (not tasks)
    const devmemoryCard = screen.getByTestId("agent-card-devmemory");
    expect(devmemoryCard).toHaveTextContent("0 memories indexed");
  });

  it("filters agents by status tabs", async () => {
    render(<AgentsPage />);

    await waitFor(() => {
      expect(screen.getByTestId("mesh-online-badge")).toBeInTheDocument();
    });

    // Click 'running' filter
    const runningFilter = screen.getByTestId("filter-running");
    fireEvent.click(runningFilter);

    // Only running agents (devpilot and testpilot) should be visible
    expect(screen.getByTestId("agent-card-devpilot")).toBeInTheDocument();
    expect(screen.getByTestId("agent-card-testpilot")).toBeInTheDocument();
    expect(screen.queryByTestId("agent-card-impactmind")).not.toBeInTheDocument();
    expect(screen.queryByTestId("agent-card-devmemory")).not.toBeInTheDocument();

    // Click 'idle' filter
    const idleFilter = screen.getByTestId("filter-idle");
    fireEvent.click(idleFilter);

    // Only devmemory should be visible
    expect(screen.getByTestId("agent-card-devmemory")).toBeInTheDocument();
    expect(screen.queryByTestId("agent-card-devpilot")).not.toBeInTheDocument();

    // Click 'all' filter
    const allFilter = screen.getByTestId("filter-all");
    fireEvent.click(allFilter);

    expect(screen.getByTestId("agent-card-devpilot")).toBeInTheDocument();
    expect(screen.getByTestId("agent-card-devmemory")).toBeInTheDocument();
  });

  it("expands execution history on card when clicking History toggle", async () => {
    render(<AgentsPage />);

    await waitFor(() => {
      expect(screen.getByTestId("agent-card-devpilot")).toBeInTheDocument();
    });

    const devpilotCard = screen.getByTestId("agent-card-devpilot");
    const historyButton = devpilotCard.querySelector("button:has(svg)");
    expect(historyButton).toBeInTheDocument();

    // Click history button
    fireEvent.click(historyButton!);

    // Should reveal recent execution items
    await waitFor(() => {
      expect(devpilotCard).toHaveTextContent("Recent Executions (1)");
      expect(devpilotCard).toHaveTextContent("Branch: feature/pooling");
    });
  });

  it("handles refresh action when clicking Check Agent Health", async () => {
    render(<AgentsPage />);

    await waitFor(() => {
      expect(screen.getByTestId("refresh-mesh-button")).toBeInTheDocument();
    });

    const refreshButton = screen.getByTestId("refresh-mesh-button");
    fireEvent.click(refreshButton);

    await waitFor(() => {
      expect(agentsApi.fetchAgentMeshOverview).toHaveBeenCalledTimes(2);
    });
  });

  it("renders error state when mesh fetch fails", async () => {
    vi.spyOn(agentsApi, "fetchAgentMeshOverview").mockRejectedValue(new Error("Network telemetry error"));

    render(<AgentsPage />);

    await waitFor(() => {
      expect(screen.getByText("Network telemetry error")).toBeInTheDocument();
    });

    expect(screen.getByText("Retry")).toBeInTheDocument();
  });

  it("handles repository switching and filters telemetry", async () => {
    render(<AgentsPage />);

    await waitFor(() => {
      expect(screen.getByRole("combobox", { name: "Filter by Repository" })).toBeInTheDocument();
    });

    const repoSelect = screen.getByRole("combobox", { name: "Filter by Repository" });
    fireEvent.change(repoSelect, { target: { value: "repo-1" } });

    await waitFor(() => {
      expect(agentsApi.fetchAgentMeshOverview).toHaveBeenCalledWith("ws-alpha-123", "repo-1");
    });
  });

  it("renders ERROR status agent card appropriately", async () => {
    const errorMeshData: agentsApi.AgentMeshResponse = {
      ...MOCK_MESH_DATA,
      online_agents: 6,
      agents: [
        {
          ...MOCK_MESH_DATA.agents[0],
          id: "devpilot",
          status: "ERROR",
          active_executions: 0,
          failed_executions: 1,
          current_task: "Build failed on target branch",
        },
        ...MOCK_MESH_DATA.agents.slice(1),
      ],
    };
    vi.spyOn(agentsApi, "fetchAgentMeshOverview").mockResolvedValue(errorMeshData);

    render(<AgentsPage />);

    await waitFor(() => {
      expect(screen.getByTestId("agent-card-devpilot")).toBeInTheDocument();
    });

    const devpilotCard = screen.getByTestId("agent-card-devpilot");
    expect(devpilotCard).toHaveTextContent("ERROR");
    expect(devpilotCard).toHaveTextContent("Build failed on target branch");
  });
});
