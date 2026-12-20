"use client"

import { useEffect, useRef, useState } from "react"
import { useRouter } from "next/navigation"
import { BrandMark } from "@/components/brand-mark"
import { Composer } from "@/components/composer"
import { useSessions } from "@/components/session-provider"
import { SidebarTrigger } from "@/components/ui/sidebar"
import { onNewTask } from "@/lib/new-task"
import type { FileInfo } from "@/lib/types"

const SUGGESTIONS = [
  "与最高的建筑相比，埃菲尔铁塔有多高？",
  "GitHub 上最热门的存储库有哪些？",
  "如何看待中国的外卖大战？",
  "超加工食品与健康有关吗？超加工食品的历史怎样？",
]

export function HomeView() {
  const router = useRouter()
  const { createSession, queueMessage } = useSessions()
  const [input, setInput] = useState("")
  const [creating, setCreating] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const textareaRef = useRef<HTMLTextAreaElement>(null)

  useEffect(
    () =>
      onNewTask(() => {
        setInput("")
        requestAnimationFrame(() => textareaRef.current?.focus())
      }),
    []
  )

  async function handleSubmit(text: string, attachments: FileInfo[]) {
    if (creating) return
    setCreating(true)
    setError(null)

    try {
      const id = await createSession()
      queueMessage(id, text, attachments)
      router.push(`/session/${id}`)
    } catch (reason: unknown) {
      setError(
        reason instanceof Error ? reason.message : "创建任务失败，请稍后重试"
      )
      setInput(text)
      setCreating(false)
    }
  }

  return (
    <div className="relative flex h-full flex-col overflow-y-auto">
      <div className="flex items-center gap-2 px-4 pt-4 md:hidden">
        <SidebarTrigger className="text-muted-foreground" />
        <span className="text-[12px] font-medium tracking-[0.16em] text-muted-foreground/60">
          MANUS
        </span>
      </div>

      <div className="pointer-events-none absolute top-5 left-6 hidden items-center md:flex">
        <span className="pointer-events-auto flex h-9 items-center gap-2 rounded-xl border border-black/[0.06] bg-white/90 px-3 shadow-[0_1px_2px_rgba(0,0,0,0.03)] backdrop-blur">
          <BrandMark className="size-5 rounded-[6px]" />
          <span className="text-[13px] font-medium tracking-wide text-foreground/80">
            Manus
          </span>
        </span>
      </div>

      <div className="flex flex-1 items-center justify-center px-5 pt-8 pb-14 md:px-10">
        <div className="w-full max-w-[720px]">
          <div className="mb-6 md:mb-7">
            <h1 className="font-display text-[30px] leading-[1.25] tracking-[-0.01em] text-foreground md:text-[34px]">
              您好，慕学员
            </h1>
            <p className="mt-1 font-display text-[30px] leading-[1.25] tracking-[-0.01em] text-muted-foreground/75 md:text-[34px]">
              我能为您做什么？
            </p>
          </div>

          <Composer
            value={input}
            onValueChange={setInput}
            onSubmit={handleSubmit}
            busy={creating}
            textareaRef={textareaRef}
          />

          {error && (
            <p className="mt-3 rounded-xl border border-destructive/20 bg-destructive/[0.04] px-3 py-2 text-[11.5px] leading-4 text-destructive">
              {error}
            </p>
          )}

          <div className="mt-4 flex flex-wrap gap-2">
            {SUGGESTIONS.map((suggestion) => (
              <button
                key={suggestion}
                type="button"
                onClick={() => {
                  setInput(suggestion)
                  requestAnimationFrame(() => textareaRef.current?.focus())
                }}
                className="rounded-xl border border-black/[0.07] bg-white/60 px-3.5 py-2 text-left text-[12.5px] leading-none text-foreground/70 transition hover:border-black/[0.12] hover:bg-white hover:text-foreground hover:shadow-[0_1px_4px_rgba(0,0,0,0.04)]"
              >
                {suggestion}
              </button>
            ))}
          </div>
        </div>
      </div>

      <p className="pointer-events-none absolute bottom-5 left-1/2 hidden -translate-x-1/2 text-[11px] whitespace-nowrap text-muted-foreground/45 md:block">
        Manus 可以执行任务、自动化脚本，并调用工具
      </p>
    </div>
  )
}
