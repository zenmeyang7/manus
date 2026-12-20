"use client"

import { useState, type ReactNode } from "react"
import {
  CheckCircle2,
  ChevronRight,
  Circle,
  CircleAlert,
  FileText,
  Globe,
  Loader2,
  MessageSquare,
  Search,
  Terminal,
  Wrench,
  XCircle,
} from "lucide-react"
import { cn } from "cn"
import { BrandMark } from "@/components/brand-mark"
import { CopyButton } from "@/components/copy-button"
import { Markdown } from "@/components/markdown"
import { fileDownloadUrl } from "@/lib/api"
import {
  baseName,
  isImageFile,
  requestFilePreview,
} from "@/lib/file-preview"
import { formatEventTime } from "@/lib/events"
import { formatFileSize } from "@/lib/format"
import {
  parseStepResult,
  stringifyPretty,
  toolArgEntries,
  toolArgHint,
  toolCategoryLabel,
  toolFunctionLabel,
  truncate,
} from "@/lib/tool-content"
import type {
  FileInfo,
  PlanStep,
  SessionEvent,
  StepResult,
  StepStatus,
  ToolEvent,
} from "@/lib/types"

/* --------------------------------- 通用 ---------------------------------- */

function SectionLabel({ children }: { children: ReactNode }) {
  return (
    <p className="text-[10px] font-medium tracking-[0.1em] text-muted-foreground/55 uppercase">
      {children}
    </p>
  )
}

function CodeBox({
  children,
  className,
}: {
  children: ReactNode
  className?: string
}) {
  return (
    <pre
      className={cn(
        "mt-1 max-h-72 overflow-auto rounded-lg bg-black/[0.025] p-2.5 font-mono text-[11px] leading-[1.55] whitespace-pre-wrap break-all text-foreground/75",
        className
      )}
    >
      {children}
    </pre>
  )
}

function hostOf(url: string): string {
  try {
    return new URL(url).hostname.replace(/^www\./, "")
  } catch {
    return url
  }
}

/* --------------------------------- 附件 ---------------------------------- */

function FileChip({
  label,
  meta,
  href,
  onClick,
}: {
  label: string
  meta?: string
  href?: string
  onClick?: () => void
}) {
  const classes =
    "flex max-w-full cursor-pointer items-center gap-1.5 rounded-lg border border-black/[0.07] bg-white px-2 py-1.5 text-[11px] text-foreground/70 transition hover:border-black/15 hover:text-foreground"
  const body = (
    <>
      <FileText className="size-3.5 shrink-0 text-muted-foreground" />
      <span className="max-w-[220px] truncate">{label}</span>
      {meta && <span className="shrink-0 text-muted-foreground/60">{meta}</span>}
    </>
  )
  return href ? (
    <a href={href} target="_blank" rel="noreferrer" className={classes}>
      {body}
    </a>
  ) : (
    <button type="button" onClick={onClick} className={classes}>
      {body}
    </button>
  )
}

function AttachmentList({ files }: { files: FileInfo[] }) {
  if (files.length === 0) return null
  return (
    <div className="mt-2 flex flex-wrap gap-1.5">
      {files.map((file) => (
        <FileChip
          key={file.id || file.filename}
          label={file.filename}
          meta={file.size ? formatFileSize(file.size) : undefined}
          href={file.id ? fileDownloadUrl(file.id) : undefined}
        />
      ))}
    </div>
  )
}

/** 步骤结果里以沙箱路径形式给出的附件，点击可在线预览 */
function SandboxPathList({ paths }: { paths: string[] }) {
  if (paths.length === 0) return null
  return (
    <div className="mt-2 flex flex-wrap gap-1.5">
      {paths.map((path) => (
        <FileChip
          key={path}
          label={baseName(path) || path}
          meta={isImageFile(path) ? "图片" : "预览"}
          onClick={() =>
            requestFilePreview({ filepath: path, filename: baseName(path) })
          }
        />
      ))}
    </div>
  )
}

/* --------------------------------- 计划 ---------------------------------- */

