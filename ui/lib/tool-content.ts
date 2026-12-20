import type {
  ConsoleRecord,
  SearchToolResultItem,
  SessionEvent,
  StepResult,
  ToolContent,
  ToolEvent,
} from "./types"

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value)
}

function text(value: unknown): string {
  return typeof value === "string" ? value : ""
}

/* --------------------------------- 解析 ---------------------------------- */

/** 把后端 ToolContent 联合类型转换成前端可渲染的结构 */
export function parseToolContent(
  name: string,
  content: unknown
): ToolContent | null {
  if (content == null) return null

  if (name === "browser" && isRecord(content) && text(content.screenshot)) {
    return { kind: "browser", screenshot: content.screenshot as string }
  }

  if (name === "search" && isRecord(content) && Array.isArray(content.results)) {
    const results: SearchToolResultItem[] = content.results
      .filter(isRecord)
      .map((item) => ({
        url: text(item.url),
        title: text(item.title),
        snippet: text(item.snippet),
      }))
      .filter((item) => item.url || item.title)
    return { kind: "search", results }
  }

  if (name === "shell") {
    // 后端在没有 shell 会话时会下发字符串 "(No console)"
    const consoleRecords = Array.isArray(content)
      ? content
      : isRecord(content) && Array.isArray(content.console)
        ? content.console
        : null
    return { kind: "shell", console: toConsoleRecords(consoleRecords) }
  }

  if (name === "file" && isRecord(content) && typeof content.content === "string") {
    return { kind: "file", content: content.content }
  }

  return { kind: "raw", value: content }
}

/** 兼容任意形态的控制记录数组，缺失或类型不符的记录会被丢弃 */
export function toConsoleRecords(value: unknown): ConsoleRecord[] {
  if (!Array.isArray(value)) return []
  return value
    .filter(isRecord)
    .map((item) => ({
      ps1: text(item.ps1),
      command: text(item.command),
      output: text(item.output),
    }))
    .filter((item) => item.command || item.output)
}

const STEP_RESULT_KEYS = new Set(["success", "result", "attachments"])

/**
 * 识别助手消息里混入的“结构化步骤结果”JSON。
 *
 * ReactAgent 在产出步骤结果后会再次透传模型的原始 JSON 消息，
 * 形如 {"success":true,"result":"...","attachments":[...]}，
 * 这类内容不应作为普通回复展示。
 */
export function parseStepResult(content: string): StepResult | null {
  const trimmed = content.trim()
  if (!trimmed.startsWith("{") || !trimmed.endsWith("}")) return null

  let parsed: unknown
  try {
    parsed = JSON.parse(trimmed)
  } catch {
    return null
  }
  if (!isRecord(parsed)) return null

  const keys = Object.keys(parsed)
  if (keys.length === 0 || keys.length > STEP_RESULT_KEYS.size) return null
  if (!keys.every((key) => STEP_RESULT_KEYS.has(key))) return null
  if (typeof parsed.result !== "string") return null
  if ("success" in parsed && typeof parsed.success !== "boolean") return null

  const attachments = Array.isArray(parsed.attachments)
    ? parsed.attachments.filter((item): item is string => typeof item === "string")
    : []

  return {
    success: parsed.success === true,
    result: parsed.result,
    attachments,
  }
}

/* --------------------------------- 展示 ---------------------------------- */

/** 工具类别（后端 BaseTool.name）对应的中文名 */
export const TOOL_CATEGORY_LABEL: Record<string, string> = {
  browser: "浏览器",
  search: "网页搜索",
  shell: "终端",
  file: "文件",
  message: "消息",
  mcp: "MCP 工具",
  a2a: "远程 Agent",
}

/** 具体工具函数对应的中文名，包含后端已有的拼写形式 */
export const TOOL_FUNCTION_LABEL: Record<string, string> = {
  browser_view: "查看页面",
  browser_navigate: "打开网页",
  browser_restart: "重启浏览器",
  brower_click: "点击元素",
  browser_click: "点击元素",
  browser_input: "输入文本",
  browser_move_mouse: "移动鼠标",
  browser_press_key: "按下按键",
  brower_select_option: "选择下拉选项",
  browser_select_option: "选择下拉选项",
  browser_scroll_up: "向上滚动",
  browser_scroll_down: "向下滚动",
  browser_console_exec: "执行脚本",
  browser_console_view: "查看控制台",
  search_web: "搜索网页",
  shell_execute: "执行命令",
  shell_read_output: "读取命令输出",
  write_shell_input: "向进程输入",
  wait_process: "等待进程结束",
  kill_shell: "终止进程",
  read_file: "读取文件",
  write_file: "写入文件",
  replace_file: "替换文件内容",
  replace_in_file: "替换文件内容",
  search_file: "搜索文件内容",
  find_files: "查找文件",
  list_files: "列出目录",
  message_notify_user: "进度通知",
  message_ask_user: "向用户提问",
  get_remote_agent_cards: "获取远程 Agent 列表",
  call_remote_agent: "调用远程 Agent",
}

