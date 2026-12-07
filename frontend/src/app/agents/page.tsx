"use client";

import * as React from "react";
import { AppShell } from "@/components/layout/app-shell";
import { PageHeader } from "@/components/shared/page-header";
import { AgentGrid } from "@/components/agents/agent-grid";
import { Card, CardContent } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Bot, Cpu, ShieldCheck, RefreshCw, FolderGit2, AlertCircle, Loader2 } from "lucide-react";
import { CurrentUser, fetchCurrentUser, WorkspaceMembership } from "@/lib/auth";
import { fetchWorkspaceRepositories, WorkspaceRepository } from "@/lib/github";
import { fetchAgentMeshOverview, AgentMeshResponse, AgentMeshItem } from "@/lib/agents";

export default function AgentsPage() {
  const [, setUser] = React.useState<CurrentUser | null>(null);
  const [workspaces, setWorkspaces] = React.useState<WorkspaceMembership[]>([]);
  const [selectedWorkspaceId, setSelectedWorkspaceId] = React.useState<string>("");
  const [repositories, setRepositories] = React.useState<WorkspaceRepository[]>([]);
  const [selectedRepoId, setSelectedRepoId] = React.useState<string>("");

  const [meshData, setMeshData] = React.useState<AgentMeshResponse | null>(null);
  const [isLoading, setIsLoading] = React.useState<boolean>(true);
  const [isRefreshing, setIsRefreshing] = React.useState<boolean>(false);
  const [error, setError] = React.useState<string | null>(null);
  const [selectedStatus, setSelectedStatus] = React.useState<string>("all");

  const loadMeshData = React.useCallback(async (wsId: string, repoId?: string, isBackground = false) => {
    if (!wsId) return;
    if (isBackground) {
      setIsRefreshing(true);
    } else {
      setIsLoading(true);
    }
    setError(null);
    try {
      const data = await fetchAgentMeshOverview(wsId, repoId || null);
      setMeshData(data);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Failed to load agent mesh status");
    } finally {
      setIsLoading(false);
      setIsRefreshing(false);
    }
  }, []);

  // Initialize User, Workspace, Repositories
  React.useEffect(() => {
    async function init() {
      try {
        const u = await fetchCurrentUser();
        if (u && u.workspaces && u.workspaces.length > 0) {
          setUser(u);
          setWorkspaces(u.workspaces);
          const firstWs = u.workspaces[0].workspace_id;
          setSelectedWorkspaceId(firstWs);

          // Fetch repositories for workspace
          try {
            const repos = await fetchWorkspaceRepositories(firstWs);
            setRepositories(repos);
          } catch {
            setRepositories([]);
          }

          loadMeshData(firstWs);
        } else {
          setIsLoading(false);
          setError("No active workspace found for user.");
        }
      } catch (err: unknown) {
        setIsLoading(false);
        setError(err instanceof Error ? err.message : "Authentication failed");
      }
    }
    init();
  }, [loadMeshData]);

  // Handle Workspace Switch
  const handleWorkspaceChange = async (wsId: string) => {
    setSelectedWorkspaceId(wsId);
    setSelectedRepoId("");
    try {
      const repos = await fetchWorkspaceRepositories(wsId);
      setRepositories(repos);
    } catch {
      setRepositories([]);
    }
    loadMeshData(wsId, undefined);
  };

  // Handle Repository Switch
  const handleRepoChange = (repoId: string) => {
    setSelectedRepoId(repoId);
    loadMeshData(selectedWorkspaceId, repoId || undefined);
  };

  // Filter agents by status
  const agentsList: AgentMeshItem[] = meshData?.agents || [];
  const filteredAgents = agentsList.filter((agent) => {
    if (selectedStatus === "all") return true;
    const statusUpper = agent.status.toUpperCase();
    if (selectedStatus === "running") return statusUpper === "RUNNING";
    if (selectedStatus === "available") return statusUpper === "AVAILABLE";
    if (selectedStatus === "idle") return statusUpper === "IDLE";
    return true;
  });

  return (
    <AppShell>
      <PageHeader
        title="AI Agent Mesh"
        subtitle="Autonomous specialist agents operating in an event-driven coordination mesh."
        badge={
          meshData ? (
            <Badge
              variant={meshData.running_agents > 0 ? "default" : "success"}
              dotColor={meshData.running_agents > 0 ? "bg-blue-500 animate-pulse" : "bg-emerald-500"}
              data-testid="mesh-online-badge"
            >
              {meshData.online_agents} Online
            </Badge>
          ) : (
            <Badge variant="secondary" dotColor="bg-slate-400">
              Connecting...
            </Badge>
          )
        }
        actions={
          <div className="flex items-center gap-2">
            {/* Workspace Selector */}
            {workspaces.length > 1 && (
              <select
                aria-label="Select Workspace"
                value={selectedWorkspaceId}
                onChange={(e) => handleWorkspaceChange(e.target.value)}
                className="h-8 text-xs bg-white border border-slate-200 rounded-lg px-2.5 font-medium text-slate-800 shadow-xs focus:ring-1 focus:ring-blue-500 cursor-pointer"
              >
                {workspaces.map((ws) => (
                  <option key={ws.workspace_id} value={ws.workspace_id}>
                    {ws.name}
                  </option>
                ))}
              </select>
            )}

            {/* Repository Filter */}
            {repositories.length > 0 && (
              <div className="flex items-center gap-1.5 bg-white border border-slate-200 rounded-lg px-2.5 h-8 shadow-xs">
                <FolderGit2 className="h-3.5 w-3.5 text-slate-500" />
                <select
                  aria-label="Filter by Repository"
                  value={selectedRepoId}
                  onChange={(e) => handleRepoChange(e.target.value)}
                  className="text-xs bg-transparent border-0 focus:ring-0 text-slate-800 font-medium cursor-pointer pr-4"
                >
                  <option value="">All Repositories</option>
                  {repositories.map((r) => (
                    <option key={r.id} value={r.id}>
                      {r.name}
                    </option>
                  ))}
                </select>
              </div>
            )}

            {/* Check Agent Health / Refresh */}
            <Button
              variant="outline"
              size="sm"
              onClick={() => loadMeshData(selectedWorkspaceId, selectedRepoId || undefined, true)}
              disabled={isRefreshing || isLoading}
              className="text-xs h-8 shadow-xs"
              data-testid="refresh-mesh-button"
            >
              <RefreshCw className={`h-3.5 w-3.5 mr-1.5 text-slate-500 ${isRefreshing ? "animate-spin" : ""}`} />
              Check Agent Health
            </Button>
          </div>
        }
      />

      {/* Error Alert */}
      {error && (
        <Card className="border-red-200 bg-red-50 text-red-800">
          <CardContent className="p-4 flex items-center justify-between">
            <div className="flex items-center gap-2">
              <AlertCircle className="h-4 w-4 text-red-600 shrink-0" />
              <p className="text-xs font-medium">{error}</p>
            </div>
            <Button
              variant="outline"
              size="sm"
              onClick={() => loadMeshData(selectedWorkspaceId, selectedRepoId || undefined)}
              className="text-xs h-7 bg-white hover:bg-red-100 text-red-700 border-red-300"
            >
              Retry
            </Button>
          </CardContent>
        </Card>
      )}

      {/* Mesh Status Overview Cards */}
      <Card className="border-slate-200/90 bg-white">
        <CardContent className="p-4 sm:p-5">
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 divide-y sm:divide-y-0 sm:divide-x divide-slate-100">
            <div className="flex items-center gap-3">
              <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-blue-50 text-blue-600">
                <Bot className="h-5 w-5" />
              </div>
              <div>
                <p className="text-xs text-slate-400 font-mono">Specialist Roles</p>
                <h4 className="text-sm font-semibold text-slate-900">
                  Dev, Impact, Test, Sec, Flow, Mem
                </h4>
              </div>
            </div>

            <div className="flex items-center gap-3 pt-3 sm:pt-0 sm:pl-4">
              <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-emerald-50 text-emerald-600">
                <ShieldCheck className="h-5 w-5" />
              </div>
              <div>
                <p className="text-xs text-slate-400 font-mono">Running Agents</p>
                <h4 className="text-sm font-semibold text-slate-900" data-testid="mesh-running-count">
                  {meshData ? `${meshData.running_agents} currently active` : "0 active"}
                </h4>
              </div>
            </div>

            <div className="flex items-center gap-3 pt-3 sm:pt-0 sm:pl-4">
              <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-indigo-50 text-indigo-600">
                <Cpu className="h-5 w-5" />
              </div>
              <div>
                <p className="text-xs text-slate-400 font-mono">Total Tasks Executed</p>
                <h4 className="text-sm font-semibold text-slate-900" data-testid="mesh-total-tasks">
                  {meshData ? `${meshData.total_tasks_executed} autonomous tasks` : "0 autonomous tasks"}
                </h4>
              </div>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Filter Tabs */}
      <div className="flex items-center gap-2">
        {["all", "running", "available", "idle"].map((status) => (
          <Button
            key={status}
            variant={selectedStatus === status ? "default" : "outline"}
            size="sm"
            onClick={() => setSelectedStatus(status)}
            className="capitalize text-xs h-7 px-3"
            data-testid={`filter-${status}`}
          >
            {status}
            {meshData && status === "all" && ` (${meshData.agents.length})`}
            {meshData && status === "running" && ` (${meshData.running_agents})`}
            {meshData && status === "idle" && ` (${meshData.idle_agents})`}
            {meshData && status === "available" && ` (${meshData.online_agents - meshData.running_agents})`}
          </Button>
        ))}
      </div>

      {/* Loading Skeleton */}
      {isLoading && (
        <div className="flex flex-col items-center justify-center py-16 gap-3 bg-white rounded-lg border border-slate-100">
          <Loader2 className="h-7 w-7 animate-spin text-blue-600" />
          <p className="text-xs text-slate-500 font-mono">Connecting to AI Agent Mesh telemetry...</p>
        </div>
      )}

      {/* Empty State */}
      {!isLoading && filteredAgents.length === 0 && (
        <Card className="border-slate-200 bg-white">
          <CardContent className="p-8 text-center space-y-2">
            <Bot className="h-8 w-8 text-slate-400 mx-auto" />
            <h4 className="text-sm font-semibold text-slate-800">No agents match selected filter</h4>
            <p className="text-xs text-slate-500">
              Try switching status filters or clearing repository constraints.
            </p>
            <Button
              variant="outline"
              size="sm"
              onClick={() => setSelectedStatus("all")}
              className="text-xs h-7 mt-2"
            >
              Show all agents
            </Button>
          </CardContent>
        </Card>
      )}

      {/* Agent Grid */}
      {!isLoading && filteredAgents.length > 0 && (
        <AgentGrid agents={filteredAgents} />
      )}
    </AppShell>
  );
}
