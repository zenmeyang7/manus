"use client"

import { useCallback, useEffect, useRef, useState } from "react"
import Link from "next/link"
import { FileText, Loader2, RotateCw, Square } from "lucide-react"
import { cn } from "cn"
import { BrandMark } from "@/components/brand-mark"
import { Composer } from "@/components/composer"
import { SessionFiles } from "@/components/session-files"
import { SessionTimeline } from "@/components/session-events"
import { useSessions } from "@/components/session-provider"
import { SidebarTrigger } from "@/components/ui/sidebar"
import { Skeleton } from "@/components/ui/skeleton"
import { isAbortError, streamSessionChat } from "@/lib/api"
import { SESSION_STATUS_LABEL, SESSION_STATUS_STYLE } from "@/lib/status"
import type { FileInfo } from "@/lib/types"

export function SessionView({ id }: { id: string }) {
  const {
    getSession,
    loadSessionDetail,
    refreshSessions,
    takeQueuedMessage,
    appendUserMessage,
    applyEvent,
    setSessionStatus,
    stopSession,
    clearUnread,
  } = useSessions()

  const detail = getSession(id)
  const [input, setInput] = useState("")
  const [streaming, setStreaming] = useState(false)
  const [streamError, setStreamError] = useState<string | null>(null)
  const scrollRef = useRef<HTMLDivElement>(null)
  const textareaRef = useRef<HTMLTextAreaElement>(null)
  const abortRef = useRef<AbortController | null>(null)
  const queuedRef = useRef(false)
  const eventCount = detail?.events.length ?? 0

  useEffect(() => {
    void loadSessionDetail(id)
  }, [id, loadSessionDetail])

  useEffect(() => {
    void clearUnread(id).catch(() => {
      // 后端不可用时忽略未读数清理失败
    })
  }, [id, clearUnread])

  useEffect(() => {
    const element = scrollRef.current
    if (!element) return
    element.scrollTo({ top: element.scrollHeight, behavior: "smooth" })
  }, [eventCount, streaming])

  useEffect(() => {
    if (detail) {
      requestAnimationFrame(() => textareaRef.current?.focus())
    }
  }, [detail?.id]) // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(
    () => () => {
      abortRef.current?.abort()
    },
    []
  )

  const send = useCallback(
    async (text: string, attachments: FileInfo[]) => {
      if (abortRef.current) return

      const controller = new AbortController()
      abortRef.current = controller
      setStreaming(true)
      setStreamError(null)
      appendUserMessage(id, text, attachments)

      try {
        const attachmentIds = attachments
          .map((file) => file.id)
          .filter((fileId) => fileId.length > 0)

        await streamSessionChat(
          id,
          { message: text, attachments: attachmentIds },
          (event) => {
            applyEvent(id, event)
            // done / wait / error 是本轮执行的终止事件，停止读取避免连接一直挂起
            return !(
              event.event === "done" ||
              event.event === "wait" ||
              event.event === "error"
            )
          },
          controller.signal
        )

        // 事件流结束后拉取一次后端保存的完整历史，保证刷新后内容一致
        await loadSessionDetail(id, true)
      } catch (reason: unknown) {
        if (isAbortError(reason)) return
        setStreamError(
          reason instanceof Error
            ? reason.message
            : "任务执行失败，请稍后重试"
        )
        setSessionStatus(id, "waiting")
      } finally {
        abortRef.current = null
        setStreaming(false)
        void refreshSessions()
      }
    },
    [
      id,
      appendUserMessage,
      applyEvent,
      loadSessionDetail,
      refreshSessions,
      setSessionStatus,
    ]
  )

  useEffect(() => {
    if (!detail?.loaded || detail.error || queuedRef.current) return
    queuedRef.current = true
    const queued = takeQueuedMessage(id)
    // eslint-disable-next-line react-hooks/set-state-in-effect
    if (queued) void send(queued.message, queued.attachments)
  }, [detail?.loaded, detail?.error, id, send, takeQueuedMessage])

  function handleSubmit(text: string, attachments: FileInfo[]) {
    if (streaming) return
    setInput("")
    void send(text, attachments)
  }

  function handleStop() {
    abortRef.current?.abort()
    void stopSession(id).catch((reason: unknown) => {
      setStreamError(
        reason instanceof Error ? reason.message : "停止任务失败"
      )
    })
  }

  if (!detail || !detail.loaded) {
    return (
      <div className="flex h-full flex-col">
        <div className="flex h-14 items-center gap-3 border-b border-black/[0.06] px-5 pr-16">
          <Skeleton className="h-5 w-48 rounded" />
          <Skeleton className="ml-auto h-6 w-16 rounded-full" />
        </div>
        <div className="mx-auto w-full max-w-[760px] space-y-6 px-6 py-10">
          <Skeleton className="ml-auto h-16 w-2/3 rounded-2xl" />
          <Skeleton className="h-24 w-3/4 rounded-2xl" />
          <Skeleton className="h-16 w-1/2 rounded-2xl" />
        </div>
      </div>
    )
  }

  if (detail.error) {
    return (
      <div className="flex h-full flex-col items-center justify-center gap-4 px-6 text-center">
        <div className="flex size-12 items-center justify-center rounded-2xl bg-black/[0.04]">
          <FileText className="size-5 text-muted-foreground" />
        </div>
        <div>
          <p className="text-[15px] font-medium text-foreground/85">
            无法加载这个任务
          </p>
          <p className="mt-1 max-w-sm text-[12px] leading-5 text-muted-foreground">
            {detail.error}
          </p>
        </div>
        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={() => void loadSessionDetail(id, true)}
            className="flex items-center gap-1.5 rounded-xl border border-black/[0.09] bg-white px-4 py-2 text-[13px] font-medium text-foreground/80 transition hover:border-black/20 hover:text-foreground"
          >
            <RotateCw className="size-3.5" />
            重试
          </button>
          <Link
            href="/"
            className="rounded-xl bg-primary px-4 py-2 text-[13px] font-medium text-primary-foreground transition hover:opacity-85"
          >
            返回新建任务
          </Link>
        </div>
      </div>
    )
  }

  const status = detail.status
  const canStop = streaming || status === "running"
  const hasEvents = detail.events.length > 0

  return (
    <div className="flex h-full flex-col">
      <header className="flex h-14 shrink-0 items-center gap-2 border-b border-black/[0.055] bg-[#fbfbf9]/85 px-5 pr-16 backdrop-blur">
        <SidebarTrigger className="shrink-0 text-muted-foreground md:hidden" />
        <h1 className="min-w-0 flex-1 truncate text-[13.5px] font-medium text-foreground/85">
          {detail.title || "新对话"}
        </h1>

        <SessionFiles sessionId={id} status={status} />

        <button
          type="button"
          aria-label="刷新会话"
          title="刷新会话"
          onClick={() => {
            void loadSessionDetail(id, true)
            void refreshSessions()
          }}
          className="flex size-7 cursor-pointer items-center justify-center rounded-lg text-muted-foreground/60 transition hover:bg-black/[0.05] hover:text-foreground"
        >
          <RotateCw className="size-3.5" />
        </button>

        {canStop && (
          <button
            type="button"
            aria-label="停止任务"
            title="停止任务"
            onClick={handleStop}
            className="flex size-7 cursor-pointer items-center justify-center rounded-lg border border-black/[0.08] bg-white text-foreground/70 transition hover:border-black/15 hover:text-foreground"
          >
            <Square className="size-3 fill-current" />
          </button>
        )}

        <span
          className={cn(
            "shrink-0 rounded-full px-2.5 py-1 text-[10.5px] font-medium",
            SESSION_STATUS_STYLE[status]
          )}
        >
          {SESSION_STATUS_LABEL[status]}
        </span>
      </header>

      <div ref={scrollRef} className="min-h-0 flex-1 overflow-y-auto">
        <div className="mx-auto flex w-full max-w-[760px] flex-col gap-8 px-5 py-8 md:px-8 md:py-10">
          {hasEvents ? (
            <SessionTimeline events={detail.events} />
          ) : (
            <div className="flex flex-col items-center justify-center gap-3 py-20 text-center">
              <BrandMark className="size-10 rounded-xl" />
              <div>
                <p className="text-[14px] font-medium text-foreground/80">
                  这个任务还没有消息
                </p>
                <p className="mt-1 text-[12px] text-muted-foreground/70">
                  在下方描述你想完成的事情，Agent 会开始执行
                </p>
              </div>
            </div>
          )}

          {streaming && (
            <div className="flex items-center gap-3">
              <BrandMark className="size-6" />
              <div className="flex items-center gap-2 text-[12.5px] text-muted-foreground">
                <span className="flex items-center gap-1">
                  <span className="size-1.5 animate-bounce rounded-full bg-muted-foreground/40 [animation-delay:-0.3s]" />
                  <span className="size-1.5 animate-bounce rounded-full bg-muted-foreground/40 [animation-delay:-0.15s]" />
                  <span className="size-1.5 animate-bounce rounded-full bg-muted-foreground/40" />
                </span>
                <Loader2 className="size-3.5 animate-spin" />
                Manus 正在执行
              </div>
            </div>
          )}
        </div>
      </div>

      <div className="shrink-0 px-5 pb-5 md:px-8 md:pb-6">
        <div className="mx-auto w-full max-w-[760px]">
          <Composer
            value={input}
            onValueChange={setInput}
            onSubmit={handleSubmit}
            placeholder="继续追问，或分配新的任务..."
            compact
            busy={streaming}
            textareaRef={textareaRef}
          />
          {streamError ? (
            <p className="mt-2 text-center text-[10.5px] leading-4 text-destructive">
              {streamError}
            </p>
          ) : (
            <p className="mt-2 text-center text-[10.5px] text-muted-foreground/45">
              任务由后端 Agent 执行，执行计划与工具调用会实时展示
            </p>
          )}
        </div>
      </div>
    </div>
  )
}
