import { cn } from "cn"

export function BrandMark({ className }: { className?: string }) {
  return (
    <span
      className={cn(
        "flex size-7 shrink-0 items-center justify-center rounded-[8px] bg-gradient-to-br from-neutral-700 to-neutral-950 text-white shadow-[0_1px_2px_rgba(0,0,0,0.18)]",
        className
      )}
    >
      <svg viewBox="0 0 24 24" fill="none" className="size-3.5" aria-hidden>
        <path
          d="M5.5 18V6.8L12 13l6.5-6.2V18"
          stroke="currentColor"
          strokeWidth="2.2"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
      </svg>
    </span>
  )
}
