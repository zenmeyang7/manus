"use client"

import { RotateCw } from "lucide-react"
import { cn } from "cn"
import { getStatus } from "@/lib/api"
import { Button } from "@/components/ui/button"
import {
  EmptyBox,
  ErrorBox,
  LoadingRow,
} from "@/components/settings/fields"
import { useApiResource } from "@/components/settings/use-api-resource"

export function StatusSection() {
  const { data, error, loading, reload } = useApiResource(getStatus)

  if (loading && !data) return <LoadingRow text="正在检查服务状态…" />
  if (error) return <ErrorBox message={error} onRetry={reload} />

  const items = data?.items ?? []
  const healthy = items.filter((item) => item.status === "ok").length
  const failed = items.length - healthy

  return (
    <div className="space-y-4">
      <div className="flex items-start justify-between gap-4">
        <div>
          <h3 className="text-[13px] font-medium text-foreground/85">
            服务状态
          </h3>
          <p className="mt-0.5 text-[11px] text-muted-foreground">
            检查 Postgres、Redis 等基础服务的连接情况
          </p>
        </div>
        <Button
          type="button"
          variant="ghost"
          size="icon-sm"
          aria-label="重新检查服务状态"
          onClick={reload}
          className="cursor-pointer text-muted-foreground"
        >
          <RotateCw className="size-3.5" />
        </Button>
      </div>

      {items.length > 0 && (
        <div className="flex items-center gap-3 rounded-xl border border-black/[0.06] bg-white px-4 py-3 text-[11px]">
          <span className="font-medium text-foreground/75">
            {data?.ok ? "全部服务运行正常" : "存在服务异常"}
          </span>
          <span className="text-muted-foreground">
            正常 {healthy} · 异常 {failed}
          </span>
          {data?.message && (
            <span className="ml-auto truncate text-muted-foreground/70">
              {data.message}
            </span>
          )}
        </div>
      )}

      {items.length === 0 ? (
        <EmptyBox>
          {data?.message || "没有获取到服务状态，请确认 API 服务已启动"}
        </EmptyBox>
      ) : (
        <div className="space-y-2">
          {items.map((item, index) => {
            const ok = item.status === "ok"
            return (
              <div
                key={`${item.servies}-${index}`}
                className="flex items-start gap-3 rounded-xl border border-black/[0.06] bg-white px-4 py-3"
              >
                <span
                  className={cn(
                    "mt-1 size-2 shrink-0 rounded-full",
                    ok ? "bg-emerald-500" : "bg-red-400"
                  )}
                />
                <div className="min-w-0 flex-1">
                  <div className="flex items-center gap-2">
                    <span className="text-[12.5px] font-medium text-foreground/85">
                      {item.servies || "未知服务"}
                    </span>
                    <span
                      className={cn(
                        "text-[10px] font-medium",
                        ok ? "text-emerald-600" : "text-destructive"
                      )}
                    >
                      {ok ? "正常" : "异常"}
                    </span>
                  </div>
                  {item.details && (
                    <p className="mt-1 break-words text-[10.5px] leading-4 text-muted-foreground/70">
                      {item.details}
                    </p>
                  )}
                </div>
              </div>
            )
          })}
        </div>
      )}

      <p className="text-[10.5px] leading-4 text-muted-foreground/65">
        状态检查结果来自后端 /api/status 接口。
      </p>
    </div>
  )
}
