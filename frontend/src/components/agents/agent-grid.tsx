"use client";

import * as React from "react";
import Link from "next/link";
import { Card, CardHeader, CardTitle, CardDescription, CardContent } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { AgentInfo } from "@/types";
import { AgentMeshItem, AgentExecutionSummary } from "@/lib/agents";
import { DynamicIcon } from "@/components/shared/icons";
import { ArrowUpRight, Activity, History, ChevronDown, ChevronUp, Clock } from "lucide-react";

export type AgentGridItem = AgentMeshItem | AgentInfo;

interface AgentGridProps {
  agents: AgentGridItem[];
  showDetailsLink?: boolean;
}

function isAgentMeshItem(item: AgentGridItem): item is AgentMeshItem {
  return "active_executions" in item || "route" in item;
}

export function AgentGrid({ agents, showDetailsLink = true }: AgentGridProps) {
  const [expandedAgentId, setExpandedAgentId] = React.useState<string | null>(null);

  const toggleHistory = (agentId: string) => {
    setExpandedAgentId((prev) => (prev === agentId ? null : agentId));
  };

  return (
    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
      {agents.map((agent) => {
        const isMesh = isAgentMeshItem(agent);
        const statusUpper = (agent.status || "IDLE").toUpperCase();

        const isRunning = statusUpper === "RUNNING" || statusUpper === "BUSY";
        const isAvailable = statusUpper === "AVAILABLE" || statusUpper === "OPERATIONAL";
        const isError = statusUpper === "ERROR";

        const iconName = isMesh ? agent.icon_name : agent.iconName;
        const currentTask = isMesh ? agent.current_task : agent.currentTask;
        const completedTasks = isMesh ? agent.completed_executions : agent.completedTasks;
        const totalExecutions = isMesh ? agent.total_executions : agent.completedTasks;
        const recentHistory: AgentExecutionSummary[] = isMesh ? agent.recent_history || [] : [];
        const isExpanded = expandedAgentId === agent.id;
        const targetRoute = isMesh ? agent.route : `/agents?agent=${agent.id}`;

        return (
          <Card
            key={agent.id}
            data-testid={`agent-card-${agent.id}`}
            className="flex flex-col justify-between border-slate-200/90 bg-white hover:border-slate-300 transition-all shadow-xs"
          >
            <div>
              <CardHeader className="pb-3">
                <div className="flex items-start justify-between gap-2">
                  <div className="flex items-center gap-2.5">
                    <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-blue-50 text-blue-600 border border-blue-100">
                      <DynamicIcon name={iconName} className="h-5 w-5" />
                    </div>
                    <div>
                      <CardTitle className="text-sm font-semibold text-slate-900">
                        {agent.name}
                      </CardTitle>
                      <span className="text-[11px] text-slate-500 font-mono">
                        {agent.role}
                      </span>
                    </div>
                  </div>

                  <Badge
                    variant={isRunning ? "default" : isAvailable ? "success" : isError ? "destructive" : "secondary"}
                    dotColor={
                      isRunning
                        ? "bg-blue-500 animate-pulse"
                        : isAvailable
                        ? "bg-emerald-500"
                        : isError
                        ? "bg-rose-500"
                        : "bg-slate-400"
                    }
                    className="capitalize text-[11px]"
                  >
                    {agent.status}
                  </Badge>
                </div>

                <CardDescription className="mt-2 text-xs leading-relaxed text-slate-600 line-clamp-2">
                  {agent.purpose}
                </CardDescription>
              </CardHeader>

              <CardContent className="space-y-3 pt-0">
                {/* Current Activity Box */}
                <div className="p-2.5 rounded-lg bg-slate-50 border border-slate-200/70 text-xs">
                  <div className="flex items-center gap-1.5 text-[11px] font-medium text-slate-500 mb-1">
                    <Activity className={`h-3 w-3 ${isRunning ? "text-blue-600 animate-pulse" : "text-slate-400"}`} />
                    <span>Current Activity</span>
                  </div>
                  <p className="text-slate-800 font-mono text-[11px] truncate">
                    {currentTask || "Idle / Ready for assignment"}
                  </p>
                </div>

                {/* Capabilities Pills */}
                <div className="flex flex-wrap gap-1">
                  {agent.capabilities.slice(0, 3).map((cap) => (
                    <span
                      key={cap}
                      className="inline-flex items-center rounded bg-slate-100 px-1.5 py-0.5 text-[10px] text-slate-600 font-medium"
                    >
                      {cap}
                    </span>
                  ))}
                  {agent.capabilities.length > 3 && (
                    <span className="inline-flex items-center rounded bg-slate-100 px-1.5 py-0.5 text-[10px] text-slate-400 font-medium">
                      +{agent.capabilities.length - 3}
                    </span>
                  )}
                </div>

                {/* Specialist Telemetry Metrics */}
                {isMesh && agent.metrics && (
                  <div className="grid grid-cols-2 gap-2 p-2 rounded-md bg-slate-50/70 border border-slate-100 text-[11px] font-mono">
                    <div>
                      <span className="text-slate-400 block text-[10px]">Active</span>
                      <span className="font-semibold text-slate-800">{agent.active_executions}</span>
                    </div>
                    <div>
                      <span className="text-slate-400 block text-[10px]">Completed</span>
                      <span className="font-semibold text-slate-800">{completedTasks}</span>
                    </div>
                  </div>
                )}

                {/* Expandable Recent Execution History */}
                {isMesh && recentHistory.length > 0 && isExpanded && (
                  <div className="mt-2 space-y-1.5 rounded-lg border border-slate-200 bg-slate-50/50 p-2.5 text-xs animate-in fade-in duration-200">
                    <div className="flex items-center justify-between pb-1 border-b border-slate-200/80">
                      <span className="font-medium text-slate-700 text-[11px] flex items-center gap-1">
                        <History className="h-3 w-3 text-slate-500" />
                        Recent Executions ({recentHistory.length})
                      </span>
                    </div>
                    <div className="space-y-1.5 max-h-48 overflow-y-auto pt-1">
                      {recentHistory.map((item) => (
                        <div
                          key={item.id}
                          className="rounded bg-white border border-slate-200/80 p-1.5 text-[11px]"
                        >
                          <div className="flex items-center justify-between gap-1">
                            <span className="font-medium text-slate-800 truncate" title={item.title}>
                              {item.title}
                            </span>
                            <Badge
                              variant={
                                item.status.toUpperCase() === "COMPLETED" || item.status.toUpperCase() === "PASSED" || item.status.toUpperCase() === "VERIFIED"
                                  ? "success"
                                  : item.status.toUpperCase() === "RUNNING" || item.status.toUpperCase() === "IN_PROGRESS"
                                  ? "default"
                                  : "secondary"
                              }
                              className="text-[9px] px-1 py-0 uppercase"
                            >
                              {item.status}
                            </Badge>
                          </div>
                          {item.details && (
                            <p className="text-[10px] text-slate-500 font-mono mt-0.5 truncate">
                              {item.details}
                            </p>
                          )}
                          {item.created_at && (
                            <div className="flex items-center gap-1 text-[9px] text-slate-400 mt-0.5">
                              <Clock className="h-2.5 w-2.5" />
                              <span>{new Date(item.created_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}</span>
                            </div>
                          )}
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </CardContent>
            </div>

            <CardContent className="pt-0 pb-3">
              {/* Footer details & Action */}
              <div className="flex items-center justify-between pt-2 border-t border-slate-100 text-xs text-slate-500">
                <div className="flex items-center gap-2">
                  <span>
                    {agent.id === "devmemory"
                      ? `${totalExecutions} memories indexed`
                      : `${totalExecutions} total tasks`}
                  </span>
                  {isMesh && recentHistory.length > 0 && (
                    <Button
                      variant="ghost"
                      size="sm"
                      onClick={() => toggleHistory(agent.id)}
                      className="h-6 px-1.5 text-[10px] text-slate-500 hover:text-slate-800"
                    >
                      {isExpanded ? (
                        <>
                          Hide History <ChevronUp className="h-2.5 w-2.5 ml-0.5" />
                        </>
                      ) : (
                        <>
                          History <ChevronDown className="h-2.5 w-2.5 ml-0.5" />
                        </>
                      )}
                    </Button>
                  )}
                </div>

                {showDetailsLink ? (
                  <Link href={targetRoute}>
                    <Button variant="ghost" size="sm" className="h-7 px-2 text-xs text-blue-600 hover:text-blue-700">
                      Open Agent
                      <ArrowUpRight className="h-3 w-3 ml-1" />
                    </Button>
                  </Link>
                ) : (
                  <span className="text-[11px] text-slate-400">
                    {isMesh ? (agent.last_execution_time ? new Date(agent.last_execution_time).toLocaleDateString() : "Never") : agent.lastActive}
                  </span>
                )}
              </div>
            </CardContent>
          </Card>
        );
      })}
    </div>
  );
}
