"use client"

import { useCallback, useEffect } from "react"
import Link from "next/link"
import { usePathname, useRouter } from "next/navigation"
import { Plus, RotateCw, Trash2 } from "lucide-react"
import { cn } from "cn"
import { ApiStatus } from "@/components/api-status"
import { BrandMark } from "@/components/brand-mark"
import { useSessions } from "@/components/session-provider"
import { Button } from "@/components/ui/button"
import { Kbd, KbdGroup } from "@/components/ui/kbd"
import {
  Sidebar,
  SidebarContent,
  SidebarFooter,
  SidebarHeader,
  SidebarTrigger,
  useSidebar,
} from "@/components/ui/sidebar"
import { Skeleton } from "@/components/ui/skeleton"
import { formatSessionDate } from "@/lib/format"
import { requestNewTask } from "@/lib/new-task"
import { SESSION_STATUS_DOT, SESSION_STATUS_LABEL } from "@/lib/status"

export function LeftPanel() {
  const router = useRouter()
  const pathname = usePathname()
  const { isMobile, setOpenMobile } = useSidebar()
  const { sessions, ready, error, deleteSession, refreshSessions } =
    useSessions()

  const startNewTask = useCallback(() => {
    router.push("/")
    requestNewTask()
    if (isMobile) setOpenMobile(false)
  }, [router, isMobile, setOpenMobile])

  useEffect(() => {
    const onKeyDown = (event: KeyboardEvent) => {
      if (
        (event.metaKey || event.ctrlKey) &&
        event.key.toLowerCase() === "k"
      ) {
        event.preventDefault()
        startNewTask()
      }
    }
    window.addEventListener("keydown", onKeyDown)
    return () => window.removeEventListener("keydown", onKeyDown)
  }, [startNewTask])

  async function handleDelete(
    event: React.MouseEvent,
    sessionId: string
  ) {
    event.preventDefault()
    event.stopPropagation()
    if (!window.confirm("确定删除这个任务吗？")) return

    try {
      await deleteSession(sessionId)
      if (pathname === `/session/${sessionId}`) router.push("/")
    } catch (reason: unknown) {
      window.alert(
        reason instanceof Error ? reason.message : "删除任务失败，请稍后重试"
      )
    }
  }

  return (
    <Sidebar collapsible="icon" className="border-r border-sidebar-border/80">
      <SidebarHeader className="px-3 pt-3 pb-1">
        <div className="flex h-8 items-center justify-between">
          <SidebarTrigger className="text-muted-foreground/80 hover:text-foreground" />
          <span className="pr-1 text-[10px] font-medium tracking-[0.2em] text-muted-foreground/45 group-data-[collapsible=icon]:hidden">
            MANUS
          </span>
        </div>
      </SidebarHeader>

      <div className="px-3 py-3">
        <Button
          variant="outline"
          onClick={startNewTask}
          className="h-10 w-full cursor-pointer justify-start gap-2 rounded-xl border-black/[0.07] bg-white px-3 text-[13px] font-medium text-foreground shadow-[0_1px_2px_rgba(0,0,0,0.03)] hover:bg-white group-data-[collapsible=icon]:size-9 group-data-[collapsible=icon]:justify-center group-data-[collapsible=icon]:px-0"
        >
          <Plus className="size-4" />
          <span className="group-data-[collapsible=icon]:hidden">新建任务</span>
          <KbdGroup className="ml-auto group-data-[collapsible=icon]:hidden">
            <Kbd className="bg-black/[0.045] text-[10px] text-muted-foreground/70">
              ⌘
            </Kbd>
            <Kbd className="bg-black/[0.045] text-[10px] text-muted-foreground/70">
              K
            </Kbd>
          </KbdGroup>
        </Button>
      </div>

      <SidebarContent className="px-2 pb-2">
        <div className="flex items-center justify-between px-2 pb-1.5 group-data-[collapsible=icon]:hidden">
          <span className="text-[10px] font-medium tracking-[0.14em] text-muted-foreground/50 uppercase">
            任务
          </span>
          <button
            type="button"
            aria-label="刷新任务列表"
            onClick={() => void refreshSessions()}
            className="flex size-5 cursor-pointer items-center justify-center rounded text-muted-foreground/45 transition hover:bg-black/[0.05] hover:text-foreground"
          >
            <RotateCw className="size-3" />
          </button>
        </div>

        {!ready ? (
          <div className="flex flex-col gap-1 px-1 group-data-[collapsible=icon]:hidden">
            {Array.from({ length: 4 }).map((_, index) => (
              <div key={index} className="flex items-center gap-2 p-2">
                <Skeleton className="size-7 rounded-lg" />
                <div className="flex-1 space-y-1.5">
                  <Skeleton className="h-3 w-3/4 rounded" />
                  <Skeleton className="h-2.5 w-1/2 rounded" />
                </div>
              </div>
            ))}
          </div>
        ) : error ? (
          <div className="mx-1 rounded-xl border border-destructive/20 bg-destructive/[0.04] px-3 py-3 text-[11px] leading-5 text-destructive group-data-[collapsible=icon]:hidden">
            <p className="break-words">{error}</p>
            <button
              type="button"
              onClick={() => void refreshSessions()}
              className="mt-1.5 cursor-pointer font-medium underline underline-offset-2"
            >
              重新加载
            </button>
          </div>
        ) : sessions.length === 0 ? (
          <div className="mx-1 rounded-xl border border-dashed border-black/[0.08] px-3 py-8 text-center text-[11px] leading-5 text-muted-foreground/60 group-data-[collapsible=icon]:hidden">
            还没有任务
            <br />
            点击上方「新建任务」开始
          </div>
        ) : (
          <div className="flex flex-col gap-0.5">
            {sessions.map((session) => {
              const active = pathname === `/session/${session.id}`
              return (
                <div key={session.id} className="group/session relative">
                  <Link
                    href={`/session/${session.id}`}
                    onClick={() => {
                      if (isMobile) setOpenMobile(false)
                    }}
                    className={cn(
                      "flex items-start gap-2.5 rounded-xl px-2 py-2 pr-2.5 transition-colors",
                      "hover:bg-black/[0.035]",
                      active && "bg-black/[0.05]",
                      "group-data-[collapsible=icon]:justify-center group-data-[collapsible=icon]:px-0"
                    )}
                  >
                    <BrandMark className="mt-0.5 size-6 rounded-[7px]" />
                    <div className="min-w-0 flex-1 group-data-[collapsible=icon]:hidden">
                      <div className="flex items-baseline gap-2">
                        <span
                          className={cn(
                            "mt-0.5 size-1.5 shrink-0 rounded-full",
                            SESSION_STATUS_DOT[session.status]
                          )}
                          title={SESSION_STATUS_LABEL[session.status]}
                        />
                        <span className="truncate text-[12.5px] leading-5 font-medium text-foreground/85">
                          {session.title}
                        </span>
                        <span className="ml-auto shrink-0 text-[10px] text-muted-foreground/60">
                          {formatSessionDate(session.updatedAt)}
                        </span>
                      </div>
                      <div className="mt-0.5 flex items-center gap-1.5">
                        <p className="min-w-0 flex-1 truncate text-[11px] leading-4 text-muted-foreground/70">
                          {session.latestMessage || "暂无消息"}
                        </p>
                        {session.unreadCount > 0 && (
                          <span className="shrink-0 rounded-full bg-sky-500/10 px-1.5 py-0.5 text-[9.5px] font-medium text-sky-700">
                            {session.unreadCount > 99
                              ? "99+"
                              : session.unreadCount}
                          </span>
                        )}
                      </div>
                    </div>
                  </Link>
                  <button
                    type="button"
                    aria-label={`删除 ${session.title}`}
                    onClick={(event) => void handleDelete(event, session.id)}
                    className="absolute top-1.5 right-1.5 flex size-6 items-center justify-center rounded-md bg-sidebar/90 text-muted-foreground/50 opacity-0 shadow-sm transition hover:text-destructive group-hover/session:opacity-100 group-data-[collapsible=icon]:hidden"
                  >
                    <Trash2 className="size-3.5" />
                  </button>
                </div>
              )
            })}
          </div>
        )}
      </SidebarContent>

      <SidebarFooter className="border-t border-sidebar-border/70 px-3 py-3">
        <ApiStatus />
      </SidebarFooter>
    </Sidebar>
  )
}
