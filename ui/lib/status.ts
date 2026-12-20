import type { SessionStatus } from "./types"

export const SESSION_STATUS_LABEL: Record<SessionStatus, string> = {
  pending: "等待中",
  running: "执行中",
  waiting: "等待执行",
  completed: "已完成",
}

export const SESSION_STATUS_STYLE: Record<SessionStatus, string> = {
  pending: "bg-amber-500/10 text-amber-700",
  running: "bg-sky-500/10 text-sky-700",
  waiting: "bg-amber-500/10 text-amber-700",
  completed: "bg-emerald-500/10 text-emerald-700",
}

export const SESSION_STATUS_DOT: Record<SessionStatus, string> = {
  pending: "bg-amber-400",
  running: "bg-sky-500 animate-pulse",
  waiting: "bg-amber-400",
  completed: "bg-emerald-500",
}

export function normalizeSessionStatus(value: unknown): SessionStatus {
  if (
    value === "pending" ||
    value === "running" ||
    value === "waiting" ||
    value === "completed"
  ) {
    return value
  }
  return "pending"
}
