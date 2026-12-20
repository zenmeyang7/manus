import { normalizeEvent, statusFromEvent, type RawAgentEvent } from "./events"
import { makeSessionTitle, newId } from "./format"
import { reduceTimeline } from "./timeline"
import {
  clearUnreadMessageCount as apiClearUnread,
  createSession as apiCreateSession,
  deleteSession as apiDeleteSession,
  getSessionDetail as apiGetSessionDetail,
  listSessions,
  stopSession as apiStopSession,
  ApiError,
} from "./api"
import type {
  FileInfo,
  MessageEvent,
  SessionDetail,
  SessionEvent,
  SessionStatus,
  SessionSummary,
} from "./types"

export type SessionStoreState = {
  sessions: SessionSummary[]
  details: Record<string, SessionDetail>
  ready: boolean
  error: string | null
}

const SERVER_STATE: SessionStoreState = {
  sessions: [],
  details: {},
  ready: false,
  error: null,
}

let cached: SessionStoreState | null = null
const listeners = new Set<() => void>()

/** 新建会话后、进入会话页之前暂存的第一条消息 */
const queuedMessages = new Map<
  string,
  { message: string; attachments: FileInfo[] }
>()

/** 本标签页正在消费事件流的会话：以本地事件为准，不用服务端快照覆盖 */
const activeStreams = new Set<string>()

/** 上次因远端变化而重新拉取详情时对应的远端指纹，避免对同一份快照重复刷新 */
const reloadedSignatures = new Map<string, string>()

const detailRequests = new Map<string, Promise<void>>()
let refreshRequest: Promise<void> | null = null

function ensureState(): SessionStoreState {
  if (cached) return cached
  if (typeof window === "undefined") return SERVER_STATE
  cached = SERVER_STATE
  return cached
}

function commit(updater: (state: SessionStoreState) => SessionStoreState) {
  cached = updater(ensureState())
  listeners.forEach((listener) => listener())
}

function errorMessage(reason: unknown, fallback: string): string {
  return reason instanceof Error && reason.message ? reason.message : fallback
}

function sortSessions(sessions: SessionSummary[]): SessionSummary[] {
  return [...sessions].sort(
    (a, b) => new Date(b.updatedAt).getTime() - new Date(a.updatedAt).getTime()
  )
}

function lastEventAt(detail: SessionDetail | undefined): string | null {
  if (!detail || detail.events.length === 0) return null
  return detail.events[detail.events.length - 1].createdAt
}

function lastMessageOf(detail: SessionDetail | undefined): string | null {
  if (!detail) return null
  for (let index = detail.events.length - 1; index >= 0; index -= 1) {
    const event = detail.events[index]
    if (event.kind === "message" && event.content.trim()) {
      return event.content.replace(/\s+/g, " ").trim()
    }
  }
  return null
}

function laterDate(a: string, b: string): string {
  return new Date(a).getTime() >= new Date(b).getTime() ? a : b
}

function mergeSessions(
  state: SessionStoreState,
  remote: SessionSummary[]
): SessionSummary[] {
  return sortSessions(
    remote.map((session) => {
      const detail = state.details[session.id]
      if (!detail || !detail.loaded || detail.error) return session
      // 本地正在消费事件流时，本地事件比服务端快照更新
      if (!activeStreams.has(session.id)) return session

      const localTime = lastEventAt(detail)
      return {
        ...session,
        title: detail.title || session.title,
        status: detail.status,
        latestMessage: lastMessageOf(detail) || session.latestMessage,
        updatedAt: localTime
          ? laterDate(localTime, session.updatedAt)
          : session.updatedAt,
      }
    })
  )
}

function touchSession(
  sessions: SessionSummary[],
  sessionId: string,
  patch: Partial<SessionSummary>
): SessionSummary[] {
  let touched: SessionSummary | null = null
  const rest = sessions.filter((session) => {
    if (session.id !== sessionId) return true
    touched = { ...session, ...patch }
    return false
  })
  if (!touched) return sessions
  return [touched, ...rest]
}

/* -------------------------------- 订阅接口 -------------------------------- */

export function subscribe(listener: () => void) {
  listeners.add(listener)
  return () => {
    listeners.delete(listener)
  }
}

export function getSnapshot(): SessionStoreState {
  return ensureState()
}

export function getServerSnapshot(): SessionStoreState {
  return SERVER_STATE
}

/* -------------------------------- 会话列表 -------------------------------- */

export async function refreshSessions(): Promise<void> {
  if (refreshRequest) return refreshRequest

  refreshRequest = (async () => {
    try {
      applyRemoteSessions(await listSessions())
    } catch (reason: unknown) {
      commit((state) => ({
        ...state,
        ready: true,
        error: errorMessage(reason, "加载任务列表失败"),
      }))
    } finally {
      refreshRequest = null
    }
  })()

  return refreshRequest
}

