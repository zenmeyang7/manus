import { normalizeEvent, type RawAgentEvent } from "./events"
import { normalizeSessionStatus } from "./status"
import { reduceTimeline } from "./timeline"
import { toConsoleRecords } from "./tool-content"
import type {
  A2AServer,
  AgentConfig,
  FileInfo,
  HealthStatus,
  LLMConfig,
  MCPServer,
  MCPTransport,
  SessionDetail,
  SessionEvent,
  SessionSummary,
  ShellOutput,
  StatusReport,
} from "./types"

const DEFAULT_BASE = "http://localhost:8000/api"

export const API_BASE = (
  process.env.NEXT_PUBLIC_API_BASE_URL || DEFAULT_BASE
).replace(/\/+$/, "")

export class ApiError extends Error {
  readonly code: number

  constructor(message: string, code = 0) {
    super(message)
    this.name = "ApiError"
    this.code = code
  }
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value)
}

async function parseBody(res: Response): Promise<unknown> {
  const text = await res.text()
  if (!text) return null
  try {
    return JSON.parse(text)
  } catch {
    return text
  }
}

function messageFrom(payload: unknown, fallback: string): string {
  if (
    isRecord(payload) &&
    typeof payload.msg === "string" &&
    payload.msg.trim().length > 0
  ) {
    return payload.msg
  }
  return fallback
}

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers)
  headers.set("Accept", "application/json")
  if (
    init.body &&
    !(init.body instanceof FormData) &&
    !headers.has("Content-Type")
  ) {
    headers.set("Content-Type", "application/json")
  }

  let res: Response
  try {
    res = await fetch(`${API_BASE}${path}`, { ...init, headers })
  } catch {
    throw new ApiError("无法连接到 API 服务，请确认后端已启动")
  }

  const payload = await parseBody(res)

  if (!res.ok) {
    throw new ApiError(messageFrom(payload, `请求失败 (${res.status})`), res.status)
  }

  if (
    isRecord(payload) &&
    typeof payload.code === "number" &&
    typeof payload.msg === "string"
  ) {
    if (payload.code >= 400) {
      throw new ApiError(payload.msg || "请求失败", payload.code)
    }
    return (payload.data ?? null) as T
  }

  return payload as T
}

function firstArray(value: unknown, keys: string[]): unknown[] {
  if (isRecord(value)) {
    for (const key of keys) {
      if (Array.isArray(value[key])) return value[key]
    }
    return []
  }
  return Array.isArray(value) ? value : []
}

/* ---------------------------------- 状态 ---------------------------------- */

export async function getStatus(): Promise<StatusReport> {
  try {
    const res = await fetch(`${API_BASE}/status`, {
      headers: { Accept: "application/json" },
      cache: "no-store",
    })
    const payload = await parseBody(res)

    if (!res.ok) {
      return {
        ok: false,
        message: messageFrom(payload, `请求失败 (${res.status})`),
        items: [],
      }
    }

    if (isRecord(payload) && typeof payload.code === "number") {
      const items = Array.isArray(payload.data)
        ? (payload.data as HealthStatus[])
        : []
      return {
        ok: payload.code < 400,
        message: typeof payload.msg === "string" ? payload.msg : "",
        items,
      }
    }

    return {
      ok: true,
      message: "",
      items: Array.isArray(payload) ? (payload as HealthStatus[]) : [],
    }
  } catch {
    return {
      ok: false,
      message: "无法连接到 API 服务，请确认后端已启动",
      items: [],
    }
  }
}

/* -------------------------------- 模型配置 -------------------------------- */

export function getLlmConfig() {
  return request<LLMConfig>("/api_config/llm")
}

export function updateLlmConfig(config: LLMConfig) {
  return request<LLMConfig>("/api_config/llm", {
    method: "POST",
    body: JSON.stringify(config),
  })
}

/* ------------------------------- Agent 配置 ------------------------------- */

