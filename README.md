# Manus 通用智能体

一个可私有化部署的通用 AI Agent 系统。用户在网页端下达任务后，系统由 **Planner + ReAct 双 Agent 协作**完成任务拆解与执行，并通过 **Docker 沙箱**安全地运行 Shell、操作文件、控制浏览器，同时支持通过 **MCP** 接入外部工具、通过 **A2A** 调用其他 Agent。

整个执行过程（计划、步骤、工具调用、回复）以事件流（SSE）实时推送到前端，并可通过 noVNC 实时观看沙箱内的浏览器画面。

## 整体架构

```
                ┌──────────────────────────────────────────────────────┐
                │                     ui (Next.js)                      │
                │  会话列表 / 任务时间线 / 文件预览 / 设置页 / noVNC 画面   │
                └───────────────┬──────────────────────────┬───────────┘
                    HTTP + SSE  │                    WS   │ (VNC 透传)
                                ▼                          ▼
┌───────────────────────────────────────────────────────────────────────┐
│                              api (FastAPI)                             │
│                                                                       │
│  interface  ─ 路由、Schema、依赖注入、异常处理                          │
│  application ─ AgentService / SessionService / FileService / ...     │
│  domain     ─ PlannerAgent + ReactAgent、PlannerReactFlow、工具集      │
│  infrastructure ─ LLM / 搜索 / 沙箱 / Redis Stream / COS / Postgres   │
└───────┬──────────────────────┬───────────────────────┬────────────────┘
        │                      │                       │
        ▼                      ▼                       ▼
  PostgreSQL + Redis      腾讯云 COS             Docker 沙箱（每个会话一个）
  (会话/事件/记忆,           (附件与产物              ┌──────────────────────┐
   任务消息队列)              对象存储)               │  FastAPI :8080       │
                                                   │  Chromium + CDP :9222 │
        ┌─────────────────────┐                    │  Xvfb + x11vnc :5900 │
        │ 外部能力             │                    │  websockify :5901     │
        │  • 大模型 API        │                    │  Python 3.12 / Node  │
        │  • Bing 网页搜索     │                    └──────────────────────┘
        │  • MCP 服务器        │
        │  • A2A 远程 Agent    │
        └─────────────────────┘
```

### 一次任务的执行流程

```
用户消息
   │
   ▼
POST /api/sessions/{id}/chat  ──► 创建沙箱 + 任务（Redis Stream 作为输入/输出队列）
   │
   ▼
PlannerReactFlow 状态机
   PLANNING     PlannerAgent 根据用户需求生成计划（Plan + 若干 Step）
       │
       ▼
   EXECUTING    ReactAgent 取出下一个 Step，以 ReAct 循环执行：
       │          LLM → 工具调用（文件 / Shell / 浏览器 / 搜索 / MCP / A2A）→ LLM → ...
       │          步骤结束后压缩记忆（compact_memory）
       ▼
   UPDATING     PlannerAgent 根据已完成步骤的结果更新计划
       │          （回到 EXECUTING，直到没有待执行的 Step）
       ▼
   SUMMARIZING  ReactAgent 汇总所有步骤的结果
       │
       ▼
   COMPLETED    下发 DoneEvent，会话回到空闲状态
```

- 每一个阶段都会产生事件（计划、步骤、工具调用、消息等），写入 Redis Stream 后由 `/chat` 接口以 SSE 持续推给前端，同时持久化到 `sessions.events`。
- 当 ReactAgent 调用 `message_ask_user` 向用户提问时，流程下发 `WaitEvent` 并暂停，用户的下一条消息会作为该问题的回答继续执行。
- 用户在任务进行中发送新消息时，会通过 `roll_back` 修正 Agent 的上下文，保证消息序列合法。

## 目录结构