function StepIcon({ status }: { status: StepStatus }) {
  if (status === "running") {
    return <Loader2 className="size-3.5 shrink-0 animate-spin text-sky-600" />
  }
  if (status === "completed") {
    return <CheckCircle2 className="size-3.5 shrink-0 text-emerald-600" />
  }
  if (status === "failed") {
    return <XCircle className="size-3.5 shrink-0 text-destructive" />
  }
  return <Circle className="size-3.5 shrink-0 text-muted-foreground/45" />
}

function PlanStepRow({ step }: { step: PlanStep }) {
  return (
    <li className="flex items-start gap-2.5">
      <span className="mt-0.5">
        <StepIcon status={step.status} />
      </span>
      <span
        className={cn(
          "text-[12.5px] leading-5",
          step.status === "completed" && "text-muted-foreground/70",
          step.status === "failed" && "text-destructive",
          step.status === "running" && "font-medium text-foreground/85",
          step.status === "pending" && "text-foreground/65"
        )}
      >
        {step.description || "未命名步骤"}
      </span>
    </li>
  )
}

/**
 * 执行计划。一轮任务里后端会多次下发 plan（创建 / 每步结束后更新 / 完成），
 * 只有最后一份计划默认展开，之前的折叠保留作记录。
 */
function PlanBlock({
  steps,
  latest,
}: {
  steps: PlanStep[]
  latest: boolean
}) {
  const [override, setOverride] = useState<boolean | null>(null)
  const open = override ?? latest

  const done = steps.filter((step) => step.status === "completed").length
  const failed = steps.filter((step) => step.status === "failed").length
  const percent =
    steps.length > 0 ? Math.round(((done + failed) / steps.length) * 100) : 0

  return (
    <div className="overflow-hidden rounded-2xl border border-black/[0.07] bg-white/80 shadow-[0_1px_2px_rgba(0,0,0,0.02)]">
      <button
        type="button"
        onClick={() => setOverride(!open)}
        aria-expanded={open}
        className="flex w-full cursor-pointer items-center gap-3 px-4 py-3 text-left"
      >
        <div className="min-w-0 flex-1">
          <div className="flex items-center justify-between gap-3">
            <span className="text-[10px] font-medium tracking-[0.14em] text-muted-foreground/60 uppercase">
              执行计划{!latest && " · 已更新"}
            </span>
            {steps.length > 0 && (
              <span className="text-[10px] text-muted-foreground/55">
                {done + failed}/{steps.length}
                {failed > 0 && (
                  <span className="text-destructive/80"> · {failed} 失败</span>
                )}
              </span>
            )}
          </div>
          {steps.length > 0 && (
            <div className="mt-2 h-1 overflow-hidden rounded-full bg-black/[0.05]">
              <div
                className="h-full rounded-full bg-foreground/55 transition-[width] duration-500"
                style={{ width: `${percent}%` }}
              />
            </div>
          )}
        </div>
        <ChevronRight
          className={cn(
            "size-3.5 shrink-0 text-muted-foreground/45 transition-transform",
            open && "rotate-90"
          )}
        />
      </button>

      {open &&
        (steps.length === 0 ? (
          <p className="flex items-center gap-2 px-4 pb-3.5 text-[12px] text-muted-foreground">
            <Loader2 className="size-3.5 animate-spin" />
            Agent 正在规划任务…
          </p>
        ) : (
          <ol className="space-y-2 px-4 pb-3.5">
            {steps.map((step) => (
              <PlanStepRow key={step.id} step={step} />
            ))}
          </ol>
        ))}
    </div>
  )
}

/* --------------------------------- 工具 ---------------------------------- */

const TOOL_CATEGORY_ICON: Record<string, typeof Wrench> = {
  browser: Globe,
  search: Search,
  shell: Terminal,
  file: FileText,
  mcp: Wrench,
  a2a: Wrench,
}

