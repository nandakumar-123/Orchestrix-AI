import * as React from "react";
import Link from "next/link";
import { Card, CardHeader, CardTitle, CardContent } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { ActivityEventItem } from "@/lib/dashboard";
import {
  Clock,
  CheckCircle2,
  AlertCircle,
  RefreshCw,
  Activity,
  ArrowUpRight,
  Terminal,
  ShieldAlert,
  Cpu,
  Sparkles,
  Workflow,
  FolderGit2,
} from "lucide-react";

interface ActivityTimelineProps {
  activities: ActivityEventItem[];
}

interface ActivityTheme {
  href: string;
  badgeClass: string;
  iconBgClass: string;
  hoverBorderClass: string;
  icon: React.ElementType;
}

function getActivityTheme(eventType: string, agent?: string | null): ActivityTheme {
  const key = (eventType || "").toLowerCase();
  const agentKey = (agent || "").toLowerCase();

  if (key === "devpilot_task" || agentKey.includes("devpilot")) {
    return {
      href: "/devpilot",
      badgeClass: "bg-blue-50 text-blue-700 border-blue-200/80",
      iconBgClass: "bg-blue-50 text-blue-600 border-blue-100",
      hoverBorderClass: "hover:border-l-blue-500",
      icon: Terminal,
    };
  }
  if (key === "impact_assessment" || agentKey.includes("impact")) {
    return {
      href: "/impact",
      badgeClass: "bg-cyan-50 text-cyan-700 border-cyan-200/80",
      iconBgClass: "bg-cyan-50 text-cyan-600 border-cyan-100",
      hoverBorderClass: "hover:border-l-cyan-500",
      icon: Cpu,
    };
  }
  if (key === "test_execution" || agentKey.includes("testpilot")) {
    return {
      href: "/testing",
      badgeClass: "bg-teal-50 text-teal-700 border-teal-200/80",
      iconBgClass: "bg-teal-50 text-teal-600 border-teal-100",
      hoverBorderClass: "hover:border-l-teal-500",
      icon: Sparkles,
    };
  }
  if (key === "security_scan" || agentKey.includes("secureflow")) {
    return {
      href: "/security",
      badgeClass: "bg-amber-50 text-amber-700 border-amber-200/80",
      iconBgClass: "bg-amber-50 text-amber-600 border-amber-100",
      hoverBorderClass: "hover:border-l-amber-500",
      icon: ShieldAlert,
    };
  }
  if (key === "workflow_execution" || agentKey.includes("flowforge")) {
    return {
      href: "/executions",
      badgeClass: "bg-indigo-50 text-indigo-700 border-indigo-200/80",
      iconBgClass: "bg-indigo-50 text-indigo-600 border-indigo-100",
      hoverBorderClass: "hover:border-l-indigo-500",
      icon: Workflow,
    };
  }
  if (key === "repo_index" || agentKey.includes("repository")) {
    return {
      href: "/repositories",
      badgeClass: "bg-emerald-50 text-emerald-700 border-emerald-200/80",
      iconBgClass: "bg-emerald-50 text-emerald-600 border-emerald-100",
      hoverBorderClass: "hover:border-l-emerald-500",
      icon: FolderGit2,
    };
  }

  return {
    href: "/executions",
    badgeClass: "bg-slate-100 text-slate-700 border-slate-200",
    iconBgClass: "bg-slate-50 text-slate-600 border-slate-200",
    hoverBorderClass: "hover:border-l-slate-400",
    icon: Activity,
  };
}

