"use client"

import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useSyncExternalStore,
} from "react"
import {
  appendUserMessage,
  applyEvent,
  applyRemoteSessions,
  clearUnread,
  createSession as createInStore,
  getServerSnapshot,
  getSnapshot,
  loadSessionDetail,
  queueMessage,
  refreshSessions,
  removeSession,
  setSessionStatus,
  stopSession as stopInStore,
  subscribe,
  takeQueuedMessage,
} from "@/lib/session-store"
import { streamSessions } from "@/lib/api"
import type { RawAgentEvent } from "@/lib/events"
import type {
  FileInfo,
  SessionDetail,
  SessionStatus,
  SessionSummary,
} from "@/lib/types"

type SessionContextValue = {
  sessions: SessionSummary[]
  ready: boolean
  error: string | null
  createSession: () => Promise<string>
  deleteSession: (sessionId: string) => Promise<void>
  refreshSessions: () => Promise<void>
  getSession: (sessionId: string) => SessionDetail | undefined
  loadSessionDetail: (sessionId: string, force?: boolean) => Promise<void>
  queueMessage: (sessionId: string, message: string, attachments: FileInfo[]) => void
  takeQueuedMessage: (
    sessionId: string
  ) => { message: string; attachments: FileInfo[] } | null
  appendUserMessage: (
    sessionId: string,
    content: string,
    attachments?: FileInfo[]
  ) => void
  applyEvent: (sessionId: string, event: RawAgentEvent) => void
  setSessionStatus: (sessionId: string, status: SessionStatus) => void
  stopSession: (sessionId: string) => Promise<void>
  clearUnread: (sessionId: string) => Promise<void>
}

const SessionContext = createContext<SessionContextValue | null>(null)

const STREAM_RETRY_MIN_MS = 5_000
const STREAM_RETRY_MAX_MS = 30_000
const POLLING_INTERVAL_MS = 15_000

export function SessionProvider({ children }: { children: React.ReactNode }) {
  const state = useSyncExternalStore(subscribe, getSnapshot, getServerSnapshot)

  useEffect(() => {
    void refreshSessions()

    const controller = new AbortController()
    let retryTimer = 0
    let pollingTimer = 0
    let retryDelay = STREAM_RETRY_MIN_MS
    let stopped = false

    const refreshIfVisible = () => {
      if (document.visibilityState === "visible") void refreshSessions()
    }

    // 事件流不可用时退回轮询；恢复后停止轮询
    const startPolling = () => {
      if (pollingTimer || stopped) return
      pollingTimer = window.setInterval(refreshIfVisible, POLLING_INTERVAL_MS)
    }
    const stopPolling = () => {
      if (!pollingTimer) return
      window.clearInterval(pollingTimer)
      pollingTimer = 0
    }

    const connect = async () => {
      try {
        await streamSessions((sessions) => {
          stopPolling()
          retryDelay = STREAM_RETRY_MIN_MS
          applyRemoteSessions(sessions)
        }, controller.signal)
      } catch {
        if (stopped || controller.signal.aborted) return
        startPolling()
      }

      if (stopped || controller.signal.aborted) return
      // 服务端结束一次推送后主动断开，按退避间隔重新订阅
      retryTimer = window.setTimeout(() => {
        void connect()
      }, retryDelay)
      retryDelay = Math.min(retryDelay * 2, STREAM_RETRY_MAX_MS)
    }

    void connect()
    document.addEventListener("visibilitychange", refreshIfVisible)

    return () => {
      stopped = true
      controller.abort()
      window.clearTimeout(retryTimer)
      window.clearInterval(pollingTimer)
      document.removeEventListener("visibilitychange", refreshIfVisible)
    }
  }, [])

  const getSession = useCallback(
    (sessionId: string) => state.details[sessionId],
    [state.details]
  )

  const value = useMemo<SessionContextValue>(
    () => ({
      sessions: state.sessions,
      ready: state.ready,
      error: state.error,
      createSession: createInStore,
      deleteSession: removeSession,
      refreshSessions,
      getSession,
      loadSessionDetail,
      queueMessage,
      takeQueuedMessage,
      appendUserMessage,
      applyEvent,
      setSessionStatus,
      stopSession: stopInStore,
      clearUnread,
    }),
    [state.sessions, state.ready, state.error, getSession]
  )

  return (
    <SessionContext.Provider value={value}>{children}</SessionContext.Provider>
  )
}

export function useSessions(): SessionContextValue {
  const context = useContext(SessionContext)
  if (!context) {
    throw new Error("useSessions 必须在 SessionProvider 内使用")
  }
  return context
}
