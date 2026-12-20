"use client"

import { useState } from "react"
import { Settings } from "lucide-react"
import { SettingsSheet } from "@/components/settings/settings-sheet"

export function SettingsGear() {
  const [open, setOpen] = useState(false)

  return (
    <>
      <button
        type="button"
        aria-label="打开设置"
        onClick={() => setOpen(true)}
        className="fixed top-4 right-4 z-20 flex size-9 cursor-pointer items-center justify-center rounded-full border border-black/[0.06] bg-white/80 text-muted-foreground shadow-[0_1px_3px_rgba(0,0,0,0.05)] backdrop-blur transition hover:bg-white hover:text-foreground md:top-5 md:right-6"
      >
        <Settings className="size-4" />
      </button>
      <SettingsSheet open={open} onOpenChange={setOpen} />
    </>
  )
}