```
manus(2)/
├── README.md                # 本文件
├── api/                      # 后端服务（Python 3.14+，FastAPI）
│   ├── app/
│   │   ├── main.py           # FastAPI 入口、生命周期管理、CORS
│   │   ├── interface/        # 路由、请求/响应 Schema、依赖注入、异常处理
│   │   ├── application/      # 应用服务：Agent / 会话 / 文件 / 配置 / 状态
│   │   ├── domain/           # 领域层：模型、仓储接口、Agent、Flow、工具、提示词
│   │   │   └── domain/service/
│   │   │       ├── agents/   #   BaseAgent、PlannerAgent、ReactAgent
│   │   │       ├── flow/     #   PlannerReactFlow（状态机）
│   │   │       ├── tools/    #   file / shell / browser / search / message / mcp / a2a
│   │   │       └── prompt/   #   系统提示词、规划/执行/总结提示词
│   │   └── infrastructure/   # 基础设施：LLM、沙箱、Redis、COS、Postgres、搜索等实现
│   ├── core/config.py        # 环境变量配置（读取 .env）
│   ├── config.yaml           # 应用配置：LLM / Agent / MCP / A2A
│   ├── alembic/              # 数据库迁移脚本
│   ├── alembic.ini
│   └── tests/                # pytest 测试与评测脚手架
├── sandbox/                  # 沙箱镜像（Python 3.12，FastAPI）
│   ├── Dockerfile
│   ├── supervisord.conf      # 管理 Xvfb / Chromium / socat / x11vnc / websockify / app
│   ├── app/
│   │   ├── interface/        # 文件、Shell、Supervisor 三组接口
│   │   ├── services/
│   │   └── models/
│   ├── requirements.txt
│   └── .devops/              # 开发用的 SSH 调试容器
└── ui/                       # 前端（Next.js 16 + React 19 + Tailwind 4）
    ├── app/                  # 路由：首页、会话页
    ├── components/           # 会话视图、时间线、工具卡片、文件预览、noVNC、设置面板
    └── lib/                  # API 调用、事件归一化、时间线归并
```

## 核心设计

### Agent 与 Flow

| 组件 | 职责 |
| --- | --- |
| `BaseAgent` | 统一的 LLM 调用与工具调用循环。包含：指数退避 + 抖动重试（只重试连接、超时、限流、5xx 等暂时性错误）、空响应处理、记忆持久化、上下文回滚 |
| `PlannerAgent` | 不使用工具，以 JSON 格式输出：`create_plan` 拆解需求，`update_plan` 根据已完成步骤更新计划 |
| `ReactAgent` | 以 ReAct 循环执行单个步骤，并在所有步骤完成后 `summarize` |
| `PlannerReactFlow` | 状态机，串联 Planner 与 React，处理会话状态（运行中 / 等待用户输入）与消息回滚 |
| `AgentTaskRunner` | 任务的运行器：初始化沙箱、MCP、A2A，消费输入队列，运行 Flow，并丰富工具事件内容（截图、搜索结果、控制台输出等） |
| `RedisStreamTask` | 以 Redis Stream 作为任务的输入 / 输出队列，支持取消 |

每个 Agent 拥有独立的记忆（按会话 + Agent 名存储在 `sessions.memories`），每执行完一个步骤会压缩记忆，避免上下文无限增长。

### 内置工具

| 工具类 | 函数 | 说明 |
| --- | --- | --- |
| 文件 | `read_file` `write_file` `replace_file` `search_file` `find_files` `list_files` | 在沙箱内读写、替换、检索文件 |
| Shell | `shell_execute` `shell_read_output` `write_shell_input` `wait_process` `kill_shell` | 在沙箱内执行命令、交互式输入、等待或终止进程 |
| 浏览器 | `browser_navigate` `brower_click` `browser_input` `browser_move_mouse` `browser_press_key` `brower_select_option` `browser_scroll_up` `browser_scroll_down` `browser_console_exec` `browser_console_view` `browser_restart` | 通过 CDP（Playwright）控制沙箱内的 Chromium |
| 搜索 | `search_web` | 抓取 Bing 搜索结果，支持时间范围过滤 |
| 消息 | `message_notify_user` `message_ask_user` | 向用户发送进度通知，或暂停并等待用户回答 |
| MCP | 动态 | 接入 MCP 服务器提供的工具，支持 `stdio` / `sse` / `streamable_http` |
| A2A | `get_remote_agent_cards` `call_remote_agent` | 发现并调用远程 Agent |

