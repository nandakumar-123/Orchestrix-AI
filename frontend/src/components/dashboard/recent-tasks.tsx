import * as React from "react";
import Link from "next/link";
import { Card, CardHeader, CardTitle, CardContent } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { TaskSummaryItem } from "@/lib/dashboard";
import {
  CheckSquare,
  ArrowUpRight,
  PlayCircle,
  CheckCircle2,
  AlertCircle,
  Clock,
  Terminal,
  Bot,
} from "lucide-react";

interface RecentTasksProps {
  tasks: TaskSummaryItem[];
}

export function RecentTasks({ tasks }: RecentTasksProps) {
  return (
    <Card className="border-slate-200/90 bg-white flex flex-col">
      <CardHeader className="pb-3 flex flex-row items-center justify-between border-b border-slate-100">
        <CardTitle className="text-sm font-semibold flex items-center gap-2">
          <CheckSquare className="h-4 w-4 text-blue-600" />
          Active Tasks & Queue
        </CardTitle>
        <div className="flex items-center gap-1">
          <Link href="/tasks">
            <Button variant="ghost" size="sm" className="h-7 text-xs text-slate-600 hover:text-slate-900">
              All Tasks
            </Button>
          </Link>
          <Link href="/devpilot">
            <Button variant="ghost" size="sm" className="h-7 text-xs text-blue-600 hover:text-blue-700">
              DevPilot Tasks
              <ArrowUpRight className="h-3 w-3 ml-1" />
            </Button>
          </Link>
        </div>
      </CardHeader>

      <CardContent className="p-0 flex-1">
        {tasks.length === 0 ? (
          <div className="p-8 text-center text-xs text-slate-500">
            No active or recent tasks found in this workspace.
          </div>
        ) : (
          <div className="divide-y divide-slate-100">
            {tasks.map((task) => {
              const normStatus = (task.status || "").toUpperCase();
              const isRunning =
                normStatus === "RUNNING" ||
                normStatus === "IN_PROGRESS" ||
                normStatus === "ANALYZING" ||
                normStatus === "PLANNING" ||
                normStatus === "GENERATING" ||
                normStatus === "VALIDATING" ||
                normStatus === "REVIEWING" ||
                normStatus === "APPLYING";
              const isAwaiting =
                normStatus === "AWAITING_APPROVAL" ||
                normStatus === "AWAITING_MODIFICATION_APPROVAL";
              const isCompleted = normStatus === "COMPLETED";
              const isFailed = normStatus === "FAILED" || normStatus === "CANCELLED";

              const targetHref = task.task_type === "devpilot" ? "/devpilot" : "/tasks";
              const isDisconnectedRepo = task.repository_name?.includes("(Disconnected)");

              const statusBorderClass = isRunning
                ? "hover:border-l-blue-500"
                : isAwaiting
                ? "hover:border-l-amber-500"
                : isCompleted
                ? "hover:border-l-emerald-500"
                : isFailed
                ? "hover:border-l-rose-500"
                : "hover:border-l-slate-400";

              const iconContainerClass = isRunning
                ? "bg-blue-50 text-blue-600 border-blue-100"
                : isAwaiting
                ? "bg-amber-50 text-amber-600 border-amber-100"
                : isCompleted
                ? "bg-emerald-50 text-emerald-600 border-emerald-100"
                : isFailed
                ? "bg-rose-50 text-rose-600 border-rose-100"
                : "bg-slate-50 text-slate-600 border-slate-200";

              const agentBadgeClass =
                task.task_type === "devpilot" || (task.assigned_agent || "").toLowerCase().includes("devpilot")
                  ? "bg-blue-50 text-blue-700 border-blue-200/80"
                  : "bg-indigo-50 text-indigo-700 border-indigo-200/80";

              return (
                <Link
                  key={task.id}
                  href={targetHref}
                  className={`group block p-3.5 sm:px-5 border-l-2 border-l-transparent ${statusBorderClass} hover:bg-slate-50/90 transition-all focus:outline-none focus:bg-slate-50`}
                >
                  <div className="flex items-center justify-between gap-3 text-xs">
                    <div className="flex items-start gap-3 min-w-0 flex-1">
                      <div
                        className={`mt-0.5 flex h-7 w-7 shrink-0 items-center justify-center rounded-md border ${iconContainerClass}`}
                      >
                        {task.task_type === "devpilot" ? (
                          <Terminal className="h-3.5 w-3.5" />
                        ) : (
                          <Bot className="h-3.5 w-3.5" />
                        )}
                      </div>

                      <div className="space-y-1 min-w-0 flex-1">
                        <div className="flex items-center gap-1.5">
                          <span className="font-mono text-[10px] text-slate-400 shrink-0">
                            #{task.id.slice(0, 6)}
                          </span>
                          <p className="font-medium text-slate-900 group-hover:text-blue-700 transition-colors truncate">
                            {task.title}
                          </p>
                          <ArrowUpRight className="h-3 w-3 text-slate-300 group-hover:text-blue-600 transition-colors shrink-0" />
                        </div>

                        <div className="flex flex-wrap items-center gap-1.5 text-[11px]">
                          <span
                            className={`inline-flex items-center px-1.5 py-0.5 rounded border text-[10px] font-semibold ${agentBadgeClass}`}
                          >
                            {task.assigned_agent || task.task_type}
                          </span>
                          {task.repository_name && (
                            <span
                              className={`font-mono text-[10px] px-1.5 py-0.5 rounded border truncate max-w-[150px] ${
                                isDisconnectedRepo
                                  ? "bg-amber-50/70 text-amber-700 border-amber-200/80"
                                  : "bg-slate-100 text-slate-700 border-slate-200/70"
                              }`}
                            >
                              {task.repository_name}
                            </span>
                          )}
                        </div>
                      </div>
                    </div>

                    <div className="flex flex-col items-end gap-1 shrink-0">
                      <Badge
                        variant={
                          isRunning
                            ? "default"
                            : isCompleted
                            ? "success"
                            : isFailed
                            ? "destructive"
                            : "secondary"
                        }
                        className={`capitalize text-[10px] px-1.5 py-0 flex items-center gap-1 ${
                          isAwaiting ? "bg-amber-50 text-amber-700 border-amber-200" : ""
                        }`}
                      >
                        {isRunning && <PlayCircle className="h-2.5 w-2.5 animate-pulse" />}
                        {isCompleted && <CheckCircle2 className="h-2.5 w-2.5" />}
                        {isFailed && <AlertCircle className="h-2.5 w-2.5" />}
                        {!isRunning && !isCompleted && !isFailed && <Clock className="h-2.5 w-2.5" />}
                        <span>{normStatus.toLowerCase().replace(/_/g, " ")}</span>
                      </Badge>
                      <span className="text-[10px] text-slate-400 hidden sm:inline">
                        {new Date(task.updated_at).toLocaleTimeString([], {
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
