"use client"

import { useCallback, useEffect, useMemo, useRef, useState } from "react"
import { Loader2, RotateCw } from "lucide-react"
import { cn } from "cn"
import { readSessionShellOutput, sessionVncUrl } from "@/lib/api"
import type { ShellOutput } from "@/lib/types"

type Status = "connecting" | "connected" | "disconnected" | "failed"

type RFB = import("@novnc/novnc/core/rfb").default

const SHORT_ID_LENGTH = 8

function describeClose(event: CloseEvent): string {
  if (event.reason) return event.reason
  if (event.code === 1006) return "连接异常中断，请确认后端与沙箱正在运行"
  return `连接已关闭 (${event.code || "未知状态码"})`
}

/**
 * 沙箱实时画面：通过后端 /sessions/{id}/vnc WebSocket 转发到沙箱的 VNC。
 *
 * noVNC 只能在浏览器环境加载，因此用动态 import；WebSocket 由这里创建，
 * 以便读取关闭码和原因并展示给用户。
 */
export function SessionVnc({ sessionId }: { sessionId: string }) {
  const containerRef = useRef<HTMLDivElement>(null)
  const rfbRef = useRef<RFB | null>(null)
  const socketRef = useRef<WebSocket | null>(null)
  const viewOnlyRef = useRef(true)
  const attemptRef = useRef(0)

  const [status, setStatus] = useState<Status>("connecting")
  const [message, setMessage] = useState("正在连接沙箱桌面…")
  const [viewOnly, setViewOnly] = useState(true)
  const [desktopName, setDesktopName] = useState("")

  const cleanup = useCallback(() => {
    const rfb = rfbRef.current
    rfbRef.current = null
    const socket = socketRef.current
    socketRef.current = null

    attemptRef.current += 1
    if (rfb) {
      try {
        rfb.disconnect()
      } catch {
        // 忽略断开时的异常
      }
    }
    if (socket && socket.readyState < WebSocket.CLOSING) {
      socket.onopen = null
      socket.onclose = null
      socket.onerror = null
      socket.close()
    }
    if (containerRef.current) containerRef.current.innerHTML = ""
  }, [])

  const connect = useCallback(async () => {
    cleanup()
    const attempt = attemptRef.current
    const target = containerRef.current
    if (!target) return

    setStatus("connecting")
    setMessage("正在连接沙箱桌面…")
    setDesktopName("")

    let RFBConstructor: typeof import("@novnc/novnc/core/rfb").default
    try {
      RFBConstructor = (await import("@novnc/novnc/core/rfb")).default
    } catch {
      setStatus("failed")
      setMessage("无法加载画面组件，请刷新页面后重试")
      return
    }
    if (attempt !== attemptRef.current) return

    const socket = new WebSocket(sessionVncUrl(sessionId))
    socketRef.current = socket
    socket.onclose = (event) => {
      if (attempt !== attemptRef.current) return
      setStatus(event.code === 1000 ? "disconnected" : "failed")
      setMessage(describeClose(event))
    }

    try {
      const rfb = new RFBConstructor(target, socket, {
        credentials: { password: "" },
      })
      rfbRef.current = rfb
      rfb.scaleViewport = true
      rfb.viewOnly = viewOnlyRef.current

      rfb.addEventListener("connect", () => {
        if (attempt !== attemptRef.current) return
        setStatus("connected")
        setMessage("")
        setDesktopName(rfb.desktopName || "")
      })
      rfb.addEventListener("disconnect", (event) => {
        if (attempt !== attemptRef.current) return
        const clean = (event as CustomEvent<{ clean?: boolean }>).detail?.clean
        // 非正常断开的原因由 socket.onclose 统一给出
        if (!clean) return
        setStatus("disconnected")
        setMessage("远程桌面已断开连接")
      })
      rfb.addEventListener("credentialsrequired", () => {
        // 沙箱内的 x11vnc 以 -nopw 启动，不需要密码
        rfb.sendCredentials({ password: "" })
      })
      rfb.addEventListener("securityfailure", (event) => {
        if (attempt !== attemptRef.current) return
        const reason = (event as CustomEvent<{ reason?: string }>).detail?.reason
        setStatus("failed")
        setMessage(reason ? `VNC 安全协商失败：${reason}` : "VNC 安全协商失败")
      })
    } catch (error: unknown) {
      if (attempt !== attemptRef.current) return
      setStatus("failed")
      setMessage(error instanceof Error ? error.message : "连接沙箱桌面失败")
    }
  }, [cleanup, sessionId])

  useEffect(() => {
    void connect()
    return cleanup
  }, [connect, cleanup])

  useEffect(() => {
    viewOnlyRef.current = viewOnly
    if (rfbRef.current) rfbRef.current.viewOnly = viewOnly
  }, [viewOnly])

  return (
    <div className="flex h-full min-h-0 flex-col bg-[#141414]">
      <div className="flex h-10 shrink-0 items-center gap-2 border-b border-white/[0.07] px-3">
        <span
          className={cn(
            "size-1.5 shrink-0 rounded-full",
            status === "connected" && "bg-emerald-400",
            status === "connecting" && "animate-pulse bg-sky-400",
            status === "disconnected" && "bg-zinc-500",
            status === "failed" && "bg-red-400"
          )}
        />
        <span className="text-[11.5px] text-white/70">
          {status === "connected"
            ? desktopName || "已连接到沙箱桌面"
            : status === "connecting"
              ? "连接中"
              : status === "disconnected"
                ? "未连接"
                : "连接失败"}
        </span>

        <label className="ml-auto flex cursor-pointer items-center gap-1.5 text-[11.5px] text-white/70">
          <input
            type="checkbox"
            checked={viewOnly}
            onChange={(event) => setViewOnly(event.target.checked)}
            className="size-3 accent-white/80"
          />
          仅观察
        </label>

        <button
          type="button"
          onClick={() => void connect()}
          className="flex size-7 cursor-pointer items-center justify-center rounded-lg text-white/60 transition hover:bg-white/10 hover:text-white"
          aria-label="重新连接"
          title="重新连接"
        >
          <RotateCw className="size-3.5" />
        </button>
      </div>

      <div className="relative min-h-0 flex-1">
        <div ref={containerRef} className="absolute inset-0" />

        {status !== "connected" && (
          <div className="absolute inset-0 flex flex-col items-center justify-center gap-3 bg-[#141414]/85 p-6 text-center">
            {status === "connecting" ? (
              <Loader2 className="size-6 animate-spin text-white/60" />
            ) : (
              <MonitorOffIcon />
            )}
            <p className="max-w-sm text-[12.5px] leading-5 break-words text-white/70">
              {message}
            </p>
            {status !== "connecting" && (
              <button
                type="button"
                onClick={() => void connect()}
                className="cursor-pointer rounded-xl border border-white/15 px-4 py-1.5 text-[12.5px] text-white/85 transition hover:bg-white/10"
              >
                重新连接
              </button>
            )}
          </div>
        )}
      </div>

      <p className="shrink-0 border-t border-white/[0.07] px-3 py-1.5 text-[10.5px] leading-4 text-white/40">
        {viewOnly
          ? "当前为仅观察模式，Agent 正在操作浏览器；关闭后可直接接管键鼠"
          : "已接管控制：点击画面后即可用键盘和鼠标操作沙箱桌面"}
      </p>
    </div>
  )
}

function MonitorOffIcon() {
  return (
    <svg viewBox="0 0 24 24" fill="none" className="size-7 text-white/45" aria-hidden>
      <rect x="3" y="4.5" width="18" height="12.5" rx="2" stroke="currentColor" strokeWidth="1.6" />
      <path d="M9 21h6M12 17v4M4 4l16 16" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" />
    </svg>
  )
}
