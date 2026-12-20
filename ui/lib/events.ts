import { parseToolContent } from "./tool-content"
import type {
  FileInfo,
  PlanStep,
  SessionEvent,
  SessionStatus,
  StepStatus,
} from "./types"

/** 后端 SSE 事件的原始结构：event 为事件类型，data 为事件数据 */
export type RawAgentEvent = {
  event: string
  data: Record<string, unknown> | null
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value)
}

function asString(value: unknown): string {
  return typeof value === "string" ? value : ""
}

function asNumber(value: unknown): number {
  return typeof value === "number" && Number.isFinite(value) ? value : 0
}

/** 后端事件时间可能是秒级时间戳、毫秒时间戳或 ISO 字符串 */
export function eventTime(data: Record<string, unknown> | null): string {
  const value = data?.created_at
  if (typeof value === "number" && Number.isFinite(value)) {
    return new Date(value > 1e12 ? value : value * 1000).toISOString()
  }
  if (typeof value === "string" && value.trim()) {
    const numeric = Number(value)
    if (Number.isFinite(numeric) && numeric > 0) {
      return new Date(numeric > 1e12 ? numeric : numeric * 1000).toISOString()
    }
    const date = new Date(value)
    if (!Number.isNaN(date.getTime())) return date.toISOString()
  }
  return new Date().toISOString()
}

function eventId(
  data: Record<string, unknown> | null,
  fallback: string
): string {
  const id = asString(data?.event_id)
  return id || fallback
}

function toFileInfo(value: unknown): FileInfo | null {
  if (!isRecord(value)) return null
  return {
    id: asString(value.id),
    filename: asString(value.filename) || "未命名文件",
    filepath: asString(value.filepath),
    key: asString(value.key),
    extension: asString(value.extension),
    mime_type: asString(value.mime_type),
    size: asNumber(value.size),
  }
}

function toFileList(value: unknown): FileInfo[] {
  return Array.isArray(value)
    ? value.map(toFileInfo).filter((file): file is FileInfo => file !== null)
    : []
}

export function normalizeStepStatus(value: unknown): StepStatus {
  const status = asString(value)
  if (
    status === "pending" ||
    status === "running" ||
    status === "completed" ||
    status === "failed"
  ) {
    return status
  }
  if (status === "strat" || status === "started") return "running"
  return "pending"
}

function toPlanStep(value: unknown, fallbackId: string): PlanStep | null {
  if (!isRecord(value)) return null
  return {
    id: asString(value.id) || fallbackId,
    description: asString(value.description),
    status: normalizeStepStatus(value.status),
  }
}

function toPlanSteps(value: unknown, fallbackId: string): PlanStep[] {
  if (!Array.isArray(value)) return []
  return value
    .map((item, index) => toPlanStep(item, `${fallbackId}-${index}`))
    .filter((step): step is PlanStep => step !== null)
}

function toMessageRole(value: unknown): "user" | "assistant" | "system" {
  const role = asString(value)
  if (role === "user" || role === "system") return role
  return "assistant"
}

/**
 * 把后端 SSE 事件转换成前端时间线事件。
 * title 事件只用于更新会话标题，不进入时间线，因此返回 null。
 */
export function normalizeEvent(
  raw: RawAgentEvent,
  fallbackId: string
): SessionEvent | null {
  const data = raw.data ?? {}
  const createdAt = eventTime(data)
  const id = eventId(data, fallbackId)

  switch (raw.event) {
    case "message":
      return {
        kind: "message",
        id,
        createdAt,
        role: toMessageRole(data.role),
        content: asString(data.message),
        attachments: toFileList(data.attachments),
      }
    case "plan":
      return {
        kind: "plan",
        id,
        createdAt,
        steps: toPlanSteps(data.steps, id),
      }
    case "step": {
      const step = toPlanStep(data, id)
      return step ? { kind: "step", id, createdAt, step } : null
    }
    case "tool": {
      const name = asString(data.name)
      const content = data.content ?? null
      return {
        kind: "tool",
        id,
        createdAt,
        toolCallId: asString(data.tool_call_id),
        name,
        functionName: asString(data.function) || asString(data.funcion),
        status: asString(data.status) || "calling",
        args: isRecord(data.args) ? data.args : {},
        content,
        parsed: parseToolContent(name, content),
        startedAt: createdAt,
      }
    }
    case "error":
      return {
        kind: "error",
        id,
        createdAt,
        message: asString(data.error) || "Agent 执行出错",
      }
    case "wait":
      return { kind: "wait", id, createdAt }
    case "done":
      return { kind: "done", id, createdAt }
    default:
      return null
  }
}

/** 根据事件推断会话状态；返回 null 表示状态不变 */
export function statusFromEvent(
  raw: RawAgentEvent,
  event: SessionEvent | null
): SessionStatus | null {
  switch (raw.event) {
    case "wait":
      return "waiting"
    case "done":
    case "error":
      return "completed"
    case "message":
      return event?.kind === "message" && event.role === "assistant"
        ? "running"
        : null
    default:
      return null
  }
}

export function formatEventTime(iso: string): string {
  const date = new Date(iso)
  if (Number.isNaN(date.getTime())) return ""
  return date.toLocaleTimeString("zh-CN", {
    hour: "2-digit",
    minute: "2-digit",
    hour12: false,
  })
}
