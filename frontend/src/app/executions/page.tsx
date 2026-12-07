"use client";

import * as React from "react";
import { AppShell } from "@/components/layout/app-shell";
import { PageHeader } from "@/components/shared/page-header";
import { Table, TableHeader, TableBody, TableRow, TableHead, TableCell } from "@/components/ui/table";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Tooltip } from "@/components/ui/tooltip";
import { RotateCw, Loader2, AlertCircle, History } from "lucide-react";
import { fetchCurrentUser } from "@/lib/auth";
import { getDashboardOverview, ActivityEventItem } from "@/lib/dashboard";
import Link from "next/link";

export default function ExecutionsPage() {
  const [activities, setActivities] = React.useState<ActivityEventItem[]>([]);
  const [loading, setLoading] = React.useState(true);
  const [refreshing, setRefreshing] = React.useState(false);
  const [error, setError] = React.useState<string | null>(null);

  const loadLogs = React.useCallback(async (wsId: string, isManual = false) => {
    if (isManual) setRefreshing(true);
    else setLoading(true);
    setError(null);
    try {
      const overview = await getDashboardOverview(wsId);
      setActivities(overview.activities || []);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load execution audit logs");
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, []);

  const [activeWsId, setActiveWsId] = React.useState<string | null>(null);

  React.useEffect(() => {
    fetchCurrentUser().then((user) => {
      const wsId = user?.workspaces?.[0]?.workspace_id;
      if (wsId) {
        setActiveWsId(wsId);
        loadLogs(wsId);
      } else {
        setLoading(false);
      }
    });
  }, [loadLogs]);

  return (
    <AppShell>
      <PageHeader
        title="Execution Runs & Audit Log"
        subtitle="Authoritative chronological execution trace of autonomous AI engineering activities and state transitions."
        actions={
          <Tooltip content="Refresh persisted execution records">
            <Button
              variant="outline"
              size="sm"
              className="text-xs h-8 hover:bg-slate-100 transition-colors"
              onClick={() => activeWsId && loadLogs(activeWsId, true)}
              disabled={loading || refreshing}
            >
              <RotateCw className={`h-3.5 w-3.5 mr-1.5 text-slate-500 ${refreshing ? "animate-spin" : ""}`} />
              Refresh Logs
            </Button>
          </Tooltip>
        }
      />

      {error && (
        <div className="mb-4 flex items-center gap-2 rounded-lg border border-red-200 bg-red-50 p-3 text-xs text-red-700">
          <AlertCircle className="h-4 w-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {loading ? (
        <div className="flex h-64 items-center justify-center">
          <Loader2 className="h-6 w-6 animate-spin text-blue-600" />
        </div>
      ) : activities.length === 0 ? (
        <div className="flex flex-col items-center justify-center p-12 text-center rounded-xl border border-dashed border-slate-200 bg-white shadow-xs">
          <History className="h-10 w-10 text-slate-300 mb-3" />
          <h3 className="text-sm font-semibold text-slate-800">No Execution Records Found</h3>
          <p className="text-xs text-slate-500 max-w-sm mt-1">
            Execute a DevPilot task, TestPilot test run, or SecureFlow vulnerability scan to generate authentic audit logs.
          </p>
          <div className="mt-4 flex gap-2">
            <Link href="/devpilot">
              <Button size="sm" className="h-7 text-xs">Go to DevPilot</Button>
            </Link>
            <Link href="/workflows">
              <Button size="sm" variant="outline" className="h-7 text-xs">Workflows</Button>
            </Link>
          </div>
        </div>
      ) : (
        <div className="rounded-xl border border-slate-200 bg-white overflow-hidden shadow-xs">
          <Table>
            <TableHeader>
              <TableRow className="bg-slate-50/75 border-b border-slate-200">
                <TableHead className="text-xs font-semibold text-slate-700">Execution / Event</TableHead>
                <TableHead className="text-xs font-semibold text-slate-700">Repository</TableHead>
                <TableHead className="text-xs font-semibold text-slate-700">Agent</TableHead>
                <TableHead className="text-xs font-semibold text-slate-700">Status</TableHead>
                <TableHead className="text-xs font-semibold text-slate-700 text-right">Timestamp</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {activities.map((act) => (
                <TableRow key={act.id} className="hover:bg-slate-50/80 transition-colors">
                  <TableCell>
                    <div className="font-semibold text-slate-900 text-xs">
                      {act.title}
                    </div>
                    {act.description && (
                      <div className="text-[11px] text-slate-500 mt-0.5 max-w-md line-clamp-1">
                        {act.description}
                      </div>
                    )}
                  </TableCell>
                  <TableCell>
                    <span className="font-mono text-[11px] bg-slate-100 text-slate-700 px-2 py-0.5 rounded border border-slate-200/60">
                      {act.repository_name || "Workspace"}
                    </span>
                  </TableCell>
                  <TableCell>
                    <Badge variant="agent" className="text-[10px] capitalize">
                      {act.agent || "System"}
                    </Badge>
                  </TableCell>
                  <TableCell>
                    <Badge
                      variant={
                        act.status.toLowerCase().includes("completed") || act.status.toLowerCase().includes("passed") || act.status.toLowerCase().includes("success")
                          ? "success"
                          : act.status.toLowerCase().includes("running") || act.status.toLowerCase().includes("progress")
                          ? "default"
                          : act.status.toLowerCase().includes("failed") || act.status.toLowerCase().includes("error")
                          ? "destructive"
                          : "secondary"
                      }
                      className="capitalize text-[10px]"
                    >
                      {act.status.replace("_", " ")}
                    </Badge>
                  </TableCell>
                  <TableCell className="text-right text-[11px] text-slate-500 font-mono">
                    {new Date(act.created_at).toLocaleString(undefined, {
                      month: "short",
                      day: "numeric",
                      hour: "2-digit",
                      minute: "2-digit",
                    })}
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </div>
      )}
    </AppShell>
  );
}