export function getAgentConfig() {
  return request<AgentConfig>("/api_config/agent")
}

export function updateAgentConfig(config: AgentConfig) {
  return request<AgentConfig>("/api_config/agent", {
    method: "POST",
    body: JSON.stringify(config),
  })
}

/* -------------------------------- MCP 工具 -------------------------------- */

type RawMcpServer = {
  server_name?: string
  server_nmae?: string
  enabled?: boolean
  transport?: MCPTransport
  tools?: unknown
}

export async function getMcpServers(): Promise<MCPServer[]> {
  const data = await request<unknown>("/api_config/mcp_servers")
  return firstArray(data, ["mcp_servers"]).map((raw) => {
    const item = raw as RawMcpServer
    return {
      name: item.server_name || item.server_nmae || "未命名服务",
      enabled: item.enabled !== false,
      transport: item.transport ?? "streamable_http",
      tools: Array.isArray(item.tools)
        ? item.tools.filter((tool): tool is string => typeof tool === "string")
        : [],
    }
  })
}

export type McpServerInput = {
  name: string
  transport: MCPTransport
  url?: string
  command?: string
  args?: string[]
}

export function createMcpServer(input: McpServerInput) {
  const config =
    input.transport === "stdio"
      ? { transport: input.transport, enabled: true, command: input.command, args: input.args }
      : { transport: input.transport, enabled: true, url: input.url }

  return request<unknown>("/api_config/mcp_servers", {
    method: "POST",
    body: JSON.stringify({ mcpServers: { [input.name]: config } }),
  })
}

export function deleteMcpServer(name: string) {
  return request<unknown>(
    `/api_config/mcp_servers/${encodeURIComponent(name)}/delete`,
    { method: "POST" }
  )
}

export function setMcpServerEnabled(name: string, enabled: boolean) {
  return request<unknown>(
    `/api_config/mcp_servers/${encodeURIComponent(name)}/enable`,
    { method: "POST", body: JSON.stringify(enabled) }
  )
}

/* --------------------------------- A2A ---------------------------------- */

type RawA2AServer = {
  id?: string
  server_name?: string
  description?: string
  input_mode?: unknown
  output_mode?: unknown
  streaming?: boolean
  push_notifications?: boolean
  enabled?: boolean
}

function stringList(value: unknown): string[] {
  return Array.isArray(value)
    ? value.filter((item): item is string => typeof item === "string")
    : []
}

export async function getA2AServers(): Promise<A2AServer[]> {
  const data = await request<unknown>("/api_config/a2a-servers")
  return firstArray(data, ["a2a_servers"]).map((raw) => {
    const item = raw as RawA2AServer
    return {
      id: item.id ?? "",
      server_name: item.server_name || "未命名 Agent",
      description: item.description ?? "",
      input_mode: stringList(item.input_mode),
      output_mode: stringList(item.output_mode),
      streaming: item.streaming === true,
      push_notifications: item.push_notifications === true,
      enabled: item.enabled !== false,
    }
  })
}

export function createA2AServer(baseUrl: string) {
  return request<unknown>("/api_config/a2a-servers-add", {
    method: "POST",
    body: JSON.stringify({ base_url: baseUrl }),
  })
}

export function deleteA2AServer(id: string) {
  return request<unknown>(
    `/api_config/a2a-servers/${encodeURIComponent(id)}/delete`,
    { method: "POST" }
  )
}

export function setA2AServerEnabled(id: string, enabled: boolean) {
  return request<unknown>(
    `/api_config/a2a-servers/${encodeURIComponent(id)}/enabled`,
    { method: "POST", body: JSON.stringify(enabled) }
  )
}

/* --------------------------------- 文件 ---------------------------------- */

export function uploadFile(file: File) {
  const form = new FormData()
  form.append("file", file)
  // 当前后端 upload_file 的第一个参数为 self，需要携带该查询参数。
  return request<FileInfo>("/files?self=", { method: "POST", body: form })
}