export function toolCategoryLabel(name: string): string {
  return TOOL_CATEGORY_LABEL[name] ?? (name || "工具")
}

export function toolFunctionLabel(functionName: string): string {
  return TOOL_FUNCTION_LABEL[functionName] ?? functionName
}

const HINT_KEYS = [
  "url",
  "command",
  "filepath",
  "query",
  "text",
  "javascript",
  "key",
  "regx",
  "dir_path",
  "input",
]

/** 从参数里挑出最能说明“这次调用做了什么”的一项 */
export function toolArgHint(args: Record<string, unknown>): string {
  for (const key of HINT_KEYS) {
    const value = args[key]
    if (typeof value === "string" && value.trim()) return value.trim()
  }
  if (typeof args.index === "number") return `元素 #${args.index}`
  if (typeof args.coordinate_x === "number" && typeof args.coordinate_y === "number") {
    return `坐标 (${args.coordinate_x}, ${args.coordinate_y})`
  }
  const keys = Object.keys(args)
  if (keys.length === 0) return ""
  if (keys.length === 1) {
    const value = args[keys[0]]
    if (typeof value === "string" || typeof value === "number") return String(value)
  }
  return keys.join(", ")
}

/** 把参数整理成适合逐行展示的键值对 */
export function toolArgEntries(
  args: Record<string, unknown>
): { key: string; value: string }[] {
  return Object.entries(args).map(([key, value]) => ({
    key,
    value:
      typeof value === "string"
        ? value
        : (() => {
            try {
              return JSON.stringify(value)
            } catch {
              return String(value)
            }
          })(),
  }))
}

export function truncate(text: string, max: number): string {
  const clean = text.replace(/\s+/g, " ").trim()
  return clean.length > max ? `${clean.slice(0, max)}…` : clean
}

export function stringifyPretty(value: unknown, limit = 20000): string {
  if (typeof value === "string") {
    return value.length > limit ? `${value.slice(0, limit)}\n…` : value
  }
  try {
    const result = JSON.stringify(value, null, 2) ?? ""
    return result.length > limit ? `${result.slice(0, limit)}\n…` : result
  } catch {
    return String(value)
  }
}

/* -------------------------------- 终端会话 ------------------------------- */

export type ShellCommand = {
  command: string
  /** 调用完成时从工具内容里取到的输出片段 */
  output: string | null
  running: boolean
}

export type ShellSession = {
  id: string
  dir: string
  commands: ShellCommand[]
  /** 最近一次工具结果里携带的完整控制记录 */
  console: ConsoleRecord[]
}

/** 从时间线里的 shell 工具事件归纳出 shell 会话，供终端面板使用 */
export function collectShellSessions(events: SessionEvent[]): ShellSession[] {
  const sessions = new Map<string, ShellSession>()

  events.forEach((event) => {
    if (event.kind !== "tool" || event.name !== "shell") return
    const id = text(event.args.session_id)
    if (!id) return

    const dir = text(event.args.exec_dir)
    let session = sessions.get(id)
    if (!session) {
      session = { id, dir, commands: [], console: [] }
      sessions.set(id, session)
    }
    if (dir) session.dir = dir

    const calling = event.status === "calling"
    const isExecute = event.functionName === "shell_execute"

    // 同一次调用的 calling / called 两条事件已在 session-store 中合并，
    // 因此这里每个事件就是一次完整的调用。
    if (isExecute) {
      session.commands.push({
        command: text(event.args.command),
        output: null,
        running: calling,
      })
    }

    if (!calling && event.parsed?.kind === "shell" && event.parsed.console) {
      session.console = event.parsed.console
      const pending = [...session.commands].reverse().find(
        (item) => item.output === null
      )
      const record = [...session.console]
        .reverse()
        .find((item) => item.command === pending?.command)
      if (pending && record) {
        pending.output = record.output
        pending.running = false
      }
    }
  })

  return [...sessions.values()]
}