export function ActivityTimeline({ activities }: ActivityTimelineProps) {
  return (
    <Card className="border-slate-200/90 bg-white flex flex-col">
      <CardHeader className="pb-3 flex flex-row items-center justify-between border-b border-slate-100">
        <CardTitle className="text-sm font-semibold flex items-center gap-2">
          <Clock className="h-4 w-4 text-blue-600" />
          Recent Engineering Activity
        </CardTitle>
        <Link href="/executions">
          <Button variant="ghost" size="sm" className="h-7 text-xs text-blue-600 hover:text-blue-700">
            Audit Stream
            <ArrowUpRight className="h-3 w-3 ml-1" />
          </Button>
        </Link>
      </CardHeader>

      <CardContent className="p-0 flex-1">
        {activities.length === 0 ? (
          <div className="p-8 text-center text-xs text-slate-500">
            No recent activity recorded in this workspace.
          </div>
        ) : (
          <div className="divide-y divide-slate-100">
            {activities.map((item) => {
              const normStatus = (item.status || "").toUpperCase();
              const isCompleted =
                normStatus === "COMPLETED" ||
                normStatus === "PASSED" ||
                normStatus === "ACTIVE" ||
                normStatus === "PARTIALLY_COMPLETED";
              const isInProgress =
                normStatus === "RUNNING" ||
                normStatus === "INDEXING" ||
                normStatus === "PENDING" ||
                normStatus === "ANALYZING" ||
                normStatus === "PLANNING";
              const isFailed = normStatus === "FAILED" || normStatus === "ERROR";

              const theme = getActivityTheme(item.event_type, item.agent);
              const AgentIcon = theme.icon;
              const isDisconnectedRepo = item.repository_name?.includes("(Disconnected)");

              return (
                <Link
                  key={item.id}
                  href={theme.href}
                  className={`group block p-3.5 sm:px-5 border-l-2 border-l-transparent ${theme.hoverBorderClass} hover:bg-slate-50/90 transition-all focus:outline-none focus:bg-slate-50`}
                >
                  <div className="flex items-start justify-between gap-3 text-xs">
                    <div className="flex items-start gap-3 min-w-0 flex-1">
                      <div
                        className={`mt-0.5 flex h-7 w-7 shrink-0 items-center justify-center rounded-md border ${theme.iconBgClass}`}
                      >
                        <AgentIcon className="h-3.5 w-3.5" />
                      </div>

                      <div className="space-y-1 min-w-0 flex-1">
                        <div className="flex items-center gap-1.5">
                          <p className="font-medium text-slate-900 group-hover:text-blue-700 transition-colors truncate">
                            {item.title}
                          </p>
                          <ArrowUpRight className="h-3 w-3 text-slate-300 group-hover:text-blue-600 transition-colors shrink-0" />
                        </div>

                        {item.description && (
                          <p className="text-slate-500 text-[11px] leading-relaxed truncate max-w-xl">
                            {item.description}
                          </p>
                        )}

                        <div className="flex flex-wrap items-center gap-1.5 pt-0.5 text-[11px]">
                          {item.agent && (
                            <span
                              className={`inline-flex items-center px-1.5 py-0.5 rounded border text-[10px] font-semibold ${theme.badgeClass}`}
                            >
                              {item.agent}
                            </span>
                          )}
                          {item.repository_name && (
                            <span
                              className={`font-mono text-[10px] px-1.5 py-0.5 rounded border truncate max-w-[160px] ${
                                isDisconnectedRepo
                                  ? "bg-amber-50/70 text-amber-700 border-amber-200/80"
                                  : "bg-slate-100 text-slate-700 border-slate-200/70"
                              }`}
                            >
                              {item.repository_name}
                            </span>
                          )}
                        </div>
                      </div>
                    </div>

                    <div className="flex flex-col items-end gap-1 shrink-0">
                      <Badge
                        variant={
                          isInProgress
                            ? "default"
                            : isCompleted
                            ? "success"
                            : isFailed
                            ? "destructive"
                            : "secondary"
                        }
                        className="capitalize text-[10px] px-1.5 py-0 flex items-center gap-1"
                      >
                        {isCompleted && <CheckCircle2 className="h-2.5 w-2.5" />}
                        {isInProgress && <RefreshCw className="h-2.5 w-2.5 animate-spin" />}
                        {isFailed && <AlertCircle className="h-2.5 w-2.5" />}
                        <span>{normStatus.toLowerCase().replace(/_/g, " ")}</span>
                      </Badge>
                      <span className="text-[10px] text-slate-400 whitespace-nowrap">
                        {new Date(item.created_at).toLocaleTimeString([], {
                          hour: "2-digit",
                          minute: "2-digit",
                        })}
                      </span>
                    </div>
                  </div>
                </Link>
              );
            })}
          </div>
        )}
      </CardContent>
    </Card>
  );
}
