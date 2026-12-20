"use client"

import { useEffect, useRef, useState } from "react"
import {
  ArrowUp,
  CircleAlert,
  FileText,
  Loader2,
  Paperclip,
  X,
} from "lucide-react"
import { cn } from "cn"
import { uploadFile } from "@/lib/api"
import { formatFileSize, newId } from "@/lib/format"
import type { FileInfo } from "@/lib/types"

type Attachment = FileInfo & {
  localId: string
  uploading?: boolean
  error?: string
}

type ComposerProps = {
  value: string
  onValueChange: (value: string) => void
  onSubmit: (text: string, attachments: FileInfo[]) => void
  placeholder?: string
  className?: string
  compact?: boolean
  busy?: boolean
  textareaRef?: React.RefObject<HTMLTextAreaElement | null>
}

function toFileInfo(attachment: Attachment): FileInfo {
  return {
    id: attachment.id,
    filename: attachment.filename,
    filepath: attachment.filepath,
    key: attachment.key,
    extension: attachment.extension,
    mime_type: attachment.mime_type,
    size: attachment.size,
  }
}

export function Composer({
  value,
  onValueChange,
  onSubmit,
  placeholder = "分配一个任务或提问任何问题...",
  className,
  compact = false,
  busy = false,
  textareaRef,
}: ComposerProps) {
  const internalRef = useRef<HTMLTextAreaElement>(null)
  const ref = textareaRef ?? internalRef
  const fileInputRef = useRef<HTMLInputElement>(null)
  const [attachments, setAttachments] = useState<Attachment[]>([])
  const [dragging, setDragging] = useState(false)

  useEffect(() => {
    const element = ref.current
    if (!element) return
    element.style.height = "auto"
    const max = compact ? 160 : 220
    element.style.height = `${Math.min(element.scrollHeight, max)}px`
  }, [value, ref, compact])

  function uploadFiles(files: FileList | File[]) {
    Array.from(files).forEach((file) => {
      const localId = newId()
      setAttachments((current) => [
        ...current,
        {
          id: localId,
          localId,
          filename: file.name,
          filepath: "",
          key: "",
          extension: "",
          mime_type: file.type,
          size: file.size,
          uploading: true,
        },
      ])

      uploadFile(file)
        .then((info) => {
          setAttachments((current) =>
            current.map((item) =>
              item.localId === localId
                ? { ...info, localId, uploading: false }
                : item
            )
          )
        })
        .catch((error: unknown) => {
          setAttachments((current) =>
            current.map((item) =>
              item.localId === localId
                ? {
                    ...item,
                    uploading: false,
                    error:
                      error instanceof Error ? error.message : "文件上传失败",
                  }
                : item
            )
          )
        })
    })
  }

  const uploading = attachments.some((item) => item.uploading)
  const canSubmit = value.trim().length > 0 && !uploading && !busy

  function submit() {
    if (!canSubmit) return
    const files = attachments
      .filter((item) => !item.uploading && !item.error)
      .map(toFileInfo)
    onSubmit(value.trim(), files)
    onValueChange("")
    setAttachments([])
  }

  return (
    <form
      onSubmit={(event) => {
        event.preventDefault()
        submit()
      }}
      onDragOver={(event) => {
        event.preventDefault()
        setDragging(true)
      }}
      onDragLeave={(event) => {
        if (event.currentTarget.contains(event.relatedTarget as Node | null)) {
          return
        }
        setDragging(false)
      }}
      onDrop={(event) => {
        event.preventDefault()
        setDragging(false)
        if (event.dataTransfer.files.length > 0) {
          uploadFiles(event.dataTransfer.files)
        }
      }}
      className={cn(
        "relative rounded-[22px] border border-black/[0.08] bg-white shadow-[0_2px_24px_rgba(15,15,15,0.045)] transition-colors focus-within:border-black/[0.14]",
        dragging && "border-black/20 bg-black/[0.015]",
        className
      )}
    >
      {attachments.length > 0 && (
        <div className="flex flex-wrap gap-1.5 px-3 pt-3">
          {attachments.map((attachment) => (
            <div
              key={attachment.localId}
              className={cn(
                "flex max-w-full items-center gap-1.5 rounded-lg border border-black/[0.07] bg-[#fafaf8] px-2 py-1.5 text-[11px]",
                attachment.error && "border-destructive/30 bg-destructive/5"
              )}
            >
              {attachment.uploading ? (
                <Loader2 className="size-3.5 shrink-0 animate-spin text-muted-foreground" />
              ) : attachment.error ? (
                <CircleAlert className="size-3.5 shrink-0 text-destructive" />
              ) : (
                <FileText className="size-3.5 shrink-0 text-muted-foreground" />
              )}
              <span className="max-w-[160px] truncate text-foreground/80">
                {attachment.filename}
              </span>
              <span className="shrink-0 text-muted-foreground/70">
                {attachment.error
                  ? attachment.error
                  : attachment.uploading
                    ? "上传中"
                    : formatFileSize(attachment.size)}
              </span>
              <button
                type="button"
                aria-label={`移除 ${attachment.filename}`}
                onClick={() =>
                  setAttachments((current) =>
                    current.filter(
                      (item) => item.localId !== attachment.localId
                    )
                  )
                }
                className="ml-0.5 rounded-sm p-0.5 text-muted-foreground/60 transition hover:bg-black/5 hover:text-foreground"
              >
                <X className="size-3" />
              </button>
            </div>
          ))}
        </div>
      )}

      <textarea
        ref={ref}
        value={value}
        onChange={(event) => onValueChange(event.target.value)}
        onKeyDown={(event) => {
          if (
            event.key === "Enter" &&
            !event.shiftKey &&
            !event.nativeEvent.isComposing
          ) {
            event.preventDefault()
            submit()
          }
        }}
        rows={compact ? 1 : 2}
        placeholder={placeholder}
        className={cn(
          "block w-full resize-none bg-transparent px-4 pt-4 text-[15px] leading-6 text-foreground outline-none placeholder:text-muted-foreground/60",
          compact ? "min-h-7" : "min-h-[60px]"
        )}
      />

      <div className="flex items-center justify-between gap-2 px-2.5 pb-2.5 pt-1">
        <div className="flex items-center gap-1">
          <button
            type="button"
            aria-label="上传附件"
            onClick={() => fileInputRef.current?.click()}
            className="flex size-8 items-center justify-center rounded-full text-muted-foreground transition hover:bg-black/[0.05] hover:text-foreground"
          >
            <Paperclip className="size-4" />
          </button>
          <input
            ref={fileInputRef}
            type="file"
            multiple
            className="hidden"
            onChange={(event) => {
              if (event.target.files && event.target.files.length > 0) {
                uploadFiles(event.target.files)
              }
              event.target.value = ""
            }}
          />
        </div>

        <button
          type="submit"
          aria-label="发送"
          disabled={!canSubmit}
          className={cn(
            "flex size-8 items-center justify-center rounded-full transition",
            canSubmit
              ? "bg-primary text-primary-foreground hover:opacity-85"
              : "cursor-not-allowed bg-black/[0.045] text-muted-foreground/50"
          )}
        >
          {uploading || busy ? (
            <Loader2 className="size-4 animate-spin" />
          ) : (
            <ArrowUp className="size-4" />
          )}
        </button>
      </div>
    </form>
  )
}