export function fileDownloadUrl(fileId: string) {
  // 注意：后端 file_routes.py 中下载接口的路径就是 /files/{file_id}/delete。
  return `${API_BASE}/files/${encodeURIComponent(fileId)}/delete`
}

export async function getFileInfo(fileId: string): Promise<FileInfo> {
  const data = await request<unknown>(
    `/files/${encodeURIComponent(fileId)}`,
    { method: "POST" }
  )
  return toFileInfo(data)
}

/* --------------------------------- 会话 ---------------------------------- */

function text(value: unknown): string {
  return typeof value === "string" ? value : ""
}

function dateText(value: unknown): string {
  if (typeof value === "string" && value.trim()) {
    const date = new Date(value)
    if (!Number.isNaN(date.getTime())) return date.toISOString()
  }
  if (typeof value === "number" && Number.isFinite(value)) {
    return new Date(value > 1e12 ? value : value * 1000).toISOString()
  }
  return new Date().toISOString()
}

function toFileInfo(value: unknown): FileInfo {
  const item = isRecord(value) ? value : {}
  return {
    id: text(item.id),
    filename: text(item.filename) || "未命名文件",
    filepath: text(item.filepath),
    key: text(item.key),
    extension: text(item.extension),
    mime_type: text(item.mime_type),
    size: typeof item.size === "number" ? item.size : 0,
  }
}

function toSessionSummary(raw: unknown): SessionSummary | null {
  if (!isRecord(raw)) return null
  const id = text(raw.session_id) || text(raw.id)
  if (!id) return null
  const latest = text(raw.latest_message) || text(raw.latestMessage)
  return {
    id,
    title: text(raw.title) || "新对话",
    latestMessage: latest,
    updatedAt: dateText(raw.latest_message_at ?? raw.updated_at),
    status: normalizeSessionStatus(raw.status),
    unreadCount:
      typeof raw.unread_message_count === "number"
        ? raw.unread_message_count
        : 0,
  }
}

/** 获取所有任务会话概要 */
export async function listSessions(): Promise<SessionSummary[]> {
  const data = await request<unknown>("/sessions")
  return sessionsFromPayload(data)
}

export function sessionsFromPayload(data: unknown): SessionSummary[] {
  return firstArray(data, ["sessions"])
    .map(toSessionSummary)
    .filter((session): session is SessionSummary => session !== null)
}

/** 创建一个空白会话，返回会话 id */
export async function createSession(): Promise<string> {
  const data = await request<unknown>("/sessions", { method: "POST" })
  const id = isRecord(data) ? text(data.session_id) : ""
  if (!id) throw new ApiError("创建会话失败：响应中缺少会话 ID")
  return id
}

/** 获取会话详情（包含历史事件） */
export async function getSessionDetail(
  sessionId: string
): Promise<SessionDetail> {
  const data = await request<unknown>(
    `/sessions/${encodeURIComponent(sessionId)}`
  )
  if (!isRecord(data)) throw new ApiError("会话数据格式异常")

  const id = text(data.session_id) || sessionId
  let events: SessionEvent[] = []
  const rawEvents = Array.isArray(data.events) ? data.events : []

  // 历史事件里 calling / called 是分开存储的，这里合并成单张工具卡片
  rawEvents.forEach((raw, index) => {
    if (!isRecord(raw)) return
    const event = normalizeEvent(
      {
        event: text(raw.event) || "message",
        data: isRecord(raw.data) ? raw.data : null,
      },
      `detail-${id}-${index}`
    )
    if (event) events = reduceTimeline(events, event)
  })

  return {
    id,
    title: text(data.title) || "新对话",
    status: normalizeSessionStatus(data.status),
    events,
    loaded: true,
  }
}

export function deleteSession(sessionId: string) {
  return request<unknown>(
    `/sessions/${encodeURIComponent(sessionId)}/delet-session`,
    { method: "POST" }
  )
}