### 沙箱

每个会话对应一个 Docker 容器，由 supervisord 托管以下进程：

| 进程 | 作用 | 端口 |
| --- | --- | --- |
| `app` | 沙箱内的 FastAPI 服务（文件 / Shell / Supervisor 接口） | 8080 |
| `chrome` + `socat` | Chromium 无头模式（Xvfb 虚拟显示），通过 socat 暴露远程调试端口 | 9222 |
| `x11vnc` | VNC 服务 | 5900 |
| `websockify` | 将 VNC 转为 WebSocket，供前端 noVNC 使用 | 5901 |

镜像内预装 Python 3.12、Node.js 24、Chromium 及中文字体。后端创建容器时由 Docker 随机分配宿主机端口（避免多会话端口冲突），并通过 `SANDBOX_TTL_MINUTES` 让沙箱在空闲超时后自动关闭。

### 前端

- **会话列表**：通过 SSE 定时刷新所有会话的最新消息与状态。
- **会话页**：把后端事件归并为时间线展示，包括计划与步骤卡片、工具调用详情（截图、搜索结果、控制台输出、文件内容）、Markdown 回复。
- **文件与画面**：会话产物列表与在线预览，noVNC 实时画面（经后端 WebSocket 透传到沙箱）。
- **设置页**：配置模型、Agent 参数、MCP 服务器与 A2A 服务，并查看 PostgreSQL / Redis 的健康状态。

## 快速开始

### 环境要求

