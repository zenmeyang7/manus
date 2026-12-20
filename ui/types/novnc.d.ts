// @novnc/novnc 未随包提供类型声明，这里按官方 docs/API.md 补充项目用到的部分。
declare module "@novnc/novnc/core/rfb" {
  export interface RFBOptions {
    /** 是否与其他客户端共享远程会话，默认开启 */
    shared?: boolean
    /** 连接凭据 */
    credentials?: { username?: string; password?: string; target?: string }
    /** VNC 中继器 ID */
    repeaterID?: string
    /** WebSocket 子协议列表，默认为空 */
    wsProtocols?: string[]
  }

  export interface RFBDisconnectDetail {
    /** 是否为正常断开 */
    clean: boolean
  }

  export interface RFBCredentialsDetail {
    /** 还需要的凭据类型 */
    types: string[]
  }

  export interface RFBFailureDetail {
    /** 安全协商失败原因 */
    reason?: string
  }

  type RFBEventListener = (event: CustomEvent) => void

  export default class RFB {
    constructor(
      target: HTMLElement,
      urlOrChannel: string | WebSocket,
      options?: RFBOptions
    )
    addEventListener(type: "connect" | "disconnect" | "credentialsrequired" | "securityfailure" | "desktopname" | "bell" | "capabilities" | "clipboard" | "serververification", listener: RFBEventListener): void
    removeEventListener(type: string, listener: RFBEventListener): void
    /** 为 true 时不向远程桌面发送键鼠事件 */
    viewOnly: boolean
    /** 远程画面按容器等比缩放 */
    scaleViewport: boolean
    /** 容器尺寸变化时请求调整远程分辨率 */
    resizeSession: boolean
    /** 点击时自动把键盘焦点移到远程会话 */
    focusOnClick: boolean
    /** 远程桌面名称 */
    get desktopName(): string
    disconnect(): void
    focus(): void
    blur(): void
    sendCredentials(credentials: { username?: string; password?: string; target?: string }): void
    toDataURL(): string
    getImageData(): ImageData
  }
}
