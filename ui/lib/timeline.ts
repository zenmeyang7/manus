import type { SessionEvent } from "./types"

/**
 * 把一个时间线事件并入已有事件列表。
 *
 * 后端对同一次工具调用会先后下发 calling / called 两条 tool 事件，
 * 这里按 tool_call_id 把它们合并成一张卡片；
 * step 事件则写回最近一条 plan，让执行计划原地更新。
 */
export function reduceTimeline(
  events: SessionEvent[],
  event: SessionEvent
): SessionEvent[] {
  if (event.kind === "step") return mergeStepEvent(events, event)

  if (event.kind === "tool") {
    if (event.status !== "calling" && event.toolCallId) {
      for (let index = events.length - 1; index >= 0; index -= 1) {
        const item = events[index]
        if (item.kind !== "tool" || item.toolCallId !== event.toolCallId) continue
        // 沿用 calling 事件的 id 与时间，保证卡片不会在完成时重新挂载
        const next = [...events]
        next[index] = {
          ...event,
          id: item.id,
          createdAt: item.createdAt,
          startedAt: item.startedAt,
        }
        return next
      }
    }
    return [...events, event]
  }

  return [...events, event]
}

function mergeStepEvent(
  events: SessionEvent[],
  event: Extract<SessionEvent, { kind: "step" }>
): SessionEvent[] {
  for (let index = events.length - 1; index >= 0; index -= 1) {
    const item = events[index]
    if (item.kind !== "plan") continue
    const stepIndex = item.steps.findIndex((step) => step.id === event.step.id)
    if (stepIndex === -1) return [...events, event]
    const steps = [...item.steps]
    steps[stepIndex] = event.step
    const next = [...events]
    next[index] = { ...item, steps }
    return next
  }
  return [...events, event]
}
