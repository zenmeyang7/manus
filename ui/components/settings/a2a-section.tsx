"use client"

import { useState } from "react"
import { Plus, RotateCw, Trash2, X, Zap } from "lucide-react"
import {
  createA2AServer,
  deleteA2AServer,
  getA2AServers,
  setA2AServerEnabled,
} from "@/lib/api"
import type { A2AServer } from "@/lib/types"
import { Button } from "@/components/ui/button"
import {
  Badge,
  EmptyBox,
  ErrorBox,
  Feedback,
  LoadingRow,
  Panel,
  TextField,
  Toggle,
} from "@/components/settings/fields"
import { useApiResource } from "@/components/settings/use-api-resource"

type FeedbackState = {
  state: "success" | "error" | "pending"
  message: string
}

export function A2aSection() {
  const { data, setData, error, loading, reload } =
    useApiResource(getA2AServers)
  const [showForm, setShowForm] = useState(false)
  const [baseUrl, setBaseUrl] = useState("")
  const [saving, setSaving] = useState(false)
  const [busy, setBusy] = useState<string | null>(null)
  const [feedback, setFeedback] = useState<FeedbackState | null>(null)

  const servers = data ?? []

  async function handleToggle(server: A2AServer) {
    const next = !server.enabled
    setBusy(server.id)
    setData((current) =>
      current
        ? current.map((item) =>
            item.id === server.id ? { ...item, enabled: next } : item
          )
        : current
    )
    try {
      await setA2AServerEnabled(server.id, next)
      setFeedback({
        state: "success",
        message: `${server.server_name} 已${next ? "启用" : "停用"}`,
      })
    } catch (reason: unknown) {
      setData((current) =>
        current
          ? current.map((item) =>
              item.id === server.id
                ? { ...item, enabled: server.enabled }
                : item
            )
          : current
      )
      setFeedback({
        state: "error",
        message: reason instanceof Error ? reason.message : "状态更新失败",
      })
    } finally {
      setBusy(null)
    }
  }

  async function handleDelete(server: A2AServer) {
    if (!window.confirm(`确定删除 A2A 服务「${server.server_name}」吗？`)) return
    setBusy(server.id)
    try {
      await deleteA2AServer(server.id)
      setData((current) =>
        current ? current.filter((item) => item.id !== server.id) : current
      )
      setFeedback({ state: "success", message: "A2A 服务已删除" })
    } catch (reason: unknown) {
      setFeedback({
        state: "error",
        message: reason instanceof Error ? reason.message : "删除失败",
      })
    } finally {
      setBusy(null)
    }
  }

  async function handleCreate(event: React.FormEvent) {
    event.preventDefault()
    if (!baseUrl.trim()) return
    setSaving(true)
    setFeedback({ state: "pending", message: "正在连接 A2A 服务…" })
    try {
      await createA2AServer(baseUrl.trim())
      setFeedback({ state: "success", message: "A2A 服务已添加" })
      setBaseUrl("")
      setShowForm(false)
      reload()
    } catch (reason: unknown) {
      setFeedback({
        state: "error",
        message: reason instanceof Error ? reason.message : "添加失败",
      })
    } finally {
      setSaving(false)
    }
  }

  return (
    <div className="space-y-4">
      <div className="flex items-start justify-between gap-4">
        <div>
          <h3 className="text-[13px] font-medium text-foreground/85">
            A2A Agent
          </h3>
          <p className="mt-0.5 text-[11px] text-muted-foreground">
            连接支持 Agent2Agent 协议的远程 Agent
          </p>
        </div>
        <div className="flex items-center gap-1">
          <Button
            type="button"
            variant="ghost"
            size="icon-sm"
            aria-label="刷新 A2A 列表"
            onClick={reload}
            className="cursor-pointer text-muted-foreground"
          >
            <RotateCw className="size-3.5" />
          </Button>
          <Button
            type="button"
            variant="outline"
            size="sm"
            onClick={() => setShowForm((value) => !value)}
            className="cursor-pointer gap-1"
          >
            {showForm ? <X className="size-3.5" /> : <Plus className="size-3.5" />}
            {showForm ? "取消" : "添加"}
          </Button>
        </div>
      </div>

      {showForm && (
        <Panel>
          <form onSubmit={handleCreate} className="space-y-3">
            <TextField
              label="Agent Base URL"
              value={baseUrl}
              onChange={(event) => setBaseUrl(event.target.value)}
              placeholder="https://example.com/agent"
              required
            />
            <div className="flex items-center justify-between gap-3">
              <div>
                {feedback && feedback.state !== "success" && (
                  <Feedback {...feedback} />
                )}
              </div>
              <Button
                type="submit"
                disabled={saving}
                className="cursor-pointer px-4"
              >
                {saving ? "连接中…" : "添加 Agent"}
              </Button>
            </div>
          </form>
        </Panel>
      )}

      {loading && !data ? (
        <LoadingRow text="正在读取 A2A Agent…" />
      ) : error ? (
        <ErrorBox message={error} onRetry={reload} />
      ) : servers.length === 0 ? (
        <EmptyBox>
          还没有连接 A2A Agent
          <br />
          添加一个支持 A2A 协议的服务地址
        </EmptyBox>
      ) : (
        <div className="space-y-2">
          {servers.map((server) => (
            <div
              key={server.id || server.server_name}
              className="flex items-start gap-3 rounded-xl border border-black/[0.06] bg-white p-3"
            >
              <div className="mt-0.5 flex size-8 shrink-0 items-center justify-center rounded-lg bg-black/[0.045] text-muted-foreground">
                <Zap className="size-4" />
              </div>
              <div className="min-w-0 flex-1">
                <div className="flex flex-wrap items-center gap-1.5">
                  <span className="truncate text-[12.5px] font-medium text-foreground/85">
                    {server.server_name}
                  </span>
                  {server.streaming && <Badge>流式</Badge>}
                  {server.push_notifications && <Badge>推送</Badge>}
                </div>
                {server.description && (
                  <p className="mt-1 line-clamp-2 text-[11px] leading-4 text-muted-foreground/75">
                    {server.description}
                  </p>
                )}
                {(server.input_mode.length > 0 ||
                  server.output_mode.length > 0) && (
                  <div className="mt-1.5 flex flex-wrap gap-1">
                    {server.input_mode.map((mode) => (
                      <Badge key={`in-${mode}`}>输入 · {mode}</Badge>
                    ))}
                    {server.output_mode.map((mode) => (
                      <Badge key={`out-${mode}`}>输出 · {mode}</Badge>
                    ))}
                  </div>
                )}
              </div>
              <div className="flex shrink-0 items-center gap-1">
                <Toggle
                  checked={server.enabled}
                  onChange={() => handleToggle(server)}
                  disabled={busy === server.id}
                  label={`${server.enabled ? "停用" : "启用"} ${server.server_name}`}
                />
                <Button
                  type="button"
                  variant="ghost"
                  size="icon-sm"
                  aria-label={`删除 ${server.server_name}`}
                  disabled={busy === server.id}
                  onClick={() => handleDelete(server)}
                  className="cursor-pointer text-muted-foreground hover:text-destructive"
                >
                  <Trash2 className="size-3.5" />
                </Button>
              </div>
            </div>
          ))}
        </div>
      )}

      {feedback && !showForm && (
        <div>
          <Feedback {...feedback} />
        </div>
      )}
    </div>
  )
}