/** 远端会话概要的指纹：状态、最后一条消息、更新时间任一变化即视为有更新 */
function remoteSignature(session: SessionSummary): string {
  return `${session.status}|${session.latestMessage}|${session.updatedAt}`
}

/**
 * 用服务端的全量会话快照更新本地列表（轮询与 SSE 共用）。
 *
 * - 已加载详情但本地不在消费事件流的会话，以服务端状态为准；
 * - 已加载的会话如果在别处有了新内容（其他标签页、任务后台继续执行），
 *   且该变化还没同步过本地，就重新拉取一次详情；
 * - 服务端已不存在的会话会从本地移除。
 */
export function applyRemoteSessions(remote: SessionSummary[]): void {
  const state = ensureState()
  const remoteIds = new Set(remote.map((session) => session.id))

  const removedIds = Object.keys(state.details).filter(
    (id) => !remoteIds.has(id)
  )

  const reloadTargets = remote.filter((session) =>
    shouldReloadDetail(state, session)
  )

  commit((current) => {
    if (removedIds.length === 0) {
      return {
        ...current,
        sessions: mergeSessions(current, remote),
        ready: true,
        error: null,
      }
    }
    const details = { ...current.details }
    removedIds.forEach((id) => {
      delete details[id]
    })
    return {
      ...current,
      sessions: mergeSessions({ ...current, details }, remote),
      details,
      ready: true,
      error: null,
    }
  })

  reloadTargets.forEach((session) => {
    reloadedSignatures.set(session.id, remoteSignature(session))
    void loadSessionDetail(session.id, true).catch(() => {
      // 拉取失败时下一次快照会再试
    })
  })
}

function shouldReloadDetail(
  state: SessionStoreState,
  session: SessionSummary
): boolean {
  const detail = state.details[session.id]
  if (!detail?.loaded || detail.error) return false
  if (activeStreams.has(session.id)) return false

  // 同一份远端快照只触发一次重新拉取
  if (reloadedSignatures.get(session.id) === remoteSignature(session)) {
    return false
  }

  if (detail.status !== session.status) return true

  const localMessage = lastMessageOf(detail) ?? ""
  if (localMessage !== session.latestMessage.replace(/\s+/g, " ").trim()) {
    return true
  }

  const localTime = lastEventAt(detail)
  if (!localTime) return session.latestMessage.length > 0
  return new Date(session.updatedAt).getTime() > new Date(localTime).getTime() + 2_000
}

export async function createSession(): Promise<string> {
  const id = await apiCreateSession()
  const now = new Date().toISOString()

  commit((state) => ({
    ...state,
    sessions: [
      {
        id,
        title: "新对话",
        latestMessage: "",
        updatedAt: now,
        status: "pending",
        unreadCount: 0,
      },
      ...state.sessions,
    ],
    details: {
      ...state.details,
      [id]: {
        id,
        title: "新对话",
        status: "pending",
        events: [],
        loaded: false,
      },
    },
  }))

  return id
}

export async function removeSession(sessionId: string): Promise<void> {
  try {
    await apiDeleteSession(sessionId)
  } catch (reason: unknown) {
    if (!(reason instanceof ApiError && reason.code === 404)) throw reason
  }

  activeStreams.delete(sessionId)
  reloadedSignatures.delete(sessionId)

  commit((state) => {
    const details = { ...state.details }
    delete details[sessionId]
    return {
      ...state,
      sessions: state.sessions.filter((session) => session.id !== sessionId),
      details,
    }
  })
}

export async function clearUnread(sessionId: string): Promise<void> {
  await apiClearUnread(sessionId)
  commit((state) => ({
    ...state,
    sessions: touchSession(state.sessions, sessionId, { unreadCount: 0 }),
  }))
}

export async function stopSession(sessionId: string): Promise<void> {
  await apiStopSession(sessionId)
  setSessionStatus(sessionId, "completed")
}

/* -------------------------------- 会话详情 -------------------------------- */

export async function loadSessionDetail(
  sessionId: string,
  force = false
): Promise<void> {
  const current = ensureState().details[sessionId]
  if (!force && current?.loaded) return

  const pending = detailRequests.get(sessionId)
  if (pending) return pending

  const request = (async () => {
    try {
      const detail = await apiGetSessionDetail(sessionId)
      commit((state) => ({
        ...state,
        details: { ...state.details, [sessionId]: detail },
        sessions: mergeDetailIntoSessions(state.sessions, detail),
      }))
    } catch (reason: unknown) {
      const message = errorMessage(reason, "加载会话失败")
      commit((state) => {
        const previous = state.details[sessionId]
        if (previous?.loaded) {
          return {
            ...state,
            details: {
              ...state.details,
              [sessionId]: { ...previous, error: message },
            },
          }
        }
        return {
          ...state,
          details: {
            ...state.details,
            [sessionId]: {
              id: sessionId,
              title: "任务不存在",
              status: "completed",
              events: [],
              loaded: true,
              error: message,
            },
          },
        }
      })
    } finally {
      detailRequests.delete(sessionId)
    }
  })()

  detailRequests.set(sessionId, request)
  return request
}

