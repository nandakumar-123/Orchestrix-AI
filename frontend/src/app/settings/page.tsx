"use client";

import * as React from "react";
import { AppShell } from "@/components/layout/app-shell";
import { PageHeader } from "@/components/shared/page-header";
import { Card, CardHeader, CardTitle, CardDescription, CardContent } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Button } from "@/components/ui/button";
import { Tabs, TabsList, TabsTrigger, TabsContent } from "@/components/ui/tabs";
import { Badge } from "@/components/ui/badge";
import { Tooltip } from "@/components/ui/tooltip";
import { Save, Check, Loader2, RefreshCw, AlertCircle, ExternalLink, ShieldCheck } from "lucide-react";
import { fetchCurrentUser, CurrentUser } from "@/lib/auth";
import {
  fetchWorkspaceSettings,
  updateWorkspaceSettings,
  fetchAIModelsSettings,
  fetchIntegrationsSettings,
  WorkspaceSettings,
  AIModelConfigItem,
  IntegrationStatusItem,
} from "@/lib/settings";
import Link from "next/link";

export default function SettingsPage() {
  const [currentUser, setCurrentUser] = React.useState<CurrentUser | null>(null);
  const [workspaceSettings, setWorkspaceSettings] = React.useState<WorkspaceSettings | null>(null);
  const [aiModels, setAiModels] = React.useState<AIModelConfigItem[]>([]);
  const [integrations, setIntegrations] = React.useState<IntegrationStatusItem[]>([]);

  const [workspaceNameInput, setWorkspaceNameInput] = React.useState("");
  const [loading, setLoading] = React.useState(true);
  const [saving, setSaving] = React.useState(false);
  const [savedSuccess, setSavedSuccess] = React.useState(false);
  const [errorMessage, setErrorMessage] = React.useState<string | null>(null);

  const activeWorkspace = currentUser?.workspaces?.[0] ?? null;
  const workspaceId = activeWorkspace?.workspace_id ?? null;

  const loadData = React.useCallback(async (wsId: string) => {
    setLoading(true);
    setErrorMessage(null);
    try {
      const [ws, models, ints] = await Promise.all([
        fetchWorkspaceSettings(wsId),
        fetchAIModelsSettings(wsId),
        fetchIntegrationsSettings(wsId),
      ]);
      setWorkspaceSettings(ws);
      setWorkspaceNameInput(ws.workspace_name);
      setAiModels(models);
      setIntegrations(ints);
    } catch (err) {
      setErrorMessage(err instanceof Error ? err.message : "Failed to load settings");
    } finally {
      setLoading(false);
    }
  }, []);

  React.useEffect(() => {
    fetchCurrentUser().then((user) => {
      setCurrentUser(user);
      if (user?.workspaces?.[0]?.workspace_id) {
        loadData(user.workspaces[0].workspace_id);
      } else {
        setLoading(false);
      }
    });
  }, [loadData]);

  const handleSave = async () => {
    if (!workspaceId) return;
    setSaving(true);
    setErrorMessage(null);
    try {
      const updated = await updateWorkspaceSettings(
        workspaceId,
        workspaceNameInput
      );
      setWorkspaceSettings(updated);
      setWorkspaceNameInput(updated.workspace_name);
      setSavedSuccess(true);
      setTimeout(() => setSavedSuccess(false), 2500);
    } catch (err) {
      setErrorMessage(err instanceof Error ? err.message : "Failed to save settings");
    } finally {
      setSaving(false);
    }
  };

  const isEditable = workspaceSettings?.role === "ADMIN" || workspaceSettings?.role === "OWNER";
  const hasChanges = workspaceSettings && workspaceNameInput !== workspaceSettings.workspace_name;

  return (
    <AppShell>
      <PageHeader
        title="Settings & Workspace Preferences"
        subtitle="Manage workspace parameters, authentic AI reasoning providers, and version control integrations."
        actions={
          <div className="flex items-center gap-2">
            <Tooltip content="Reload authentic settings from backend">
              <Button
                variant="outline"
                size="sm"
                className="h-8 text-xs hover:bg-slate-100 transition-colors"
                onClick={() => workspaceId && loadData(workspaceId)}
                disabled={loading || saving}
              >
                <RefreshCw className={`h-3.5 w-3.5 mr-1 ${loading ? "animate-spin" : ""}`} />
                Refresh
              </Button>
            </Tooltip>
            {isEditable && (
              <Button
                size="sm"
                onClick={handleSave}
                disabled={saving || !hasChanges || !workspaceNameInput.trim()}
                className="text-xs h-8 shadow-xs"
              >
                {saving ? (
                  <>
                    <Loader2 className="h-3.5 w-3.5 animate-spin mr-1" />
                    Saving...
                  </>
                ) : savedSuccess ? (
                  <>
                    <Check className="h-3.5 w-3.5 mr-1 text-emerald-300" />
                    Saved
                  </>
                ) : (
                  <>
                    <Save className="h-3.5 w-3.5 mr-1" />
                    Save Changes
                  </>
                )}
              </Button>
            )}
          </div>
        }
      />

      {errorMessage && (
        <div className="mb-4 flex items-center gap-2 rounded-lg border border-red-200 bg-red-50 p-3 text-xs text-red-700">
          <AlertCircle className="h-4 w-4 shrink-0" />
          <span>{errorMessage}</span>
        </div>
      )}

      {loading ? (
        <div className="flex h-64 items-center justify-center">
          <Loader2 className="h-6 w-6 animate-spin text-blue-600" />
        </div>
      ) : (
        <Tabs defaultValue="general">
          <TabsList className="bg-slate-100/80 p-1 border border-slate-200/60 rounded-lg">
            <TabsTrigger value="general" className="text-xs font-medium">General Settings</TabsTrigger>
            <TabsTrigger value="models" className="text-xs font-medium">AI Models</TabsTrigger>
            <TabsTrigger value="integrations" className="text-xs font-medium">Integrations</TabsTrigger>
          </TabsList>

          {/* Tab A: General Settings */}
          <TabsContent value="general" className="space-y-4 pt-3">
            <Card className="border-slate-200 bg-white shadow-xs">
              <CardHeader className="pb-3 border-b border-slate-100">
                <CardTitle className="text-sm font-semibold text-slate-900">Workspace Details</CardTitle>
                <CardDescription className="text-xs text-slate-500">
                  Primary workspace organization and default branch parameters.
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-4 max-w-xl text-xs pt-4">
                <div className="space-y-1.5">
                  <label className="font-medium text-slate-700">Workspace Name</label>
                  <Input
                    value={workspaceNameInput}
                    onChange={(e) => setWorkspaceNameInput(e.target.value)}
                    disabled={!isEditable || saving}
                    placeholder="Enter workspace name"
                    className="h-8 text-xs font-medium"
                  />
                  {!isEditable && (
                    <p className="text-[11px] text-slate-400">
                      You need Admin or Owner permissions to update workspace name.
                    </p>
                  )}
                </div>

                <div className="space-y-1.5">
                  <label className="font-medium text-slate-700">Default Target Branch</label>
                  <Input
                    value={workspaceSettings?.default_branch || "main"}
                    disabled
                    className="h-8 text-xs font-mono bg-slate-50 text-slate-600"
                  />
                  <p className="text-[11px] text-slate-400">
                    Target branch for autonomous DevPilot pull requests and branches.
                  </p>
                </div>

                <div className="space-y-1.5">
                  <label className="font-medium text-slate-700">Your Workspace Role</label>
                  <div>
                    <Badge variant="outline" className="font-mono text-xs text-blue-700 bg-blue-50 border-blue-200">
                      {workspaceSettings?.role || "MEMBER"}
                    </Badge>
                  </div>
                </div>
              </CardContent>
            </Card>
          </TabsContent>

          {/* Tab B: AI Models */}
          <TabsContent value="models" className="space-y-4 pt-3">
            <Card className="border-slate-200 bg-white shadow-xs">
              <CardHeader className="pb-3 border-b border-slate-100">
                <CardTitle className="text-sm font-semibold text-slate-900">Configured AI Reasoning Engines</CardTitle>
                <CardDescription className="text-xs text-slate-500">
                  Authoritative model routing and fallback states for autonomous specialist agents.
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-4 pt-4">
                <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                  {aiModels.map((agent) => (
                    <div
                      key={agent.agent_id}
                      className="p-3.5 rounded-lg border border-slate-200 bg-slate-50/50 hover:bg-slate-50 hover:border-slate-300 transition-all flex flex-col justify-between"
                    >
                      <div>
                        <div className="flex items-center justify-between mb-1.5">
                          <span className="font-semibold text-xs text-slate-900">{agent.agent_name}</span>
                          <Badge
                            variant={agent.is_fallback ? "warning" : "success"}
                            className="text-[10px] capitalize"
                          >
                            {agent.status}
                          </Badge>
                        </div>
                        <p className="text-[11px] text-slate-500 mb-2">{agent.role}</p>
                        <div className="space-y-1 text-xs">
                          <div className="flex items-center justify-between py-0.5 border-t border-slate-100">
                            <span className="text-slate-400 text-[11px]">Provider</span>
                            <span className="font-medium text-slate-700">{agent.provider}</span>
                          </div>
                          <div className="flex items-center justify-between py-0.5 border-t border-slate-100">
                            <span className="text-slate-400 text-[11px]">Model</span>
                            <span className="font-mono text-slate-800 text-[11px]">{agent.configured_model}</span>
                          </div>
                        </div>
                      </div>
                    </div>
                  ))}
                </div>

                <div className="p-3 rounded-lg bg-blue-50/60 border border-blue-100 text-slate-600 text-[11px] leading-relaxed flex items-center gap-2">
                  <ShieldCheck className="h-4 w-4 text-blue-600 shrink-0" />
                  <span>
                    API keys are securely resolved from backend environment variables and are never transmitted to client bundles or displayed in the UI.
                  </span>
                </div>
              </CardContent>
            </Card>
          </TabsContent>

          {/* Tab C: Integrations */}
          <TabsContent value="integrations" className="space-y-4 pt-3">
            <Card className="border-slate-200 bg-white shadow-xs">
              <CardHeader className="pb-3 border-b border-slate-100">
                <CardTitle className="text-sm font-semibold text-slate-900">Third-Party Integrations</CardTitle>
                <CardDescription className="text-xs text-slate-500">
                  Connected external systems powering repository tracking, AST analysis, and automated PRs.
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-3 pt-4">
                {integrations.map((item) => (
                  <div
                    key={item.id}
                    className="flex items-center justify-between p-3.5 rounded-lg border border-slate-200 bg-slate-50/50 hover:bg-slate-50 transition-colors"
                  >
                    <div className="space-y-0.5">
                      <div className="flex items-center gap-2">
                        <span className="font-semibold text-xs text-slate-900">{item.name}</span>
                        <Badge
                          variant={item.connected ? "success" : "secondary"}
                          className="text-[10px]"
                        >
                          {item.health_status}
                        </Badge>
                      </div>
                      {item.account_identifier && (
                        <p className="text-[11px] text-slate-500 font-mono">
                          Connected as {item.account_identifier}
                        </p>
                      )}
                    </div>

                    <div className="flex items-center gap-2">
                      <Link href="/repositories">
                        <Button variant="outline" size="sm" className="h-7 text-xs hover:bg-white">
                          Manage Repositories
                          <ExternalLink className="h-3 w-3 ml-1" />
                        </Button>
                      </Link>
                    </div>
                  </div>
                ))}
              </CardContent>
            </Card>
          </TabsContent>
        </Tabs>
      )}
    </AppShell>
  );
}
