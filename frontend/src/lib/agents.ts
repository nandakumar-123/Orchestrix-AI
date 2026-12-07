import { fetchWithAuth } from "./auth";
import { getResponseErrorMessage } from "./api-error";

export type AgentStatus = "RUNNING" | "AVAILABLE" | "IDLE" | "ERROR";

export interface AgentExecutionSummary {
  id: string;
  title: string;
  status: string;
  created_at?: string | null;
  completed_at?: string | null;
  details?: string | null;
}

export interface AgentMeshItem {
  id: string;
  name: string;
  role: string;
  purpose: string;
  icon_name: string;
  route: string;
  status: AgentStatus;
  active_executions: number;
  completed_executions: number;
  failed_executions: number;
  total_executions: number;
  last_execution_time?: string | null;
  current_task?: string | null;
  capabilities: string[];
  metrics: Record<string, unknown>;
  recent_history: AgentExecutionSummary[];
}

export interface AgentMeshResponse {
  workspace_id: string;
  repository_id?: string | null;
  total_agents: number;
  online_agents: number;
  running_agents: number;
  idle_agents: number;
  total_tasks_executed: number;
  agents: AgentMeshItem[];
}

/**
 * Fetch real-time AI Agent Mesh status, execution telemetry, and recent history.
 * Authenticated and workspace tenant-isolated.
 */
export async function fetchAgentMeshOverview(
  workspaceId: string,
  repositoryId?: string | null
): Promise<AgentMeshResponse> {
  const params = new URLSearchParams({ workspace_id: workspaceId });
  if (repositoryId) {
    params.set("repository_id", repositoryId);
  }

  const res = await fetchWithAuth(`/api/v1/agents/mesh?${params.toString()}`);
  if (!res.ok) {
    const errorMsg = await getResponseErrorMessage(res, "Failed to fetch AI agent mesh overview");
    throw new Error(errorMsg);
  }

  return res.json();
}

/**
 * Fetch detailed telemetry and execution history for a specific specialist agent.
 */
export async function fetchAgentDetails(
  agentId: string,
  workspaceId: string,
  repositoryId?: string | null
): Promise<AgentMeshItem> {
  const params = new URLSearchParams({ workspace_id: workspaceId });
  if (repositoryId) {
    params.set("repository_id", repositoryId);
  }

  const res = await fetchWithAuth(`/api/v1/agents/${encodeURIComponent(agentId)}?${params.toString()}`);
  if (!res.ok) {
    const errorMsg = await getResponseErrorMessage(res, `Failed to fetch details for agent ${agentId}`);
    throw new Error(errorMsg);
  }

  return res.json();
}