function ScreenshotLightbox({
  src,
  onClose,
}: {
  src: string
  onClose: () => void
}) {
  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-label="查看截图"
      className="fixed inset-0 z-50 flex cursor-zoom-out flex-col items-center justify-center gap-3 bg-black/80 p-6"
      onClick={onClose}
    >
      {/* eslint-disable-next-line @next/next/no-img-element */}
      <img
        src={src}
        alt="浏览器截图"
        className="max-h-[88vh] max-w-full rounded-lg object-contain shadow-2xl"
      />
      <p className="text-[12px] text-white/70">点击任意位置关闭</p>
    </div>
  )
}

function ToolResultBody({ event }: { event: ToolEvent }) {
  const [lightbox, setLightbox] = useState(false)
  const content = event.parsed

  if (event.status === "calling") {
    return (
      <p className="flex items-center gap-2 text-[12px] text-muted-foreground">
        <Loader2 className="size-3.5 animate-spin" />
        执行中，等待工具返回…
      </p>
    )
  }

  if (!content) {
    return (
      <p className="text-[12px] text-muted-foreground/70">
        工具没有返回可展示的内容
      </p>
    )
  }

  switch (content.kind) {
    case "browser": {
      const src = fileDownloadUrl(content.screenshot)
      return (
        <div>
          <SectionLabel>页面截图</SectionLabel>
          <button
            type="button"
            onClick={() => setLightbox(true)}
            aria-label="放大截图"
            className="mt-1 block cursor-zoom-in overflow-hidden rounded-lg border border-black/[0.08]"
          >
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img
              src={src}
              alt="浏览器当前页面截图"
              loading="lazy"
              className="max-h-72 bg-black/[0.02] object-contain"
            />
          </button>
          <a
            href={src}
            target="_blank"
            rel="noreferrer"
            className="mt-1.5 inline-block text-[11px] text-muted-foreground/70 underline-offset-2 hover:text-foreground hover:underline"
          >
            打开原图
          </a>
          {lightbox && <ScreenshotLightbox src={src} onClose={() => setLightbox(false)} />}
        </div>
      )
    }
    case "search": {
      if (content.results.length === 0) {
        return <p className="text-[12px] text-muted-foreground/70">没有检索到结果</p>
      }
      return (
        <div>
          <SectionLabel>搜索结果 · {content.results.length}</SectionLabel>
          <ol className="mt-1.5 space-y-2">
            {content.results.map((item, index) => {
              const host = hostOf(item.url)
              // 后端部分搜索源会把标题固定写成 "title"，此时退回展示域名
              const title = !item.title || item.title === "title" ? host : item.title
              const body = (
                <>
                  <span className="text-[10.5px] text-muted-foreground/50">{index + 1}</span>
                  <span className="min-w-0 flex-1">
                    <span className="block truncate text-[12.5px] leading-5 text-foreground/85">
                      {title}
                    </span>
                    <span className="block truncate text-[11px] leading-4 text-muted-foreground/60">
                      {host}
                    </span>
                    {item.snippet && (
                      <span className="mt-0.5 line-clamp-2 block text-[11.5px] leading-[1.55] text-foreground/65">
                        {item.snippet}
                      </span>
                    )}
                  </span>
                </>
              )
              return /^https?:\/\//i.test(item.url) ? (
                <li key={`${item.url}-${index}`}>
                  <a
                    href={item.url}
                    target="_blank"
                    rel="noreferrer"
                    className="flex items-start gap-2.5 rounded-lg px-2 py-1.5 transition hover:bg-black/[0.03]"
                  >
                    {body}
                  </a>
                </li>
              ) : (
                <li
                  key={`${item.url}-${index}`}
                  className="flex items-start gap-2.5 px-2 py-1.5"
                >
                  {body}
                </li>
              )
            })}
          </ol>
        </div>
      )
    }
    case "shell": {
      if (!content.console || content.console.length === 0) {
        return (
          <p className="text-[12px] text-muted-foreground/70">
            没有可展示的终端输出
          </p>
        )
      }
      return (
        <div>
          <SectionLabel>终端输出</SectionLabel>
          <div className="mt-1 overflow-hidden rounded-lg bg-[#1f1f1f] font-mono text-[11.5px] leading-[1.6] text-[#e8e8e3]">
            {content.console.map((record, index) => (
              <div key={index} className="border-b border-white/[0.06] px-3 py-2 last:border-b-0">
                <div className="text-sky-300/90">
                  {record.ps1 && <span className="text-emerald-300/80">{record.ps1} </span>}
                  <span className="text-white/90"> {record.command}</span>
                </div>
                {record.output && (
                  <pre className="mt-1 max-h-64 overflow-auto whitespace-pre-wrap break-all text-[#cfcfc8]">
                    {record.output}
                  </pre>
                )}
              </div>
            ))}
          </div>
        </div>
      )
    }
    case "file": {
      const rawPath = typeof event.args.filepath === "string" ? event.args.filepath : ""
      const path = truncate(rawPath, 200)
      return (
        <div>
          <div className="flex items-center justify-between gap-2">
            <SectionLabel>文件内容{path && ` · ${path}`}</SectionLabel>
            {rawPath && (
              <button
                type="button"
                onClick={() =>
                  requestFilePreview({
                    filepath: rawPath,
                    filename: baseName(rawPath),
                  })
                }
                className="cursor-pointer text-[11px] text-muted-foreground/70 underline-offset-2 hover:text-foreground hover:underline"
              >
                在线预览
              </button>
            )}
          </div>
          <CodeBox className="max-h-80">{content.content || "(空文件)"}</CodeBox>
        </div>
      )
    }
    default:
      return (
        <div>
          <SectionLabel>返回结果</SectionLabel>
          <CodeBox>{stringifyPretty(content.value)}</CodeBox>
        </div>
      )
  }
}

