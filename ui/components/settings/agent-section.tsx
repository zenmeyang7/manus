"use client"

import { useState } from "react"
import { RotateCw } from "lucide-react"
import { getAgentConfig, updateAgentConfig } from "@/lib/api"
import type { AgentConfig } from "@/lib/types"
import { Button } from "@/components/ui/button"
import {
  ErrorBox,
  Feedback,
  LoadingRow,
  Panel,
  TextField,
} from "@/components/settings/fields"
import { useApiResource } from "@/components/settings/use-api-resource"

type FeedbackState = {
  state: "success" | "error" | "pending"
  message: string
}

export function AgentSection() {
  const { data, error, loading, reload } = useApiResource(getAgentConfig)
  const [draft, setDraft] = useState<AgentConfig | null>(null)
  const [saving, setSaving] = useState(false)
  const [feedback, setFeedback] = useState<FeedbackState | null>(null)
  const form = draft ?? data

  if (loading && !form) return <LoadingRow text="正在读取 Agent 配置…" />
  if (error) return <ErrorBox message={error} onRetry={reload} />
  if (!form) return null

  function update<K extends keyof AgentConfig>(key: K, value: AgentConfig[K]) {
    setDraft((current) => ({ ...(current ?? form!), [key]: value }))
  }

  async function handleSubmit(event: React.FormEvent) {
    event.preventDefault()
    if (!form) return
    setSaving(true)
    setFeedback({ state: "pending", message: "正在保存…" })
    try {
      const updated = await updateAgentConfig({
        ...form,
        max_iteration: Number(form.max_iteration),
        max_retries: Number(form.max_retries),
        max_search_results: Number(form.max_search_results),
      })
      setFeedback({ state: "success", message: "Agent 配置已保存" })
      if (updated && typeof updated === "object") setDraft(updated)
    } catch (reason: unknown) {
      setFeedback({
        state: "error",
        message: reason instanceof Error ? reason.message : "保存失败",
      })
    } finally {
      setSaving(false)
    }
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-4">
      <div className="flex items-start justify-between gap-4">
        <div>
          <h3 className="text-[13px] font-medium text-foreground/85">
            Agent 配置
          </h3>
          <p className="mt-0.5 text-[11px] text-muted-foreground">
            控制任务执行的最大轮次、重试次数与搜索结果数量
          </p>
        </div>
        <Button
          type="button"
          variant="ghost"
          size="icon-sm"
          aria-label="刷新 Agent 配置"
          onClick={reload}
          className="cursor-pointer text-muted-foreground"
        >
          <RotateCw className="size-3.5" />
        </Button>
      </div>

      <Panel className="space-y-4">
        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
          <TextField
            label="最大执行轮次"
            type="number"
            min={1}
            max={999}
            step={1}
            value={form.max_iteration}
            onChange={(event) =>
              update("max_iteration", Number(event.target.value))
            }
            hint="单次任务中 Agent 最多进行的迭代次数"
          />
          <TextField
            label="最大重试次数"
            type="number"
            min={4}
            max={9}
            step={1}
            value={form.max_retries}
            onChange={(event) =>
              update("max_retries", Number(event.target.value))
            }
            hint="工具或模型调用失败后的重试上限（4 - 9）"
          />
        </div>
        <TextField
          label="搜索结果数量"
          type="number"
          min={2}
          max={29}
          step={1}
          value={form.max_search_results}
          onChange={(event) =>
            update("max_search_results", Number(event.target.value))
          }
          hint="每次搜索返回的结果条数"
        />
      </Panel>

      <div className="flex items-center justify-between gap-3">
        <div>{feedback && <Feedback {...feedback} />}</div>
        <Button
          type="submit"
          disabled={saving}
          className="cursor-pointer px-4"
        >
          {saving ? "保存中…" : "保存配置"}
        </Button>
      </div>
    </form>
  )
}