- Python 3.14+、[uv](https://docs.astral.sh/uv/)
- Node.js 20.9+（Next.js 16 的要求）
- Docker
- PostgreSQL、Redis
- 腾讯云 COS 存储桶（用于保存上传的附件与沙箱中产出的文件）
- 一个 OpenAI 兼容接口的大模型 API Key（默认配置为 DeepSeek，可换成任意兼容服务）

### 1. 构建沙箱镜像

```bash
cd sandbox
docker build -t sandbox-dev .
```

`SANDBOX_IMAGE` 需与这里的镜像名保持一致。

### 2. 准备数据库与 Redis

在 PostgreSQL 中创建数据库（默认名为 `manus`），然后执行迁移：

```bash
cd api
uv sync
uv run alembic upgrade head
```

> 注意：`alembic.ini` 中的 `sqlalchemy.url` 是单独写死的，需改成与 `.env` 一致；另外当前两个迁移脚本都创建了 `sessions` 表，在全新数据库上执行会遇到重复建表，详见文末「已知问题」。

### 3. 配置后端环境变量

在 `api/.env` 中填写（以下为模板）：

```dotenv
LOG_LEVEL=INFO
APP_CONFIG_PATH=config.yaml

# PostgreSQL
SQLALCHEMY_DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/manus

# Redis
REDIS_HOST=localhost
REDIS_PORT=6379
REDIS_DB=0
REDIS_PASSWORD=

# 腾讯云 COS
COS_SECRET_ID=
COS_SECRET_KEY=
COS_REGIN=
COS_SCHEME=
COS_BUDGET=
COS_DOMAIN=

# 沙箱
# 方式一：连接一个已经在运行的沙箱（填写其地址），所有会话共用
# SANDBOX_ADDRESS=127.0.0.1
# 方式二：由后端为每个会话自动创建 Docker 容器（SANDBOX_ADDRESS 留空时生效）
SANDBOX_HOST=
SANDBOX_IMAGE=sandbox-dev
SANDBOX_NAME_PREFIX=sandbox
SANDBOX_TTL_MINUTES=60
SANDBOX_NETWORK=
SANDBOX_CHROME_ARGS=
SANDBOX_HTTPS_PROXY=
SANDBOX_HTTP_PROXY=
SANDBOX_NO_PROXY=
```

| 变量 | 说明 |
| --- | --- |
| `SQLALCHEMY_DATABASE_URL` | PostgreSQL 连接串，使用 `asyncpg` 驱动 |
| `REDIS_*` | Redis 连接信息，用于任务消息队列与健康检查 |
| `COS_*` | 腾讯云对象存储的密钥、地域、协议、存储桶名（`COS_BUDGET`）与访问域名 |
| `SANDBOX_ADDRESS` | 使用现成沙箱时填写其地址；留空则按会话动态创建容器 |
| `SANDBOX_HOST` | 动态创建容器时访问沙箱使用的宿主机地址，默认 `127.0.0.1` |
| `SANDBOX_IMAGE` | 沙箱镜像名 |
| `SANDBOX_NAME_PREFIX` | 容器名前缀，完整名称为「前缀-随机 8 位」 |
| `SANDBOX_TTL_MINUTES` | 沙箱空闲多久后自动关闭（分钟） |
| `SANDBOX_NETWORK` | 指定容器加入的 Docker 网络，可选 |
| `SANDBOX_*_PROXY` / `SANDBOX_CHROME_ARGS` | 传入沙箱容器的代理设置与 Chromium 启动参数，可选 |

### 4. 配置应用参数

`api/config.yaml` 保存应用运行参数，也可以在启动后通过前端「设置」页面修改（修改会写回该文件）：

```yaml
llm_config:
  base_url: https://api.deepseek.com/v1   # 任意 OpenAI 兼容接口
  api_key: <你的 API Key>
  model_name: deepseek-flash
  temperature: 0.6
  max_tokens: 8192
agent_config:
  max_iteration: 100        # 单个步骤内 ReAct 循环的最大轮数
  max_retries: 5            # LLM / 工具调用的最大重试次数
  max_search_results: 10
mcp_config:
  mcpServers: {}             # 在设置页中添加
a2a_config:
  a2a_servers: []           # 在设置页中添加
```

> 请勿把真实的 API Key 提交到代码仓库。

### 5. 启动后端

在 `api` 目录下启动（需在 `api` 目录中运行，以便读取 `.env` 与 `config.yaml`）：

```bash
cd api
uv run uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

启动后可访问 `http://localhost:8000/docs` 查看接口文档。

### 6. 启动前端

```bash
cd ui
npm install
npm run dev
```

打开 `http://localhost:3000`。前端默认请求 `http://localhost:8000/api`，如需修改，在 `ui` 目录下新建 `.env.local`：

```dotenv
NEXT_PUBLIC_API_BASE_URL=http://localhost:8000/api
```

## API 一览

后端所有接口统一挂在 `/api` 下，响应格式为 `{ code, msg, data }`。

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | `/api/status` | 健康检查（PostgreSQL、Redis） |
| POST | `/api/sessions` | 创建会话 |
| GET | `/api/sessions` | 获取会话列表 |
| POST | `/api/sessions/stream` | 以 SSE 定时推送会话列表 |
| GET | `/api/sessions/{id}` | 获取会话详情与历史事件 |
| POST | `/api/sessions/{id}/chat` | 发送消息，以 SSE 返回执行过程中的事件 |
| POST | `/api/sessions/{id}/stop` | 停止当前任务 |
| POST | `/api/sessions/{id}/delet-session` | 删除会话 |
| POST | `/api/sessions/{id}/clear-unread-message-count` | 清除未读消息数 |
| GET | `/api/sessions/{id}/files` | 获取会话的文件列表 |
| POST | `/api/sessions/{id}/file` | 读取沙箱中的文件内容 |
| POST | `/api/sessions/{id}/shell` | 读取 Shell 输出 |
| WS | `/api/sessions/{id}/vnc` | 与沙箱 VNC 之间的 WebSocket 透传 |
| POST | `/api/files` | 上传文件到对象存储 |
| GET | `/api/files/{file_id}` | 获取文件信息 |
| GET | `/api/files/{file_id}/delete` | 删除文件 |
| GET / POST | `/api/api_config/llm` | 读取 / 更新模型配置 |
| GET / POST | `/api/api_config/agent` | 读取 / 更新 Agent 配置 |
| GET / POST | `/api/api_config/mcp_servers` | 获取 / 新增 MCP 服务器 |
| POST | `/api/api_config/mcp_servers/{name}/delete` | 删除 MCP 服务器 |
| POST | `/api/api_config/mcp_servers/{name}/enable` | 启用或停用 MCP 服务器 |
| GET | `/api/api_config/a2a-servers` | 获取 A2A 服务及其 Agent Card |
| POST | `/api/api_config/a2a-servers-add` | 新增 A2A 服务 |
| POST | `/api/api_config/a2a-servers/{id}/delete` | 删除 A2A 服务 |
| POST | `/api/api_config/a2a-servers/{id}/enabled` | 启用或停用 A2A 服务 |

`/chat` 接口通过 SSE 下发的事件类型：

| 事件 | 说明 |
| --- | --- |
| `message` | 用户或助手的消息 |
| `title` | 根据计划生成的会话标题 |
| `plan` | 计划被创建或更新 |
| `step` | 某个步骤开始、完成或失败 |
| `tool` | 工具调用中 / 调用完成，包含参数、结果与展示内容 |
| `wait` | 等待用户输入 |
| `error` | 执行出错 |
| `done` | 本轮任务结束 |

## 沙箱服务接口

沙箱镜像内的 FastAPI 服务（端口 8080）提供以下接口，由后端调用：

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| POST | `/api/file/read-file` | 读取文件（支持行范围） |
| POST | `/api/file/write-file` | 写入文件（支持追加） |
| POST | `/api/file/replace-file` | 替换文件内容 |
| POST | `/api/file/search-file` | 按正则搜索文件内容 |
| POST | `/api/file/find-file` | 按 glob 查找文件 |
| POST | `/api/file/list-file` | 列出目录 |
| POST | `/api/file/upload-file` | 上传文件到沙箱 |
| GET | `/api/file/download-file` | 从沙箱下载文件 |
| POST | `/api/file/check-file-exists` | 判断文件是否存在 |
| POST | `/api/file/delete-file` | 删除文件 |
| POST | `/api/shell/exec-command` | 执行命令 |
| POST | `/api/shell/view-shell` | 查看 Shell 输出 |
| POST | `/api/shell/wait-for-process` | 等待进程 |
| POST | `/api/shell/write-to-process` | 向进程写入内容 |
| POST | `/api/shell/kill-process` | 终止进程 |
| GET | `/api/supervisor/status` | 查看所有被托管进程的状态 |
| POST | `/api/supervisor/stop-all-process` | 停止所有被托管进程 |
| POST | `/api/supervisor/restart` | 重启被托管进程 |
| POST | `/api/supervisor/shutdown` | 关闭沙箱 |

如需单独调试沙箱，可在构建镜像后手动运行：

```bash
docker run -d -p 8080:8080 -p 5900:5900 -p 5901:5901 -p 9222:9222 --name sandbox-dev sandbox-dev
```

## 测试

```bash
cd api
uv run pytest
```

`tests/conftest.py` 提供了基于 FastAPI `TestClient` 的会话级 fixture；`tests/app/Evaluator.py` 是基于大模型评分（LLM-as-judge）的评测脚手架，目前尚未完成。运行测试需要与启动服务相同的 PostgreSQL、Redis 等依赖。

## 已知问题

- `api/Dockerfile`、`api/dev.sh`、`api/run.sh` 目前是空文件，后端暂未提供容器化部署与启动脚本。
- `api/alembic.ini` 中的数据库连接串与 `.env` 是分开配置的，需要手动保持一致。
- `alembic/versions` 下的两个迁移脚本都创建了 `sessions` 表，在全新数据库上执行 `alembic upgrade head` 时第二个脚本会重复建表，需要先修正迁移脚本。
- `BingSearchEngine` 通过直接抓取 Bing 搜索结果页实现，没有使用搜索 API，结果容易受页面结构变化影响。
- 接口目前没有鉴权，且 CORS 允许所有来源，仅适合在本地或可信网络中部署。
- 评测脚本（`tests/app/Evaluator.py`）尚未实现，缺少对 Agent 任务完成效果的自动化评测。