function mergeDetailIntoSessions(
  sessions: SessionSummary[],
  detail: SessionDetail
): SessionSummary[] {
  const exists = sessions.some((session) => session.id === detail.id)
  const latest = lastEventAt(detail)
  const patch: Partial<SessionSummary> = {
    title: detail.title,
    status: detail.status,
    latestMessage: lastMessageOf(detail) ?? "",
  }
  if (latest) patch.updatedAt = latest

  if (!exists) {
    return sortSessions([
      {
        id: detail.id,
        title: detail.title,
        latestMessage: patch.latestMessage ?? "",
        updatedAt: latest ?? new Date().toISOString(),
        status: detail.status,
        unreadCount: 0,
      },
      ...sessions,
    ])
  }

  return sortSessions(
    sessions.map((session) =>
      session.id === detail.id ? { ...session, ...patch } : session
    )
  )
}

/* ------------------------------- 消息与事件 ------------------------------- */

export function queueMessage(
  sessionId: string,
  message: string,
  attachments: FileInfo[]
) {
  queuedMessages.set(sessionId, { message, attachments })
}

export function takeQueuedMessage(
  sessionId: string
): { message: string; attachments: FileInfo[] } | null {
  const queued = queuedMessages.get(sessionId)
  if (!queued) return null
  queuedMessages.delete(sessionId)
  return queued
}

export function appendUserMessage(
  sessionId: string,
  content: string,
  attachments: FileInfo[] = []
) {
  const now = new Date().toISOString()
  const message: MessageEvent = {
    kind: "message",
    id: newId(),
    createdAt: now,
    role: "user",
    content: content.trim(),
    attachments,
  }

  activeStreams.add(sessionId)

  commit((state) => {
    const detail = state.details[sessionId] ?? {
      id: sessionId,
      title: "新对话",
      status: "pending" as SessionStatus,
      events: [],
      loaded: true,
    }
    const title =
      detail.title && detail.title !== "新对话"
        ? detail.title
        : makeSessionTitle(content)

    return {
      ...state,
      details: {
        ...state.details,
        [sessionId]: {
          ...detail,
          title,
          status: "running",
          events: [...detail.events, message],
        },
      },
      sessions: touchSession(state.sessions, sessionId, {
        title,
        latestMessage: message.content,
        status: "running",
        updatedAt: now,
        unreadCount: 0,
      }),
    }
  })
}

export function applyEvent(sessionId: string, raw: RawAgentEvent) {
  const now = new Date().toISOString()
  const event = normalizeEvent(raw, `stream-${newId()}`)
  const inferred = statusFromEvent(raw, event)

  // done / wait / error 是本轮事件流的终止事件，此后以服务端状态为准
  if (inferred && inferred !== "running") activeStreams.delete(sessionId)

  commit((state) => {
    const detail = state.details[sessionId] ?? {
      id: sessionId,
      title: "新对话",
      status: "running" as SessionStatus,
      events: [],
      loaded: true,
    }

    let title = detail.title
    if (raw.event === "title") {
      const nextTitle =
        typeof raw.data?.title === "string" ? raw.data.title.trim() : ""
      if (nextTitle) title = nextTitle
    }

    let events = detail.events
    if (event) {
      const duplicated =
        event.kind !== "step" &&
        event.kind !== "tool" &&
        events.some((item) => item.id === event.id)

      if (!duplicated) events = reduceTimeline(events, event)
    }

    const activeEvent =
      raw.event === "plan" || raw.event === "step" || raw.event === "tool"
    const status: SessionStatus =
      inferred ?? (activeEvent ? "running" : detail.status)

    const content =
      event?.kind === "message" && event.role === "assistant"
        ? event.content
        : null

    return {
      ...state,
      details: {
        ...state.details,
        [sessionId]: { ...detail, title, events, status },
      },
      sessions: touchSession(state.sessions, sessionId, {
        title,
        status,
        updatedAt: now,
        ...(content ? { latestMessage: content } : {}),
      }),
    }
  })
}

export function setSessionStatus(
  sessionId: string,
  status: SessionStatus
) {
  activeStreams.delete(sessionId)

  commit((state) => {
    const detail = state.details[sessionId]
    return {
      ...state,
      details: detail
        ? {
            ...state.details,
            [sessionId]: { ...detail, status },
          }
        : state.details,
      sessions: touchSession(state.sessions, sessionId, {
        status,
        updatedAt: new Date().toISOString(),
      }),
    }
  })
}
