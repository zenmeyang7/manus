"use client"

import { useCallback, useEffect, useMemo, useState } from "react"
import {
  CircleAlert,
  Copy,
  Download,
  FileCode,
  FileText,
  Image as ImageIcon,
  Loader2,
  RotateCw,
  X,
} from "lucide-react"
import { cn } from "cn"
import {
  baseName,
  isImageFile,
  onFilePreview,
  type FilePreviewRequest,
} from "@/lib/file-preview"
import { fileDownloadUrl, readSessionFile } from "@/lib/api"

const MAX_RENDER_CHARS = 400_000

type LoadState = {
  content: string
  loading: boolean
  error: string | null
}

/** 沙箱文件预览弹层：文本类文件按行展示，图片类文件直接展示 */
export function FilePreview({ sessionId }: { sessionId: string }) {
  const [request, setRequest] = useState<FilePreviewRequest | null>(null)
  const [state, setState] = useState<LoadState>({
    content: "",
    loading: false,
    error: null,
  })
  const [prettyJson, setPrettyJson] = useState(true)
  const [copied, setCopied] = useState(false)

  useEffect(
    () =>
      onFilePreview((next) => {
        setPrettyJson(true)
        setRequest(next)
      }),
    []
  )

  const load = useCallback(async () => {
    if (!request) return
    setState({ content: "", loading: true, error: null })
    try {
      const result = await readSessionFile(sessionId, request.filepath)
      setState({ content: result.content ?? "", loading: false, error: null })
    } catch (reason: unknown) {
      setState({
        content: "",
        loading: false,
        error: reason instanceof Error ? reason.message : "读取文件失败",
      })
    }
  }, [request, sessionId])

  useEffect(() => {
    // eslint-disable-next-line react-hooks/set-state-in-effect
    void load()
  }, [load])

  useEffect(() => {
    if (!request) return
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") setRequest(null)
    }
    window.addEventListener("keydown", onKeyDown)
    return () => window.removeEventListener("keydown", onKeyDown)
  }, [request])

  const filename = useMemo(
    () => request?.filename || (request ? baseName(request.filepath) : ""),
    [request]
  )
  const image = !!request?.fileId && isImageFile(filename)
  const isJson = useMemo(() => filename.endsWith(".json"), [filename])

  const display = useMemo(() => {
    if (!state.content) return ""
    if (isJson && prettyJson) {
      try {
        return JSON.stringify(JSON.parse(state.content), null, 2)
      } catch {
        // 不是合法 JSON 时按原文展示
      }
    }
    return state.content
  }, [state.content, isJson, prettyJson])

  const truncated = display.length > MAX_RENDER_CHARS
  const rendered = truncated
    ? `${display.slice(0, MAX_RENDER_CHARS)}\n\n… 内容过长，已截断显示，完整内容请下载查看`
    : display
  const lines = useMemo(
    () => (rendered ? rendered.replace(/\n$/, "").split("\n") : []),
    [rendered]
  )

  if (!request) return null

  async function copy() {
    try {
      await navigator.clipboard.writeText(state.content)
      setCopied(true)
      window.setTimeout(() => setCopied(false), 1500)
    } catch {
      // 剪贴板不可用时静默忽略
    }
  }

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-label={`预览 ${filename}`}
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/35 p-4 backdrop-blur-[2px] md:p-8"
      onClick={() => setRequest(null)}
    >
      <div
        className="flex h-full max-h-[860px] w-full max-w-[960px] flex-col overflow-hidden rounded-2xl border border-black/[0.08] bg-white shadow-[0_24px_80px_rgba(0,0,0,0.22)]"
        onClick={(event) => event.stopPropagation()}
      >
        <header className="flex h-12 shrink-0 items-center gap-2 border-b border-black/[0.06] px-4">
          <span className="text-muted-foreground">
            {image ? <ImageIcon className="size-4" /> : <FileCode className="size-4" />}
          </span>
          <div className="min-w-0 flex-1">
            <p className="truncate text-[13px] font-medium text-foreground/85">
              {filename}
            </p>
            <p className="truncate font-mono text-[10.5px] text-muted-foreground/60">
              {request.filepath}
            </p>
          </div>

          {isJson && (
            <button
              type="button"
              onClick={() => setPrettyJson((value) => !value)}
              className={cn(
                "h-7 cursor-pointer rounded-lg border px-2.5 text-[11.5px] transition",
                prettyJson
                  ? "border-black/15 bg-black/[0.04] text-foreground/80"
                  : "border-black/[0.08] text-muted-foreground hover:border-black/15"
              )}
            >
              格式化
            </button>
          )}

          {!image && (
            <button
              type="button"
              aria-label="复制内容"
              title="复制内容"
              onClick={() => void copy()}
              disabled={!state.content}
              className="flex h-7 min-w-7 cursor-pointer items-center justify-center rounded-lg px-1.5 text-muted-foreground/70 transition hover:bg-black/[0.05] hover:text-foreground disabled:cursor-not-allowed disabled:opacity-40"
            >
              {copied ? (
                <span className="text-[10.5px] text-emerald-600">已复制</span>
              ) : (
                <Copy className="size-3.5" />
              )}
            </button>
          )}

          {!image && (
            <button
              type="button"
              aria-label="重新读取"
              title="重新读取"
              onClick={() => void load()}
              className="flex size-7 cursor-pointer items-center justify-center rounded-lg text-muted-foreground/70 transition hover:bg-black/[0.05] hover:text-foreground"
            >
              <RotateCw className="size-3.5" />
            </button>
          )}

          {request.fileId && (
            <a
              href={fileDownloadUrl(request.fileId)}
              target="_blank"
              rel="noreferrer"
              className="flex h-7 items-center gap-1.5 rounded-lg bg-primary px-2.5 text-[11.5px] font-medium text-primary-foreground transition hover:opacity-85"
            >
              <Download className="size-3.5" />
              下载
            </a>
          )}

          <button
            type="button"
            aria-label="关闭预览"
            title="关闭"
            onClick={() => setRequest(null)}
            className="ml-1 flex size-7 cursor-pointer items-center justify-center rounded-lg text-muted-foreground/70 transition hover:bg-black/[0.05] hover:text-foreground"
          >
            <X className="size-4" />
          </button>
        </header>

        <div className="min-h-0 flex-1 overflow-auto bg-[#fcfcfb]">
          {image ? (
            <div className="flex min-h-full items-center justify-center p-6">
              <img
                src={fileDownloadUrl(request.fileId ?? "")}
                alt={filename}
                className="max-h-full max-w-full rounded-lg object-contain"
              />
            </div>
          ) : state.loading ? (
            <div className="flex h-full flex-col items-center justify-center gap-3 text-[12px] text-muted-foreground">
              <Loader2 className="size-5 animate-spin" />
              正在从沙箱读取文件…
            </div>
          ) : state.error ? (
            <div className="flex h-full flex-col items-center justify-center gap-3 px-8 text-center">
              <CircleAlert className="size-5 text-destructive" />
              <p className="max-w-md text-[12.5px] leading-5 text-destructive">
                {state.error}
              </p>
              <button
                type="button"
                onClick={() => void load()}
                className="cursor-pointer rounded-xl border border-black/[0.09] px-4 py-1.5 text-[12.5px] text-foreground/75 transition hover:border-black/20 hover:text-foreground"
              >
                重试
              </button>
            </div>
          ) : display ? (
            <div className="flex min-h-full font-mono text-[12px] leading-5">
              <div
                aria-hidden
                className="sticky left-0 select-none border-r border-black/[0.05] bg-black/[0.015] px-3 text-right text-muted-foreground/45"
              >
                {lines.map((_, index) => (
                  <div key={index}>{index + 1}</div>
                ))}
              </div>
              <pre className="min-w-0 flex-1 overflow-x-auto px-4 py-3 text-foreground/80 whitespace-pre">
                {rendered}
              </pre>
            </div>
          ) : (
            <div className="flex h-full flex-col items-center justify-center gap-3 text-[12px] text-muted-foreground">
              <FileText className="size-5" />
              文件内容为空
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
