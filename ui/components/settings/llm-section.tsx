"use client"

import { useState } from "react"
import { RotateCw } from "lucide-react"
import { getLlmConfig, updateLlmConfig } from "@/lib/api"
import type { LLMConfig } from "@/lib/types"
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

export function LlmSection() {
  const { data, error, loading, reload } = useApiResource(getLlmConfig)
  const [draft, setDraft] = useState<LLMConfig | null>(null)
  const [saving, setSaving] = useState(false)
  const [feedback, setFeedback] = useState<FeedbackState | null>(null)
  const form = draft ?? (data ? { ...data, api_key: "" } : null)

  if (loading && !form) return <LoadingRow text="正在读取模型配置…" />
  if (error) return <ErrorBox message={error} onRetry={reload} />
  if (!form) return null

  function update<K extends keyof LLMConfig>(key: K, value: LLMConfig[K]) {
    setDraft((current) => ({ ...(current ?? form!), [key]: value }))
  }

  async function handleSubmit(event: React.FormEvent) {
    event.preventDefault()
    if (!form) return
    setSaving(true)
    setFeedback({ state: "pending", message: "正在保存…" })
    try {
      const updated = await updateLlmConfig({
        ...form,
        temperature: Number(form.temperature),
        max_tokens: Number(form.max_tokens),
      })
      setFeedback({ state: "success", message: "模型配置已保存" })
      if (updated && typeof updated === "object") {
        setDraft({ ...updated, api_key: "" })
      }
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
            模型配置
          </h3>
          <p className="mt-0.5 text-[11px] text-muted-foreground">
            配置驱动 Agent 的 OpenAI 兼容接口
          </p>
        </div>
        <Button
          type="button"
          variant="ghost"
          size="icon-sm"
          aria-label="刷新模型配置"
          onClick={reload}
          className="cursor-pointer text-muted-foreground"
        >
          <RotateCw className="size-3.5" />
        </Button>
      </div>

      <Panel className="space-y-4">
        <TextField
          label="Base URL"
          value={form.base_url}
          onChange={(event) => update("base_url", event.target.value)}
          placeholder="https://api.deepseek.com/v1"
          required
        />
        <TextField
          label="API Key"
          type="password"
          autoComplete="off"
          value={form.api_key}
          onChange={(event) => update("api_key", event.target.value)}
          placeholder="留空表示不修改现有 Key"
          hint="API Key 只保存在后端配置文件中，不会回显到前端。"
        />
        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
          <TextField
            label="模型名称"
            value={form.model_name}
            onChange={(event) => update("model_name", event.target.value)}
            placeholder="deepseek-chat"
          />
          <TextField
            label="Temperature"
            type="number"
            min={0}
            max={2}
            step={0.1}
            value={form.temperature}
            onChange={(event) =>
              update("temperature", Number(event.target.value))
            }
          />
        </div>
        <TextField
          label="Max Tokens"
          type="number"
          min={1}
          step={1}
          value={form.max_tokens}
          onChange={(event) => update("max_tokens", Number(event.target.value))}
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