export function clearUnreadMessageCount(sessionId: string) {
  return request<unknown>(
    `/sessions/${encodeURIComponent(sessionId)}/clear-unread-message-count`,
    { method: "POST" }
  )
}

export function stopSession(sessionId: string) {
  return request<unknown>(
    `/sessions/${encodeURIComponent(sessionId)}/stop`,
    { method: "POST" }
  )
}

/** 获取会话产生的文件列表 */
export async function getSessionFiles(sessionId: string): Promise<FileInfo[]> {
  const data = await request<unknown>(
    `/sessions/${encodeURIComponent(sessionId)}/files`
  )
  return firstArray(data, ["files"]).map(toFileInfo)
}

/** 读取会话沙箱中的文件内容 */
export function readSessionFile(sessionId: string, filepath: string) {
  return request<{ filepath: string; content: string }>(
    `/sessions/${encodeURIComponent(sessionId)}/file`,
    {
      method: "POST",
      body: JSON.stringify({ filepath }),
    }
  )
}

/**
 * 读取会话沙箱中某个 shell 会话的输出（POST /sessions/{id}/shell）。
 *
 * 后端响应模型把字段拼写成了 console_recorad，这里同时兼容
 * console_recorad / console_records 两种写法。
 */
export async function readSessionShellOutput(
  sessionId: string,
  shellSessionId: string
): Promise<ShellOutput> {
  const data = await request<unknown>(
    `/sessions/${encodeURIComponent(sessionId)}/shell`,
    {
      method: "POST",
      body: JSON.stringify({ shell_session_id: shellSessionId }),
    }
  )
  const item = isRecord(data) ? data : {}
  return {
    shellSessionId: text(item.shell_session_id) || shellSessionId,
    output: text(item.output),
    console: toConsoleRecords(
      item.console_recorad ?? item.console_records ?? item.console
    ),
  }
}

/** 会话实时画面（VNC）的 WebSocket 地址：GET 不会被用到，协议需由 http 换成 ws */
export function sessionVncUrl(sessionId: string): string {
  const base = API_BASE.replace(/^http/i, "ws")
  return `${base}/sessions/${encodeURIComponent(sessionId)}/vnc`
}

/* ------------------------------- 会话事件流 ------------------------------- */

export type StreamChatInput = {
  message?: string
  attachments?: string[]
  eventId?: string
  timestamp?: string
}

/** 返回 false 表示当前事件是终止事件，客户端可以停止读取事件流 */
export type ChatEventHandler = (event: RawAgentEvent) => boolean | void

function isAbortError(error: unknown): boolean {
  return (
    (error instanceof DOMException && error.name === "AbortError") ||
    (error instanceof Error && error.name === "AbortError")
  )
}

export { isAbortError }

function parseSseBlock(block: string): RawAgentEvent | null {
  let event = "message"
  const dataLines: string[] = []

  for (const line of block.split("\n")) {
    if (!line || line.startsWith(":")) continue
    const colon = line.indexOf(":")
    const field = colon === -1 ? line : line.slice(0, colon)
    let value = colon === -1 ? "" : line.slice(colon + 1)
    if (value.startsWith(" ")) value = value.slice(1)

    if (field === "event") event = value
    else if (field === "data") dataLines.push(value)
  }

  if (dataLines.length === 0) return null

  const raw = dataLines.join("\n")
  try {
    const parsed: unknown = JSON.parse(raw)
    return { event, data: isRecord(parsed) ? parsed : null }
  } catch {
    return { event, data: { error: raw } }
  }
}

/**
 * 向指定会话发送消息并消费 SSE 事件流。
 *
 * 后端使用 POST + text/event-stream，浏览器原生 EventSource 只支持 GET，
 * 因此这里通过 fetch + ReadableStream 手动解析事件流。
 */
