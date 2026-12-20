export type ApiResponse<T> = {
  code: number
  msg: string
  data: T | null
}

export type FileInfo = {
  id: string
  filename: string
  filepath: string
  key: string
  extension: string
  mime_type: string
  size: number
}

export type LLMConfig = {
  base_url: string
  api_key: string
  model_name: string
  temperature: number
  max_tokens: number
}

export type AgentConfig = {
  max_iteration: number
  max_retries: number
  max_search_results: number
}

export type MCPTransport = "stdio" | "sse" | "streamable_http"

export type MCPServer = {
  name: string
  enabled: boolean
  transport: MCPTransport
  tools: string[]
}

export type A2AServer = {
  id: string
  server_name: string
  description: string
  input_mode: string[]
  output_mode: string[]
  streaming: boolean
  push_notifications: boolean
  enabled: boolean
}

export type HealthStatus = {
  servies: string
  status: string
  details: string
}

export type StatusReport = {
  ok: boolean
  message: string
  items: HealthStatus[]
}

/* ------------------------------ 工具结果内容 ------------------------------ */

/** search 工具返回的单条结果 */
export type SearchToolResultItem = {
  url: string
  title: string
  snippet: string
}

/** shell 会话中的一条命令记录 */
export type ConsoleRecord = {
  ps1: string
  command: string
  output: string
}

/**
 * tool 事件按工具类型携带的结构化内容（后端 ToolContent 联合类型）。
 * 调用中（calling）时为 null。
 */
export type ToolContent =
  | { kind: "browser"; screenshot: string }
  | { kind: "search"; results: SearchToolResultItem[] }
  | { kind: "shell"; console: ConsoleRecord[] | null }
  | { kind: "file"; content: string }
  | { kind: "raw"; value: unknown }

/** POST /sessions/{id}/shell 的返回 */
export type ShellOutput = {
  shellSessionId: string
  output: string
  console: ConsoleRecord[]
}

export type StepResult = {
  success: boolean
  result: string
  attachments: string[]
}

/* -------------------------------- 会话 -------------------------------- */

export type SessionStatus = "pending" | "running" | "waiting" | "completed"

/** GET /sessions 返回的会话概要 */
export type SessionSummary = {
  id: string
  title: string
  latestMessage: string
  updatedAt: string
  status: SessionStatus
  unreadCount: number
}

export type ChatMessage = {
  id: string
  role: "user" | "assistant" | "system"
  content: string
  createdAt: string
  attachments?: FileInfo[]
}

export type StepStatus = "pending" | "running" | "completed" | "failed"

export type PlanStep = {
  id: string
  description: string
  status: StepStatus
}

export type ToolCallStatus = "calling" | "called" | string

export type MessageEvent = {
  kind: "message"
  id: string
  createdAt: string
  role: "user" | "assistant" | "system"
  content: string
  attachments: FileInfo[]
}

export type PlanEvent = {
  kind: "plan"
  id: string
  createdAt: string
  steps: PlanStep[]
}

export type StepEvent = {
  kind: "step"
  id: string
  createdAt: string
  step: PlanStep
}

export type ToolEvent = {
  kind: "tool"
  id: string
  createdAt: string
  toolCallId: string
  name: string
  functionName: string
  status: ToolCallStatus
  args: Record<string, unknown>
  /** 原始内容，保持后端下发形态 */
  content: unknown
  /** 按 name 归一化后的内容，便于渲染；无法识别时为 raw */
  parsed: ToolContent | null
  /** calling 事件的时间，用于合并后保留“开始调用”的时刻 */
  startedAt: string
}

export type ErrorEvent = {
  kind: "error"
  id: string
  createdAt: string
  message: string
}

export type WaitEvent = {
  kind: "wait"
  id: string
  createdAt: string
}

export type DoneEvent = {
  kind: "done"
  id: string
  createdAt: string
}

export type SessionEvent =
  | MessageEvent
  | PlanEvent
  | StepEvent
  | ToolEvent
  | ErrorEvent
  | WaitEvent
  | DoneEvent

/** 后端 /sessions/{id} 返回的会话详情 */
export type SessionDetail = {
  id: string
  title: string
  status: SessionStatus
  events: SessionEvent[]
  loaded: boolean
  error?: string
}