const LONG_ARG_KEYS = new Set([
  "content",
  "javascript",
  "new_str",
  "old_str",
  "text",
  "command",
])

function ToolArgs({ args }: { args: Record<string, unknown> }) {
  const entries = toolArgEntries(args).filter(
    (entry) => entry.key !== "session_id" && entry.value !== ""
  )
  if (entries.length === 0) return null

  return (
    <div>
      <SectionLabel>参数</SectionLabel>
      <dl className="mt-1.5 space-y-1.5">
        {entries.map((entry) => {
          const long =
            LONG_ARG_KEYS.has(entry.key) ||
            entry.value.length > 120 ||
            entry.value.includes("\n")
          return (
            <div key={entry.key} className="flex items-start gap-2 text-[11.5px]">
              <dt className="shrink-0 font-mono text-[10.5px] leading-[1.7] text-muted-foreground/60">
                {entry.key}
              </dt>
              <dd className="min-w-0 flex-1 text-foreground/75">
                {long ? (
                  <CodeBox className="mt-0 max-h-56">{entry.value}</CodeBox>
                ) : (
                  <span className="break-all">{entry.value}</span>
                )}
              </dd>
            </div>
          )
        })}
      </dl>
    </div>
  )
}

/**
 * 工具调用卡片。calling 时展开并显示进行中状态，called 后自动收起，
 * 用户手动展开/收起后不再跟随状态变化。
 */
