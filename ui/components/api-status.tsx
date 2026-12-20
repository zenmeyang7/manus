"use client"

import { useEffect, useState } from "react"
import { cn } from "cn"
import { getStatus } from "@/lib/api"

type ConnectionState = "checking" | "ok" | "error"

export function ApiStatus() {
  const [state, setState] = useState<ConnectionState>("checking")
  const [detail, setDetail] = useState("正在检查服务状态")

  useEffect(() => {
    let cancelled = false

    const check = async () => {
      const report = await getStatus()
      if (cancelled) return
      setState(report.ok ? "ok" : "error")
      setDetail(
        report.message || (report.ok ? "服务运行正常" : "存在服务异常")
      )
    }

    void check()
    const timer = window.setInterval(check, 60_000)
    return () => {
      cancelled = true
      window.clearInterval(timer)
    }
  }, [])

  return (
    <div
      title={detail}
      className="flex min-w-0 items-center gap-2 text-[11px] text-muted-foreground group-data-[collapsible=icon]:justify-center"
    >
      <span className="relative flex size-1.5 shrink-0">
        <span
          className={cn(
            "inline-flex size-1.5 rounded-full",
            state === "ok" && "bg-emerald-500",
            state === "error" && "bg-red-400",
            state === "checking" && "bg-muted-foreground/40"
          )}
        />
        {state === "ok" && (
          <span className="absolute inline-flex size-1.5 animate-ping rounded-full bg-emerald-400 opacity-50" />
        )}
      </span>
      <span className="truncate group-data-[collapsible=icon]:hidden">
        {state === "checking"
          ? "检查服务…"
          : state === "ok"
            ? "服务正常"
            : "服务未连接"}
      </span>
    </div>
  )
}
