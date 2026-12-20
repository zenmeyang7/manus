"use client"

import { Suspense } from "react"
import { LeftPanel } from "@/components/left-panel"
import { SessionProvider } from "@/components/session-provider"
import { SettingsGear } from "@/components/settings/settings-gear"
import { SidebarInset, SidebarProvider } from "@/components/ui/sidebar"

function SidebarFallback() {
  return (
    <div
      aria-hidden
      className="hidden w-64 shrink-0 border-r border-sidebar-border/80 bg-sidebar md:block"
    >
      <div className="px-3 pt-3">
        <div className="size-8 rounded-md bg-black/[0.035]" />
      </div>
      <div className="px-3 py-3">
        <div className="h-10 rounded-xl border border-black/[0.06] bg-white" />
      </div>
      <div className="space-y-1.5 px-3">
        {Array.from({ length: 5 }).map((_, index) => (
          <div
            key={index}
            className="h-12 rounded-xl bg-black/[0.025]"
          />
        ))}
      </div>
    </div>
  )
}

export function AppShell({ children }: { children: React.ReactNode }) {
  return (
    <SessionProvider>
      <SidebarProvider>
        <Suspense fallback={<SidebarFallback />}>
          <LeftPanel />
        </Suspense>
        <SidebarInset className="relative h-svh min-h-0 overflow-hidden bg-[#fbfbf9]">
          {children}
          <SettingsGear />
        </SidebarInset>
      </SidebarProvider>
    </SessionProvider>
  )
}
