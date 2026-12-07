import { fetchWithAuth } from "./auth";

export interface WorkspaceSettings {
  workspace_id: string;
  workspace_name: string;
  workspace_slug: string;
  role: string;
  default_branch: string;
}

export interface AIModelConfigItem {
  agent_id: string;
  agent_name: string;
  role: string;
  provider: string;
  configured_model: string;
  is_fallback: boolean;
  status: string;
  is_configurable: boolean;
}

export interface IntegrationStatusItem {
  id: string;
  name: string;
  connected: boolean;
  account_identifier?: string | null;
  health_status: string;
  connected_at?: string | null;
}

export async function fetchWorkspaceSettings(workspaceId: string): Promise<WorkspaceSettings> {
  const res = await fetchWithAuth(`/api/v1/settings/workspace?workspace_id=${workspaceId}`);
  if (!res.ok) {
    throw new Error(`Failed to load workspace settings: ${res.statusText}`);
  }
  return res.json();
}

export async function updateWorkspaceSettings(
  workspaceId: string,
  workspaceName: string
): Promise<WorkspaceSettings> {
  const res = await fetchWithAuth(`/api/v1/settings/workspace?workspace_id=${workspaceId}`, {
    method: "PATCH",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({ workspace_name: workspaceName }),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail || `Failed to update workspace settings: ${res.statusText}`);
  }
  return res.json();
}

export async function fetchAIModelsSettings(workspaceId: string): Promise<AIModelConfigItem[]> {
  const res = await fetchWithAuth(`/api/v1/settings/ai-models?workspace_id=${workspaceId}`);
  if (!res.ok) {
    throw new Error(`Failed to load AI model settings: ${res.statusText}`);
  }
  const data = await res.json();
  return data.models;
}

export async function fetchIntegrationsSettings(workspaceId: string): Promise<IntegrationStatusItem[]> {
  const res = await fetchWithAuth(`/api/v1/settings/integrations?workspace_id=${workspaceId}`);
  if (!res.ok) {
    throw new Error(`Failed to load integrations: ${res.statusText}`);
  }
  const data = await res.json();
  return data.integrations;
}

