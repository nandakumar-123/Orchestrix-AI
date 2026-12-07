"use client";

import * as React from "react";
import { AppShell } from "@/components/layout/app-shell";
import { PageHeader } from "@/components/shared/page-header";
import { Card, CardContent } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Tooltip } from "@/components/ui/tooltip";
import { CheckCircle2, AlertTriangle, Info, Bell, RotateCw, Loader2, ExternalLink } from "lucide-react";
import { fetchCurrentUser } from "@/lib/auth";
import { getDashboardOverview } from "@/lib/dashboard";
import Link from "next/link";

interface NotificationItem {
  id: string;
  title: string;
  message: string;
  timestamp: string;
  type: "info" | "warning" | "success" | "error";
  unread: boolean;
  agent: string;
  linkHref?: string;
}

export default function NotificationsPage() {
  const [notifications, setNotifications] = React.useState<NotificationItem[]>([]);
  const [loading, setLoading] = React.useState(true);
  const [refreshing, setRefreshing] = React.useState(false);
  const [readIds, setReadIds] = React.useState<Set<string>>(new Set());

  const loadNotifications = React.useCallback(async (wsId: string, isManual = false) => {
    if (isManual) setRefreshing(true);
    else setLoading(true);
    try {
      const overview = await getDashboardOverview(wsId);
      const items: NotificationItem[] = (overview.activities || []).map((act) => {
        let type: "info" | "warning" | "success" | "error" = "info";
        let linkHref = "/dashboard";
        const st = act.status.toLowerCase();

        if (st.includes("failed") || st.includes("error")) {
          type = "error";
        } else if (st.includes("needs_clarification") || st.includes("awaiting")) {
          type = "warning";
        } else if (st.includes("completed") || st.includes("passed") || st.includes("success")) {
          type = "success";
        }

        if (act.agent?.toLowerCase() === "devpilot") linkHref = "/devpilot";
        else if (act.agent?.toLowerCase() === "secureflow") linkHref = "/security";
        else if (act.agent?.toLowerCase() === "testpilot") linkHref = "/testing";
        else if (act.agent?.toLowerCase() === "impactmind") linkHref = "/impact";

        return {
          id: act.id,
          title: act.title,
          message: act.description || `Status: ${act.status} in ${act.repository_name || "Workspace"}`,
          timestamp: new Date(act.created_at).toLocaleString(undefined, {
            month: "short",
            day: "numeric",
            hour: "2-digit",
            minute: "2-digit",
          }),
          type,
          unread: !readIds.has(act.id),
          agent: act.agent || "System",
          linkHref,
        };
      });
      setNotifications(items);
    } catch {
      // Graceful fallback to empty state
      setNotifications([]);
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, [readIds]);

  const [activeWsId, setActiveWsId] = React.useState<string | null>(null);

  React.useEffect(() => {
    fetchCurrentUser().then((user) => {
      const wsId = user?.workspaces?.[0]?.workspace_id;
      if (wsId) {
        setActiveWsId(wsId);
        loadNotifications(wsId);
      } else {
        setLoading(false);
      }
    });
  }, [loadNotifications]);

  const markAllRead = () => {
    const allIds = new Set(notifications.map((n) => n.id));
    setReadIds(allIds);
    setNotifications((prev) => prev.map((n) => ({ ...n, unread: false })));
  };

  const markSingleRead = (id: string) => {
    setReadIds((prev) => new Set([...prev, id]));
    setNotifications((prev) =>
      prev.map((n) => (n.id === id ? { ...n, unread: false } : n))
    );
  };

  const unreadCount = notifications.filter((n) => n.unread).length;

  return (
    <AppShell>
      <PageHeader
        title="Agent Notifications & Alerts"
        subtitle="Real-time alerts, plan approvals, security findings, and execution updates from active AI agents."
        actions={
          <div className="flex items-center gap-2">
            <Tooltip content="Refresh agent notification stream">
              <Button
                variant="outline"
                size="sm"
                className="text-xs h-8 hover:bg-slate-100 transition-colors"
                onClick={() => activeWsId && loadNotifications(activeWsId, true)}
                disabled={loading || refreshing}
              >
                <RotateCw className={`h-3.5 w-3.5 mr-1.5 text-slate-500 ${refreshing ? "animate-spin" : ""}`} />
                Refresh
              </Button>
            </Tooltip>
            {unreadCount > 0 && (
              <Button
                variant="outline"
                size="sm"
                onClick={markAllRead}
                className="text-xs h-8 hover:bg-slate-100 transition-colors"
              >
                Mark all as read
              </Button>
            )}
          </div>
        }
      />

      {loading ? (
        <div className="flex h-64 items-center justify-center">
          <Loader2 className="h-6 w-6 animate-spin text-blue-600" />
        </div>
      ) : notifications.length === 0 ? (
        <div className="flex flex-col items-center justify-center p-12 text-center rounded-xl border border-dashed border-slate-200 bg-white shadow-xs">
          <Bell className="h-10 w-10 text-slate-300 mb-3" />
          <h3 className="text-sm font-semibold text-slate-800">No Notifications</h3>
          <p className="text-xs text-slate-500 max-w-sm mt-1">
            All agent operations are running smoothly. New alerts and task events will appear here automatically.
          </p>
        </div>
      ) : (
        <div className="space-y-3">
          {notifications.map((item) => (
            <Card
              key={item.id}
              className={`transition-all hover:border-slate-300 hover:shadow-xs ${
                item.unread ? "border-blue-200 bg-blue-50/20" : "border-slate-200 bg-white"
              }`}
            >
              <CardContent className="p-4 flex items-start gap-3.5">
                <div className="mt-0.5 shrink-0">
                  {item.type === "success" && (
                    <CheckCircle2 className="h-4 w-4 text-emerald-600" />
                  )}
                  {item.type === "warning" && (
                    <AlertTriangle className="h-4 w-4 text-amber-500" />
                  )}
                  {item.type === "error" && (
                    <AlertTriangle className="h-4 w-4 text-rose-500" />
                  )}
                  {item.type === "info" && (
                    <Info className="h-4 w-4 text-blue-500" />
                  )}
                </div>

                <div className="flex-1 min-w-0 space-y-1">
                  <div className="flex items-center gap-2 flex-wrap">
                    <span className="font-semibold text-xs sm:text-sm text-slate-900">
                      {item.title}
                    </span>
                    <Badge variant="agent" className="text-[10px] capitalize">
                      {item.agent}
                    </Badge>
                    {item.unread && (
                      <span className="h-1.5 w-1.5 rounded-full bg-blue-600 shrink-0" />
                    )}
                  </div>
                  <p className="text-xs text-slate-600 leading-relaxed">
                    {item.message}
                  </p>
                  <p className="text-[11px] text-slate-400 font-mono pt-0.5">
                    {item.timestamp}
                  </p>
                </div>

                <div className="flex items-center gap-1.5 shrink-0">
                  {item.linkHref && (
                    <Link href={item.linkHref}>
                      <Tooltip content={`View ${item.agent} workspace`}>
                        <Button
                          variant="ghost"
                          size="sm"
                          className="h-7 px-2 text-xs text-slate-500 hover:text-slate-800"
                        >
                          View
                          <ExternalLink className="h-3 w-3 ml-1" />
                        </Button>
                      </Tooltip>
                    </Link>
                  )}
                  {item.unread && (
                    <Tooltip content="Mark as read">
                      <Button
                        variant="ghost"
                        size="sm"
                        className="h-7 px-2 text-xs text-slate-500 hover:text-slate-800"
                        onClick={() => markSingleRead(item.id)}
                      >
                        Dismiss
                      </Button>
                    </Tooltip>
                  )}
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      )}
    </AppShell>
  );
}
