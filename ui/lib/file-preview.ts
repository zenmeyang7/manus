export type FilePreviewRequest = {
  /** 沙箱内的绝对路径，用于调用 POST /sessions/{id}/file */
  filepath: string
  /** 展示用的文件名，缺省时从路径里截取 */
  filename?: string
  /** 对象存储里的文件 id，存在时可用于下载与图片预览 */
  fileId?: string
}

type Listener = (request: FilePreviewRequest) => void

const listeners = new Set<Listener>()

/** 请求预览一个沙箱文件；没有宿主组件（不在会话页）时忽略 */
export function requestFilePreview(request: FilePreviewRequest) {
  if (!request.filepath) return
  listeners.forEach((listener) => listener(request))
}

export function onFilePreview(listener: Listener) {
  listeners.add(listener)
  return () => {
    listeners.delete(listener)
  }
}

export function baseName(filepath: string): string {
  const clean = filepath.replace(/[\\/]+$/, "")
  const index = Math.max(clean.lastIndexOf("/"), clean.lastIndexOf("\\"))
  return index === -1 ? clean : clean.slice(index + 1)
}

export function extensionOf(filename: string): string {
  const index = filename.lastIndexOf(".")
  return index <= 0 || index === filename.length - 1
    ? ""
    : filename.slice(index + 1).toLowerCase()
}

const IMAGE_EXTENSIONS = new Set([
  "png",
  "jpg",
  "jpeg",
  "gif",
  "webp",
  "svg",
  "bmp",
  "ico",
  "avif",
])

export function isImageFile(filename: string): boolean {
  return IMAGE_EXTENSIONS.has(extensionOf(filename))
}
