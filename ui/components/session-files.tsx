"use client"

import { useCallback, useEffect, useState } from "react"
import { Download, FileText, FolderOpen, Loader2, RotateCw } from "lucide-react"
import { fileDownloadUrl, getSessionFiles } from "@/lib/api"
import { formatFileSize } from "@/lib/format"
import type { FileInfo, SessionStatus } from "@/lib/types"
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu"

export function SessionFiles({
  sessionId,
  status,
}: {
  sessionId: string
  status: SessionStatus
}) {
  const [files, setFiles] = useState<FileInfo[]>([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const load = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      setFiles(await getSessionFiles(sessionId))
    } catch (reason: unknown) {
      setError(reason instanceof Error ? reason.message : "加载文件失败")
    } finally {
      setLoading(false)
    }
  }, [sessionId])

  useEffect(() => {
    // eslint-disable-next-line react-hooks/set-state-in-effect
    void load()
  }, [load])

  useEffect(() => {
    if (status !== "waiting" && status !== "completed") return
    // eslint-disable-next-line react-hooks/set-state-in-effect
    void load()
  }, [status, load])

  return (
    <DropdownMenu>
      <DropdownMenuTrigger
        aria-label="查看任务文件"
        className="flex h-7 cursor-pointer items-center gap-1.5 rounded-lg border border-black/[0.07] bg-white px-2 text-[11.5px] font-medium text-foreground/70 transition hover:border-black/[0.12] hover:text-foreground"
      >
        <FolderOpen className="size-3.5" />
        <span className="hidden sm:inline">文件</span>
        {files.length > 0 && (
          <span className="rounded-full bg-black/[0.05] px-1.5 text-[9.5px] text-muted-foreground">
            {files.length}
          </span>
        )}
      </DropdownMenuTrigger>

      <DropdownMenuContent align="end" className="w-80 p-1">
        <div className="flex items-center justify-between px-1.5 py-1">
          <DropdownMenuLabel className="p-0">任务文件</DropdownMenuLabel>
          <button
            type="button"
            aria-label="刷新文件列表"
            onClick={() => void load()}
            className="flex size-5 cursor-pointer items-center justify-center rounded text-muted-foreground/50 transition hover:bg-black/[0.05] hover:text-foreground"
          >
            <RotateCw className="size-3" />
          </button>
        </div>
        <DropdownMenuSeparator />

        {loading && files.length === 0 ? (
          <div className="flex items-center gap-2 px-2 py-4 text-[11.5px] text-muted-foreground">
            <Loader2 className="size-3.5 animate-spin" />
            正在读取文件…
          </div>
        ) : error ? (
          <div className="px-2 py-3 text-[11px] leading-4 text-destructive">
            {error}
          </div>
        ) : files.length === 0 ? (
          <div className="px-2 py-4 text-[11.5px] leading-5 text-muted-foreground/70">
            暂无任务文件
            <br />
            Agent 生成的产物会显示在这里
          </div>
        ) : (
          files.map((file) => (
            <DropdownMenuItem
              key={file.id || file.filename}
              onClick={() => {
                if (file.id) {
                  window.open(fileDownloadUrl(file.id), "_blank", "noreferrer")
                }
              }}
              className="gap-2 px-2 py-1.5"
            >
              <FileText className="size-3.5 shrink-0 text-muted-foreground" />
              <span className="min-w-0 flex-1 truncate text-[12px]">
                {file.filename}
              </span>
              <span className="shrink-0 text-[10px] text-muted-foreground/60">
                {formatFileSize(file.size)}
              </span>
              <Download className="size-3 shrink-0 text-muted-foreground/50" />
            </DropdownMenuItem>
          ))
        )}
      </DropdownMenuContent>
    </DropdownMenu>
  )
}
