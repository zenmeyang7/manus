"use client"

import { useState } from "react"
import { Check, Copy } from "lucide-react"
import { cn } from "cn"

export function CopyButton({
  text,
  className,
  label = "复制",
}: {
  text: string
  className?: string
  label?: string
}) {
  const [copied, setCopied] = useState(false)

  return (
    <button
      type="button"
      aria-label={label}
      title={label}
      onClick={async () => {
        try {
          await navigator.clipboard.writeText(text)
          setCopied(true)
          window.setTimeout(() => setCopied(false), 1500)
        } catch {
          // 剪贴板不可用时静默忽略
        }
      }}
      className={cn(
        "flex size-6 shrink-0 cursor-pointer items-center justify-center rounded-md text-muted-foreground/60 transition hover:bg-black/[0.06] hover:text-foreground",
        className
      )}
    >
      {copied ? (
        <Check className="size-3.5 text-emerald-600" />
      ) : (
        <Copy className="size-3.5" />
      )}
    </button>
  )
}