function ToolBlock({ event }: { event: ToolEvent }) {
  const calling = event.status === "calling"
  const [override, setOverride] = useState<boolean | null>(null)
  const open = override ?? calling

  const Icon = TOOL_CATEGORY_ICON[event.name] ?? Wrench
  const hint = toolArgHint(event.args)

  // 进度通知不是真正的工具调用，用一行提示代替卡片
  if (event.name === "message") {
    return (
      <div className="flex items-start gap-2 px-1 text-[12.5px] leading-5 text-muted-foreground">
        <MessageSquare className="mt-0.5 size-3.5 shrink-0 text-muted-foreground/60" />
        <span className="whitespace-pre-wrap break-words">{hint || "进度通知"}</span>
      </div>
    )
  }

  return (
    <div
      className={cn(
        "overflow-hidden rounded-xl border bg-white/70 transition-colors",
        calling ? "border-sky-500/25" : "border-black/[0.07]"
      )}
    >
      <button
        type="button"
        onClick={() => setOverride(!open)}
        aria-expanded={open}
        className="flex w-full cursor-pointer items-center gap-2 px-3 py-2 text-left text-[12px] text-foreground/75"
      >
        <Icon className="size-3.5 shrink-0 text-muted-foreground" />
        <span className="shrink-0 font-medium">{toolFunctionLabel(event.functionName)}</span>
        {hint && (
          <span className="min-w-0 flex-1 truncate text-[11px] text-muted-foreground/70">
            {truncate(hint, 80)}
          </span>
        )}
        <span
          className={cn(
            "ml-auto shrink-0 rounded-full px-2 py-0.5 text-[10px] font-medium",
            calling ? "bg-sky-500/10 text-sky-700" : "bg-emerald-500/10 text-emerald-700"
          )}
        >
          {calling ? "调用中" : "已完成"}
        </span>
        <ChevronRight
          className={cn(
            "size-3.5 shrink-0 text-muted-foreground/45 transition-transform",
            open && "rotate-90"
          )}
        />
      </button>

      {open && (
        <div className="space-y-2.5 border-t border-black/[0.055] px-3 py-2.5">
          <p className="text-[10.5px] text-muted-foreground/55">
            {toolCategoryLabel(event.name)} · {event.functionName}
          </p>
          <ToolArgs args={event.args} />
          <ToolResultBody event={event} />
        </div>
      )}
    </div>
  )
}

/* --------------------------------- 步骤结果 -------------------------------- */

/**
 * ReactAgent 在提交步骤结果后会再透传一条模型的原始 JSON，
 * 这里折叠成一条记录，而不是当作普通回复展示。
 */
function StepResultBlock({ result }: { result: StepResult }) {
  const [open, setOpen] = useState(false)
  return (
    <div className="rounded-xl border border-black/[0.06] bg-black/[0.015]">
      <button
        type="button"
        onClick={() => setOpen(!open)}
        aria-expanded={open}
        className="flex w-full cursor-pointer items-center gap-2 px-3 py-2 text-left text-[11.5px] text-muted-foreground"
      >
        {result.success ? (
          <CheckCircle2 className="size-3.5 shrink-0 text-emerald-600" />
        ) : (
          <XCircle className="size-3.5 shrink-0 text-destructive" />
        )}
        <span className="shrink-0 font-medium">
          步骤结果记录 · {result.success ? "成功" : "失败"}
        </span>
        <ChevronRight
          className={cn(
            "ml-auto size-3.5 shrink-0 text-muted-foreground/45 transition-transform",
            open && "rotate-90"
          )}
        />
      </button>
      {open && (
        <div className="border-t border-black/[0.05] px-3 py-2.5">
          {result.result ? (
            <Markdown content={result.result} />
          ) : (
            <p className="text-[12px] text-muted-foreground/70">该步骤没有文本结果</p>
          )}
        </div>
      )}
    </div>
  )
}

/* --------------------------------- 消息 ---------------------------------- */

function MessageBlock({
  event,
}: {
  event: Extract<SessionEvent, { kind: "message" }>
}) {
  if (!event.content.trim() && event.attachments.length === 0) return null

  if (event.role === "user") {
    return (
      <div className="flex justify-end">
        <div className="max-w-[85%]">
          {event.content.trim() && (
            <div className="rounded-2xl rounded-br-md bg-black/[0.055] px-4 py-3 text-[14px] leading-6 whitespace-pre-wrap text-foreground/85">
              {event.content}
            </div>
          )}
          <div className="flex justify-end">
            <AttachmentList files={event.attachments} />
          </div>
          <div className="mt-1.5 text-right text-[10px] text-muted-foreground/45">
            {formatEventTime(event.createdAt)}
          </div>
        </div>
      </div>
    )
  }

  if (event.role === "system") {
    return (
      <p className="text-center text-[11px] leading-5 whitespace-pre-wrap text-muted-foreground/60">
        {event.content}
      </p>
    )
  }

  const stepResult = parseStepResult(event.content)
  const attachments = stepResult?.attachments ?? []

  return (
    <div className="group/msg flex gap-3">
      <BrandMark className="mt-0.5 size-6" />
      <div className="min-w-0 flex-1">
        <div className="flex items-center gap-2">
          <span className="text-[10px] font-medium tracking-[0.12em] text-muted-foreground/55 uppercase">
            Manus
          </span>
          {event.content.trim() && (
            <CopyButton
              text={event.content}
              className="-ml-1 size-5 opacity-0 group-hover/msg:opacity-100"
            />
          )}
        </div>
        {stepResult ? (
          <StepResultBlock result={stepResult} />
        ) : (
          event.content.trim() && (
            <div className="mt-1.5">
              <Markdown content={event.content} />
            </div>
          )
        )}
        <SandboxPathList paths={attachments} />
        <AttachmentList files={event.attachments} />
        <div className="mt-1.5 text-[10px] text-muted-foreground/45">
          {formatEventTime(event.createdAt)}
        </div>
      </div>
    </div>
  )
}

