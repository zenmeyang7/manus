"use client"

import { Check, CircleAlert, Loader2, RotateCw } from "lucide-react"
import { cn } from "cn"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"

export function Panel({
  className,
  children,
}: {
  className?: string
  children: React.ReactNode
}) {
  return (
    <div
      className={cn(
        "rounded-2xl border border-black/[0.07] bg-white p-4 shadow-[0_1px_2px_rgba(0,0,0,0.02)]",
        className
      )}
    >
      {children}
    </div>
  )
}

export function Field({
  label,
  hint,
  className,
  children,
}: {
  label: string
  hint?: string
  className?: string
  children: React.ReactNode
}) {
  return (
    <label className={cn("flex flex-col gap-1.5", className)}>
      <span className="text-[11.5px] font-medium text-foreground/75">
        {label}
      </span>
      {children}
      {hint && (
        <span className="text-[10.5px] leading-4 text-muted-foreground/70">
          {hint}
        </span>
      )}
    </label>
  )
}

export function TextField({
  label,
  hint,
  className,
  ...props
}: { label: string; hint?: string } & React.ComponentProps<"input">) {
  return (
    <Field label={label} hint={hint} className={className}>
      <Input
        {...props}
        className="h-9 rounded-lg border-black/[0.09] bg-[#fbfbf9] px-2.5 text-[12.5px] shadow-none focus-visible:bg-white"
      />
    </Field>
  )
}

export function SelectField({
  label,
  hint,
  className,
  children,
  ...props
}: {
  label: string
  hint?: string
} & React.ComponentProps<"select">) {
  return (
    <Field label={label} hint={hint} className={className}>
      <select
        {...props}
        className="h-9 w-full rounded-lg border border-black/[0.09] bg-[#fbfbf9] px-2.5 text-[12.5px] text-foreground outline-none focus:border-ring"
      >
        {children}
      </select>
    </Field>
  )
}

export function Toggle({
  checked,
  onChange,
  disabled,
  label,
}: {
  checked: boolean
  onChange: (checked: boolean) => void
  disabled?: boolean
  label: string
}) {
  return (
    <button
      type="button"
      role="switch"
      aria-checked={checked}
      aria-label={label}
      disabled={disabled}
      onClick={() => onChange(!checked)}
      className={cn(
        "relative h-5 w-9 shrink-0 rounded-full border transition-colors",
        checked ? "border-primary bg-primary" : "border-black/10 bg-black/[0.08]",
        disabled && "cursor-not-allowed opacity-50"
      )}
    >
      <span
        className={cn(
          "absolute top-0.5 size-3.5 rounded-full bg-white shadow-sm transition-all",
          checked ? "left-[18px]" : "left-0.5"
        )}
      />
    </button>
  )
}

export function Badge({
  children,
  className,
}: {
  children: React.ReactNode
  className?: string
}) {
  return (
    <span
      className={cn(
        "inline-flex items-center rounded-md bg-black/[0.045] px-1.5 py-0.5 text-[10px] font-medium text-muted-foreground",
        className
      )}
    >
      {children}
    </span>
  )
}

export function Feedback({
  state,
  message,
}: {
  state: "success" | "error" | "pending"
  message: string
}) {
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1.5 text-[11px]",
        state === "error" && "text-destructive",
        state === "success" && "text-emerald-600",
        state === "pending" && "text-muted-foreground"
      )}
    >
      {state === "pending" ? (
        <Loader2 className="size-3.5 animate-spin" />
      ) : state === "error" ? (
        <CircleAlert className="size-3.5" />
      ) : (
        <Check className="size-3.5" />
      )}
      {message}
    </span>
  )
}

export function LoadingRow({ text = "加载中…" }: { text?: string }) {
  return (
    <div className="flex items-center gap-2 py-10 text-[12px] text-muted-foreground">
      <Loader2 className="size-4 animate-spin" />
      {text}
    </div>
  )
}

export function ErrorBox({
  message,
  onRetry,
}: {
  message: string
  onRetry?: () => void
}) {
  return (
    <div className="flex flex-col gap-3 rounded-xl border border-destructive/20 bg-destructive/[0.04] px-4 py-3">
      <div className="flex items-start gap-2 text-[12px] leading-5 text-destructive">
        <CircleAlert className="mt-0.5 size-4 shrink-0" />
        <span>{message}</span>
      </div>
      {onRetry && (
        <Button
          type="button"
          variant="outline"
          size="sm"
          onClick={onRetry}
          className="w-fit cursor-pointer gap-1.5"
        >
          <RotateCw className="size-3.5" />
          重新加载
        </Button>
      )}
    </div>
  )
}

export function EmptyBox({ children }: { children: React.ReactNode }) {
  return (
    <div className="rounded-xl border border-dashed border-black/[0.09] px-4 py-8 text-center text-[11.5px] leading-5 text-muted-foreground/70">
      {children}
    </div>
  )
}
