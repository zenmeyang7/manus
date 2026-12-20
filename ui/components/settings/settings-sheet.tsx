"use client"

import { useState } from "react"
import {
  Activity,
  Bot,
  KeyRound,
  PlugZap,
  Wrench,
} from "lucide-react"
import { cn } from "cn"
import { A2aSection } from "@/components/settings/a2a-section"
import { AgentSection } from "@/components/settings/agent-section"
import { LlmSection } from "@/components/settings/llm-section"
import { McpSection } from "@/components/settings/mcp-section"
import { StatusSection } from "@/components/settings/status-section"
import {
  Sheet,
  SheetContent,
  SheetDescription,
  SheetHeader,
  SheetTitle,
} from "@/components/ui/sheet"

const TABS = [
  { id: "llm", label: "模型", icon: KeyRound },
  { id: "agent", label: "Agent", icon: Bot },
  { id: "mcp", label: "工具", icon: Wrench },
  { id: "a2a", label: "A2A", icon: PlugZap },
  { id: "status", label: "状态", icon: Activity },
] as const

type TabId = (typeof TABS)[number]["id"]

export function SettingsSheet({
  open,
  onOpenChange,
}: {
  open: boolean
  onOpenChange: (open: boolean) => void
}) {
  const [tab, setTab] = useState<TabId>("llm")

  return (
    <Sheet open={open} onOpenChange={onOpenChange}>
      <SheetContent
        side="right"
        className="gap-0 bg-[#fbfbf9] p-0 data-[side=right]:w-full data-[side=right]:sm:max-w-[600px]"
      >
        <SheetHeader className="border-b border-black/[0.06] px-5 py-4 pr-14">
          <SheetTitle className="text-[15px] font-medium">设置</SheetTitle>
          <SheetDescription className="text-[11.5px]">
            配置模型、Agent 行为与可调用的工具服务
          </SheetDescription>
        </SheetHeader>

        <div className="flex shrink-0 gap-0.5 overflow-x-auto border-b border-black/[0.06] px-3 py-2 [scrollbar-width:none] [&::-webkit-scrollbar]:hidden">
          {TABS.map((item) => {
            const Icon = item.icon
            const active = tab === item.id
            return (
              <button
                key={item.id}
                type="button"
                onClick={() => setTab(item.id)}
                className={cn(
                  "flex shrink-0 cursor-pointer items-center gap-1.5 rounded-lg px-2.5 py-1.5 text-[11.5px] font-medium transition-colors",
                  active
                    ? "bg-black/[0.06] text-foreground"
                    : "text-muted-foreground hover:bg-black/[0.035] hover:text-foreground"
                )}
              >
                <Icon className="size-3.5" />
                {item.label}
              </button>
            )
          })}
        </div>

        <div className="min-h-0 flex-1 overflow-y-auto px-5 py-5">
          {tab === "llm" && <LlmSection />}
          {tab === "agent" && <AgentSection />}
          {tab === "mcp" && <McpSection />}
          {tab === "a2a" && <A2aSection />}
          {tab === "status" && <StatusSection />}
        </div>
      </SheetContent>
    </Sheet>
  )
}