export async function streamSessionChat(
  sessionId: string,
  input: StreamChatInput,
  onEvent: ChatEventHandler,
  signal?: AbortSignal
): Promise<void> {
  let res: Response
  try {
    res = await fetch(
      `${API_BASE}/sessions/${encodeURIComponent(sessionId)}/chat`,
      {
        method: "POST",
        headers: {
          Accept: "text/event-stream",
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          message: input.message ?? null,
          attachments:
            input.attachments && input.attachments.length > 0
              ? input.attachments
              : null,
          event_id: input.eventId ?? null,
          timestampt: input.timestamp ?? null,
        }),
        signal,
      }
    )
  } catch (error) {
    if (isAbortError(error)) throw error
    throw new ApiError("无法连接到 API 服务，请确认后端已启动")
  }

  if (!res.ok) {
    const payload = await parseBody(res)
    throw new ApiError(
      messageFrom(payload, `请求失败 (${res.status})`),
      res.status
    )
  }

  await readEventStream(res, onEvent)
}

/** 逐块解析 text/event-stream 响应；onEvent 返回 false 时停止读取 */
async function readEventStream(
  res: Response,
  onEvent: (event: RawAgentEvent) => boolean | void
): Promise<void> {
  const contentType = res.headers.get("content-type") ?? ""
  if (!contentType.includes("text/event-stream")) {
    const payload = await res.text().catch(() => null)
    throw new ApiError(
      messageFrom(payload, "服务未返回事件流，请确认会话接口可用"),
      res.status
    )
  }

  if (!res.body) throw new ApiError("当前浏览器不支持流式响应")

  const reader = res.body.getReader()
  const decoder = new TextDecoder()
  let buffer = ""

  let stopped = false

  const consume = (block: string) => {
    const event = parseSseBlock(block)
    if (!event) return
    if (onEvent(event) === false) stopped = true
  }

  try {
    while (!stopped) {
      const { done, value } = await reader.read()
      if (done) break
      buffer += decoder.decode(value, { stream: true })
      buffer = buffer.replace(/\r\n/g, "\n")

      let index = buffer.indexOf("\n\n")
      while (index !== -1 && !stopped) {
        consume(buffer.slice(0, index))
        buffer = buffer.slice(index + 2)
        index = buffer.indexOf("\n\n")
      }
    }

    if (!stopped) {
      buffer += decoder.decode()
      buffer = buffer.replace(/\r\n/g, "\n")
      if (buffer.trim()) consume(buffer)
    }

    if (stopped) {
      await reader.cancel().catch(() => {
        // 忽略取消读取时的异常
      })
    }
  } finally {
    reader.releaseLock()
  }
}

/**
 * 订阅会话列表（POST /sessions/stream）。
 *
 * 后端以 event: sessions 推送全量会话概要，每个 data 是
 * { sessions: [...] } 的 JSON 字符串。连接结束或接口不可用时抛出
 * ApiError，由调用方决定是否回退到轮询。
 */
export async function streamSessions(
  onSnapshot: (sessions: SessionSummary[]) => boolean | void,
  signal?: AbortSignal
): Promise<void> {
  let res: Response
  try {
    res = await fetch(`${API_BASE}/sessions/stream`, {
      method: "POST",
      headers: { Accept: "text/event-stream" },
      signal,
    })
  } catch (error) {
    if (isAbortError(error)) throw error
    throw new ApiError("无法连接到 API 服务，请确认后端已启动")
  }

  if (!res.ok) {
    const payload = await parseBody(res)
    throw new ApiError(
      messageFrom(payload, `请求失败 (${res.status})`),
      res.status
    )
  }

  await readEventStream(res, (event) => {
    if (event.event !== "sessions") return
    // parseSseBlock 只保留对象形态的 data，因此这里只需认 sessions 字段
    const list =
      isRecord(event.data) && Array.isArray(event.data.sessions)
        ? event.data.sessions
        : []
    return onSnapshot(sessionsFromPayload(list))
  })
}