/* --------------------------------- 等待/结束 -------------------------------- */

function WaitBlock() {
  return (
    <div className="flex gap-3">
      <BrandMark className="mt-0.5 size-6" />
      <div className="flex-1 rounded-2xl rounded-tl-md border border-amber-500/25 bg-amber-500/[0.05] px-4 py-3">
        <p className="flex items-center gap-2 text-[13px] font-medium text-foreground/85">
          <span className="size-1.5 animate-pulse rounded-full bg-amber-500" />
          Agent 在等待你的回复
        </p>
        <p className="mt-1 text-[12px] leading-5 text-muted-foreground">
          在下方输入框中回答后，任务会继续执行
        </p>
      </div>
    </div>
  )
}

function DoneDivider({ time }: { time: string }) {
  return (
    <div className="flex items-center gap-3 py-1" aria-label="本轮执行结束">
      <span className="h-px flex-1 bg-black/[0.06]" />
      <span className="flex items-center gap-1.5 text-[10.5px] text-muted-foreground/55">
        <CheckCircle2 className="size-3 text-emerald-600/80" />
        本轮执行结束
        {time && <span>· {time}</span>}
      </span>
      <span className="h-px flex-1 bg-black/[0.06]" />
    </div>
  )
}

function EventItem({
  event,
  isLast,
  waiting,
  latestPlanId,
}: {
  event: SessionEvent
  isLast: boolean
  waiting: boolean
  latestPlanId: string | null
}) {
  switch (event.kind) {
    case "message":
      return <MessageBlock event={event} />
    case "plan":
      return <PlanBlock steps={event.steps} latest={event.id === latestPlanId} />
    case "step":
      return (
        <div className="flex items-center gap-2.5 rounded-lg px-1 py-0.5 text-[12px] text-foreground/70">
          <StepIcon status={event.step.status} />
          <span>{event.step.description || "未命名步骤"}</span>
        </div>
      )
    case "tool":
      return <ToolBlock event={event} />
    case "error":
      return (
        <div className="flex items-start gap-2 rounded-xl border border-destructive/20 bg-destructive/[0.04] px-3 py-2.5 text-[12px] leading-5 text-destructive">
          <CircleAlert className="mt-0.5 size-3.5 shrink-0" />
          <span className="whitespace-pre-wrap break-words">{event.message}</span>
        </div>
      )
    case "wait":
      // 历史上的等待在用户回复后不再提示，只强调当前这一次
      return isLast && waiting ? <WaitBlock /> : null
    case "done":
      return <DoneDivider time={formatEventTime(event.createdAt)} />
  }
}

export function SessionTimeline({
  events,
  waiting = false,
}: {
  events: SessionEvent[]
  waiting?: boolean
}) {
  let latestPlanId: string | null = null
  for (let index = events.length - 1; index >= 0; index -= 1) {
    if (events[index].kind === "plan") {
      latestPlanId = events[index].id
      break
    }
  }

  return (
    <>
      {events.map((event, index) => (
        <EventItem
          key={event.id}
          event={event}
          isLast={index === events.length - 1}
          waiting={waiting}
          latestPlanId={latestPlanId}
        />
      ))}
    </>
  )
}
