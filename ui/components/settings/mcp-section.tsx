"use client"

import { useState } from "react"
import { Plus, RotateCw, Trash2, Wrench, X } from "lucide-react"
import {
  createMcpServer,
  deleteMcpServer,
  getMcpServers,
  setMcpServerEnabled,
} from "@/lib/api"
import type { MCPServer, MCPTransport } from "@/lib/types"
import { Button } from "@/components/ui/button"
import {
  Badge,
  EmptyBox,
  ErrorBox,
  Feedback,
  LoadingRow,
  Panel,
  SelectField,
  TextField,
  Toggle,
} from "@/components/settings/fields"
import { useApiResource } from "@/components/settings/use-api-resource"

const TRANSPORT_LABEL: Record<MCPTransport, string> = {
  stdio: "STDIO",
  sse: "SSE",
  streamable_http: "HTTP",
}

type FeedbackState = {
  state: "success" | "error" | "pending"
  message: string
}

export function McpSection() {
  const { data, setData, error, loading, reload } = useApiResource(getMcpServers)
  const [showForm, setShowForm] = useState(false)
  const [name, setName] = useState("")
  const [transport, setTransport] =
    useState<MCPTransport>("streamable_http")
  const [url, setUrl] = useState("")
  const [command, setCommand] = useState("")
  const [args, setArgs] = useState("")
  const [saving, setSaving] = useState(false)
  const [busy, setBusy] = useState<string | null>(null)
  const [feedback, setFeedback] = useState<FeedbackState | null>(null)

  const servers = data ?? []

  async function handleToggle(server: MCPServer) {
    const next = !server.enabled
    setBusy(server.name)
    setData((current) =>
      current
        ? current.map((item) =>
            item.name === server.name ? { ...item, enabled: next } : item
          )
        : current
    )
    try {
      await setMcpServerEnabled(server.name, next)
      setFeedback({
        state: "success",
        message: `${server.name} 已${next ? "启用" : "停用"}`,
      })
    } catch (reason: unknown) {
      setData((current) =>
        current
          ? current.map((item) =>
              item.name === server.name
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

  async function handleDelete(server: MCPServer) {
    if (!window.confirm(`确定删除 MCP 服务「${server.name}」吗？`)) return
    setBusy(server.name)
    try {
      await deleteMcpServer(server.name)
      setData((current) =>
        current ? current.filter((item) => item.name !== server.name) : current
      )
      setFeedback({ state: "success", message: `${server.name} 已删除` })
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
    if (!name.trim()) return
    if (transport === "stdio" && !command.trim()) {
      setFeedback({ state: "error", message: "STDIO 模式需要填写启动命令" })
      return
    }
    if (transport !== "stdio" && !url.trim()) {
      setFeedback({ state: "error", message: "请填写 MCP 服务地址" })
      return
    }

    setSaving(true)
    setFeedback({ state: "pending", message: "正在添加…" })
    try {
      await createMcpServer({
        name: name.trim(),
        transport,
        url: transport === "stdio" ? undefined : url.trim(),
        command: transport === "stdio" ? command.trim() : undefined,
        args: args.trim() ? args.trim().split(/\s+/) : undefined,
      })
      setFeedback({ state: "success", message: "MCP 服务已添加" })
      setName("")
      setUrl("")
      setCommand("")
      setArgs("")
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
            MCP 工具
          </h3>
          <p className="mt-0.5 text-[11px] text-muted-foreground">
            管理可供 Agent 调用的 MCP 服务
          </p>
        </div>
        <div className="flex items-center gap-1">
          <Button
            type="button"
            variant="ghost"
            size="icon-sm"
            aria-label="刷新 MCP 列表"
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
            <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
              <TextField
                label="服务名称"
                value={name}
                onChange={(event) => setName(event.target.value)}
                placeholder="例如 fetch"
                required
              />
              <SelectField
                label="传输协议"
                value={transport}
                onChange={(event) =>
                  setTransport(event.target.value as MCPTransport)
                }
              >
                <option value="streamable_http">Streamable HTTP</option>
                <option value="sse">SSE</option>
                <option value="stdio">STDIO</option>
              </SelectField>
            </div>

            {transport === "stdio" ? (
              <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                <TextField
                  label="启动命令"
                  value={command}
                  onChange={(event) => setCommand(event.target.value)}
                  placeholder="例如 npx"
                />
                <TextField
                  label="命令参数"
                  value={args}
                  onChange={(event) => setArgs(event.target.value)}
                  placeholder="用空格分隔，例如 -y @modelcontextprotocol/server-fetch"
                />
              </div>
            ) : (
              <TextField
                label="服务地址"
                value={url}
                onChange={(event) => setUrl(event.target.value)}
                placeholder="https://example.com/mcp"
              />
            )}

            <div className="flex items-center justify-between gap-3 pt-1">
              <div>
                {feedback && feedback.state !== "success" && (
                  <Feedback {...feedback} />
                )}
              </div>
              <Button type="submit" disabled={saving} className="cursor-pointer px-4">
                {saving ? "添加中…" : "添加服务"}
              </Button>
            </div>
          </form>
        </Panel>
      )}

      {loading && !data ? (
        <LoadingRow text="正在连接 MCP 服务…" />
      ) : error ? (
        <ErrorBox message={error} onRetry={reload} />
      ) : servers.length === 0 ? (
        <EmptyBox>
          还没有配置 MCP 服务
          <br />
          点击「添加」接入一个工具服务
        </EmptyBox>
      ) : (
        <div className="space-y-2">
          {servers.map((server) => (
            <div
              key={server.name}
              className="flex items-start gap-3 rounded-xl border border-black/[0.06] bg-white p-3"
            >
              <div className="mt-0.5 flex size-8 shrink-0 items-center justify-center rounded-lg bg-black/[0.045] text-muted-foreground">
                <Wrench className="size-4" />
              </div>
              <div className="min-w-0 flex-1">
                <div className="flex flex-wrap items-center gap-1.5">
                  <span className="truncate text-[12.5px] font-medium text-foreground/85">
                    {server.name}
                  </span>
                  <Badge>{TRANSPORT_LABEL[server.transport]}</Badge>
                </div>
                <div className="mt-1.5 flex flex-wrap gap-1">
                  {server.tools.length === 0 ? (
                    <span className="text-[10.5px] text-muted-foreground/60">
                      暂无工具信息
                    </span>
                  ) : (
                    <>
                      {server.tools.slice(0, 6).map((tool) => (
                        <Badge key={tool}>{tool}</Badge>
                      ))}
                      {server.tools.length > 6 && (
                        <Badge>+{server.tools.length - 6}</Badge>
                      )}
                    </>
                  )}
                </div>
              </div>
              <div className="flex shrink-0 items-center gap-1">
                <Toggle
                  checked={server.enabled}
                  onChange={() => handleToggle(server)}
                  disabled={busy === server.name}
                  label={`${server.enabled ? "停用" : "启用"} ${server.name}`}
                />
                <Button
                  type="button"
                  variant="ghost"
                  size="icon-sm"
                  aria-label={`删除 ${server.name}`}
                  disabled={busy === server.name}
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

      <p className="text-[10.5px] leading-4 text-muted-foreground/65">
        工具列表由 MCP 服务实时返回；服务无法连接时，列表可能为空。
      </p>
    </div>
  )
}
