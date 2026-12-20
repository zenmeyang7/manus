"use client"

import { memo, type ReactNode } from "react"
import ReactMarkdown, { type Components } from "react-markdown"
import remarkGfm from "remark-gfm"
import { cn } from "cn"
import { CopyButton } from "@/components/copy-button"

function nodeText(node: unknown): string {
  if (typeof node === "string" || typeof node === "number") return String(node)
  if (Array.isArray(node)) return node.map(nodeText).join("")
  if (node && typeof node === "object" && "props" in (node as object)) {
    return nodeText((node as { props: { children?: unknown } }).props.children)
  }
  return ""
}

type HastElement = {
  tagName?: string
  properties?: { className?: unknown }
  children?: unknown
}

function isHastElement(value: unknown): value is HastElement {
  return typeof value === "object" && value !== null && "type" in (value as object)
}

function classList(value: unknown): string[] {
  if (Array.isArray(value)) return value.filter((item): item is string => typeof item === "string")
  if (typeof value === "string") return value.split(/\s+/).filter(Boolean)
  return []
}

/** 代码块：语言、行数与复制按钮。文本直接取自语法树，避免从子节点里反推 */
function CodeBlock({ node }: { node?: unknown; children?: ReactNode }) {
  const root = node as { children?: unknown } | undefined
  const codeNode = Array.isArray(root?.children)
    ? (root.children.find(isHastElement) as HastElement | undefined)
    : undefined
  const language = classList(codeNode?.properties?.className)
    .find((item) => item.startsWith("language-"))
    ?.slice("language-".length)
  const text = nodeText(codeNode?.children).replace(/\n$/, "")
  const lines = text ? text.split("\n").length : 0

  return (
    <div className="group/code my-3 overflow-hidden rounded-xl border border-black/[0.08] bg-[#1f1f1f]">
      <div className="flex items-center gap-2 border-b border-white/10 px-3 py-1.5">
        <span className="text-[11px] font-medium text-white/55">{language || "文本"}</span>
        {lines > 0 && (
          <span className="text-[11px] text-white/35">{lines} 行</span>
        )}
        <CopyButton text={text} className="ml-auto hover:bg-white/10 hover:text-white" />
      </div>
      <pre className="max-h-[480px] overflow-auto px-3.5 py-3 text-[12.5px] leading-5 text-[#e8e8e3]">
        <code className="font-mono">{text}</code>
      </pre>
    </div>
  )
}

const components: Components = {
  a: ({ href, children }) => (
    <a
      href={href}
      target="_blank"
      rel="noreferrer noopener"
      className="break-all text-sky-700 underline decoration-sky-700/30 underline-offset-2 transition hover:decoration-sky-700"
    >
      {children}
    </a>
  ),
  pre: ({ node }) => <CodeBlock node={node} />,
  code: ({ className, children }) => (
    <code
      className={cn(
        "rounded-md bg-black/[0.055] px-1.5 py-0.5 font-mono text-[0.86em] text-foreground/85",
        className
      )}
    >
      {children}
    </code>
  ),
  p: ({ children }) => <p className="my-3 leading-7 first:mt-0 last:mb-0">{children}</p>,
  h1: ({ children }) => <h1 className="mt-6 mb-3 text-[20px] leading-8 font-semibold first:mt-0">{children}</h1>,
  h2: ({ children }) => <h2 className="mt-6 mb-3 text-[18px] leading-7 font-semibold first:mt-0">{children}</h2>,
  h3: ({ children }) => <h3 className="mt-5 mb-2 text-[15.5px] leading-6 font-semibold first:mt-0">{children}</h3>,
  h4: ({ children }) => <h4 className="mt-4 mb-2 text-[14px] leading-6 font-semibold first:mt-0">{children}</h4>,
  h5: ({ children }) => <h5 className="mt-4 mb-2 text-[13.5px] leading-6 font-medium first:mt-0">{children}</h5>,
  h6: ({ children }) => <h6 className="mt-4 mb-2 text-[13px] leading-6 font-medium first:mt-0">{children}</h6>,
  ul: ({ children }) => <ul className="my-3 list-disc space-y-1.5 pl-6">{children}</ul>,
  ol: ({ children }) => <ol className="my-3 list-decimal space-y-1.5 pl-6">{children}</ol>,
  li: ({ children }) => <li className="leading-7">{children}</li>,
  blockquote: ({ children }) => (
    <blockquote className="my-3 border-l-2 border-black/10 pl-4 text-foreground/70">
      {children}
    </blockquote>
  ),
  hr: () => <hr className="my-5 border-black/10" />,
  table: ({ children }) => (
    <div className="my-3 overflow-x-auto rounded-xl border border-black/[0.08]">
      <table className="w-full border-collapse text-[13px]">{children}</table>
    </div>
  ),
  th: ({ children }) => (
    <th className="border-b border-black/[0.08] bg-black/[0.025] px-3 py-2 text-left font-medium whitespace-nowrap">
      {children}
    </th>
  ),
  td: ({ children }) => (
    <td className="border-b border-black/[0.06] px-3 py-2 align-top last:border-b-0">{children}</td>
  ),
  img: ({ src, alt }) => (
    // eslint-disable-next-line @next/next/no-img-element
    <img src={typeof src === "string" ? src : undefined} alt={alt ?? ""} className="my-3 max-w-full rounded-lg" />
  ),
  input: ({ checked }) => (
    <input type="checkbox" checked={checked ?? false} readOnly disabled className="mr-1.5 size-3.5 align-middle accent-black/70" />
  ),
}

/** 助手消息的 Markdown 渲染（GFM：表格、任务列表、删除线、自动链接） */
export const Markdown = memo(function Markdown({ content }: { content: string }) {
  return (
    <div className="min-w-0 break-words text-[14px] text-foreground/85">
      <ReactMarkdown remarkPlugins={[remarkGfm]} components={components}>
        {content}
      </ReactMarkdown>
    </div>
  )
})
