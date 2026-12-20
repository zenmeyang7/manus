type Listener = () => void

const listeners = new Set<Listener>()
let pending = false

/** 请求回到新任务界面，并让输入框获得焦点。 */
export function requestNewTask() {
  if (listeners.size === 0) {
    pending = true
    return
  }
  listeners.forEach((listener) => listener())
}

/** 订阅新任务事件；如果订阅前已经有待处理事件，会立即触发一次。 */
export function onNewTask(listener: Listener) {
  listeners.add(listener)
  if (pending) {
    pending = false
    listener()
  }
  return () => {
    listeners.delete(listener)
  }
}
