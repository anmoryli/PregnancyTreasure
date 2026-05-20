"use client"

import { useState, useRef, useEffect, useCallback } from "react"
import { Video, VideoOff, Mic, MicOff, PhoneOff, Volume2, VolumeX, Bot, User, Music, RefreshCw } from "lucide-react"
import { cn } from "@/lib/utils"
import { toast } from "sonner"

const VOICES = [
  { id: "Cherry", label: "Cherry", desc: "温柔女声" },
  { id: "Ethan", label: "Ethan", desc: "沉稳男声" },
  { id: "Tina", label: "Tina", desc: "甜美女声" },
  { id: "Serena", label: "Serena", desc: "知性女声" },
  { id: "Eve", label: "Eve", desc: "活力女声" },
  { id: "Arthur", label: "Arthur", desc: "磁性男声" },
] as const

interface VideoCallMessage {
  id: string
  role: "user" | "assistant"
  content: string
  timestamp: Date
}

interface VideoCallModalProps {
  isOpen: boolean
  onClose: () => void
  userId: number
}

function float32ToBase64(float32: Float32Array): string {
  const int16 = new Int16Array(float32.length)
  for (let i = 0; i < float32.length; i++) {
    const s = Math.max(-1, Math.min(1, float32[i]))
    int16[i] = s < 0 ? s * 0x8000 : s * 0x7FFF
  }
  const bytes = new Uint8Array(int16.buffer)
  let binary = ""
  for (let i = 0; i < bytes.length; i += 8192) {
    binary += String.fromCharCode.apply(null, Array.from(bytes.subarray(i, Math.min(i + 8192, bytes.length))))
  }
  return btoa(binary)
}

/** 将任意采样率的 Float32Array 重采样到 16000Hz（线性插值） */
function resampleTo16k(input: Float32Array, inputSampleRate: number): Float32Array {
  if (inputSampleRate === 16000) return input
  const ratio = inputSampleRate / 16000
  const outputLength = Math.round(input.length / ratio)
  const output = new Float32Array(outputLength)
  for (let i = 0; i < outputLength; i++) {
    const srcIdx = i * ratio
    const low = Math.floor(srcIdx)
    const high = Math.min(low + 1, input.length - 1)
    const frac = srcIdx - low
    output[i] = input[low] * (1 - frac) + input[high] * frac
  }
  return output
}

/**
 * 环形缓冲区 + ScriptProcessorNode 实现流式无缝播放。
 * 解码后的 PCM float32 数据写入 ringBuffer，playbackProcessor 持续从 ringBuffer
 * 读出并输出到扬声器，消除 chunk 之间的间隙。
 */
class AudioStreamPlayer {
  private ctx: AudioContext
  private processor: ScriptProcessorNode
  private ringBuffer: Float32Array
  private writePos = 0
  private readPos = 0
  private _stopped = false

  constructor(sampleRate = 24000, bufferSize = 4096) {
    this.ctx = new AudioContext({ sampleRate })
    this.ringBuffer = new Float32Array(sampleRate * 4) // 缓冲 4 秒
    this.processor = this.ctx.createScriptProcessor(bufferSize, 0, 1)
    this.processor.onaudioprocess = (e) => {
      const output = e.outputBuffer.getChannelData(0)
      for (let i = 0; i < output.length; i++) {
        if (this.writePos !== this.readPos) {
          output[i] = this.ringBuffer[this.readPos]
          this.readPos = (this.readPos + 1) % this.ringBuffer.length
        } else {
          output[i] = 0
        }
      }
    }
    this.processor.connect(this.ctx.destination)
  }

  /** 将 Int16 PCM 解码为 float 并写入缓冲区 */
  feed(pcmInt16: Int16Array) {
    if (this._stopped) return
    for (let i = 0; i < pcmInt16.length; i++) {
      const next = (this.writePos + 1) % this.ringBuffer.length
      if (next === this.readPos) {
        // 缓冲区满，丢弃最旧数据（防止堆积）
        this.readPos = (this.readPos + 1) % this.ringBuffer.length
      }
      this.ringBuffer[this.writePos] = pcmInt16[i] / 32768.0
      this.writePos = next
    }
  }

  /** 清空缓冲区，用于打断 */
  flush() {
    this.writePos = 0
    this.readPos = 0
    this.ringBuffer.fill(0)
  }

  get stopped() { return this._stopped }

  destroy() {
    this._stopped = true
    this.flush()
    try { this.processor.disconnect() } catch { /* ignore */ }
    try { this.ctx.close() } catch { /* ignore */ }
  }
}

function decodeBase64ToInt16(base64: string): Int16Array {
  const binary = atob(base64)
  const bytes = new Uint8Array(binary.length)
  for (let i = 0; i < binary.length; i++) bytes[i] = binary.charCodeAt(i)
  return new Int16Array(bytes.buffer)
}

export function VideoCallModal({ isOpen, onClose, userId }: VideoCallModalProps) {
  const [isConnecting, setIsConnecting] = useState(false)
  const [isConnected, setIsConnected] = useState(false)
  const [isMuted, setIsMuted] = useState(false)
  const [isVideoOff, setIsVideoOff] = useState(false)
  const [isFrontCamera, setIsFrontCamera] = useState(true)
  const [isSpeakerMuted, setIsSpeakerMuted] = useState(false)
  const [messages, setMessages] = useState<VideoCallMessage[]>([])
  const [currentTranscript, setCurrentTranscript] = useState("")
  const [currentVoice, setCurrentVoice] = useState("Cherry")
  const [showVoicePanel, setShowVoicePanel] = useState(false)

  const videoRef = useRef<HTMLVideoElement>(null)
  const audioContextRef = useRef<AudioContext | null>(null)
  const wsRef = useRef<WebSocket | null>(null)
  const mediaStreamRef = useRef<MediaStream | null>(null)
  const scriptProcessorRef = useRef<ScriptProcessorNode | null>(null)
  const sourceNodeRef = useRef<MediaStreamAudioSourceNode | null>(null)
  const messagesEndRef = useRef<HTMLDivElement>(null)
  const isMutedRef = useRef(false)
  const isSpeakerMutedRef = useRef(false)
  const playerRef = useRef<AudioStreamPlayer | null>(null)

  useEffect(() => { isMutedRef.current = isMuted }, [isMuted])
  useEffect(() => { isSpeakerMutedRef.current = isSpeakerMuted }, [isSpeakerMuted])
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" })
  }, [messages, currentTranscript])

  // 点击空白处关闭音色面板（延迟注册避免与按钮 click 冲突）
  useEffect(() => {
    if (!showVoicePanel) return
    const timer = setTimeout(() => {
      const handler = () => setShowVoicePanel(false)
      document.addEventListener("click", handler)
      return () => document.removeEventListener("click", handler)
    }, 100)
    return () => clearTimeout(timer)
  }, [showVoicePanel])

  // ---- 播放 AI 音频 ----
  const playAudio = useCallback((base64Audio: string) => {
    if (isSpeakerMutedRef.current) return
    const player = playerRef.current
    if (!player || player.stopped) return
    try {
      player.feed(decodeBase64ToInt16(base64Audio))
    } catch (e) {
      console.error("播放音频失败:", e)
    }
  }, [])

  // ---- 处理 WebSocket 消息 ----
  const handleWsMessage = useCallback((event: MessageEvent) => {
    try {
      const data = JSON.parse(event.data)
      switch (data.type) {
        case "session.created": {
          console.log("会话已创建:", data.session?.id)
          wsRef.current?.send(JSON.stringify({
            type: "session.update",
            event_id: `evt_${crypto.randomUUID()}`,
            session: {
              modalities: ["text", "audio"],
              voice: currentVoice,
              instructions: "你是孕期小伴，一位温柔专业的孕期健康顾问。请用亲切温和的语气回答用户问题。涉及医疗问题时请提醒用户咨询医生。回复要简短自然，像日常对话一样。",
              input_audio_format: "pcm",
              output_audio_format: "pcm",
              turn_detection: {
                type: "server_vad",
                threshold: 0.5,
                prefix_padding_ms: 300,
                silence_duration_ms: 1200,
                create_response: true,
              },
            },
          }))
          break
        }
        case "session.updated":
          console.log("会话配置已更新, voice:", data.session?.voice)
          setIsConnected(true)
          setIsConnecting(false)
          break
        case "input_audio_buffer.speech_started":
          // 用户说话时打断 AI 音频
          playerRef.current?.flush()
          break
        case "conversation.item.input_audio_transcription.completed":
          if (data.transcript) {
            setMessages(prev => [...prev, { id: `user-${Date.now()}`, role: "user", content: data.transcript, timestamp: new Date() }])
          }
          break
        case "response.audio_transcript.delta":
          if (data.delta) setCurrentTranscript(prev => prev + data.delta)
          break
        case "response.audio_transcript.done":
          if (data.transcript) {
            setMessages(prev => [...prev, { id: `ai-${Date.now()}`, role: "assistant", content: data.transcript, timestamp: new Date() }])
            setCurrentTranscript("")
          }
          break
        case "response.audio.delta":
          if (data.delta) playAudio(data.delta)
          break
        case "error":
          console.error("WebSocket 错误:", data.error)
          toast.error(data.error?.message || "连接错误")
          break
        default:
          break
      }
    } catch (e) {
      console.error("解析消息失败:", e)
    }
  }, [playAudio, currentVoice])

  // ---- 清理所有媒体资源 ----
  const cleanupMedia = useCallback(() => {
    if (sourceNodeRef.current) { try { sourceNodeRef.current.disconnect() } catch { /* */ } sourceNodeRef.current = null }
    if (scriptProcessorRef.current) { try { scriptProcessorRef.current.disconnect() } catch { /* */ } scriptProcessorRef.current = null }
    if (mediaStreamRef.current) { mediaStreamRef.current.getTracks().forEach(t => t.stop()); mediaStreamRef.current = null }
    if (videoRef.current) videoRef.current.srcObject = null
    if (playerRef.current) { playerRef.current.destroy(); playerRef.current = null }
    console.log("媒体资源已清理")
  }, [])

  const closeWs = useCallback(() => {
    if (wsRef.current) { try { wsRef.current.close() } catch { /* */ } wsRef.current = null }
  }, [])

  // ---- 启动摄像头和音频采集 ----
  const startCamera = useCallback(async (front = true) => {
    try {
      const md = navigator.mediaDevices
      if (!md || !md.getUserMedia) { toast.error("请使用 HTTPS 访问"); return false }
      const stream = await md.getUserMedia({
        video: { facingMode: front ? "user" : "environment", width: 640, height: 480 },
        audio: { echoCancellation: true, noiseSuppression: true, sampleRate: { ideal: 16000 } },
      })
      mediaStreamRef.current = stream
      if (videoRef.current) videoRef.current.srcObject = stream

      const AudioCtx = window.AudioContext || (window as unknown as { webkitAudioContext: typeof AudioContext }).webkitAudioContext
      // 不强制 sampleRate，使用设备默认值（移动端兼容性更好）
      const ctx = new AudioCtx()
      audioContextRef.current = ctx
      const source = ctx.createMediaStreamSource(stream)
      sourceNodeRef.current = source
      const actualSampleRate = ctx.sampleRate
      console.log("实际采样率:", actualSampleRate)

      // 使用 ScriptProcessorNode 采集原始音频，重采样到 16kHz 后发送
      const bufferSize = actualSampleRate >= 48000 ? 4096 : 2048
      const processor = ctx.createScriptProcessor(bufferSize, 1, 1)
      scriptProcessorRef.current = processor
      processor.onaudioprocess = (e) => {
        if (isMutedRef.current) return
        const ws = wsRef.current
        if (!ws || ws.readyState !== WebSocket.OPEN) return
        const rawData = e.inputBuffer.getChannelData(0)
        // 重采样到 16000Hz（移动端设备可能是 44100/48000）
        const resampled = resampleTo16k(rawData, actualSampleRate)
        const base64 = float32ToBase64(resampled)
        ws.send(JSON.stringify({ type: "input_audio_buffer.append", audio: base64 }))
      }
      // iOS Safari 需要用户交互后 resume
      if (ctx.state === "suspended") await ctx.resume()
      source.connect(processor)
      processor.connect(ctx.destination)
      return true
    } catch (error) {
      console.error("启动摄像头失败:", error)
      toast.error("无法访问摄像头或麦克风，请确保已授权")
      cleanupMedia()
      return false
    }
  }, [cleanupMedia])

  // ---- 连接 WebSocket ----
  const connectWebSocket = useCallback(async () => {
    if (wsRef.current?.readyState === WebSocket.OPEN) return
    setIsConnecting(true)
    playerRef.current = new AudioStreamPlayer(24000, 4096)
    const cameraStarted = await startCamera()
    if (!cameraStarted) { setIsConnecting(false); return }

    const wsProtocol = window.location.protocol === "https:" ? "wss:" : "ws:"
    const wsUrl = `${wsProtocol}//${window.location.host}/api-backend/ws/omni-realtime`
    const ws = new WebSocket(wsUrl)
    wsRef.current = ws
    ws.onopen = () => console.log("WebSocket 连接已建立")
    ws.onmessage = handleWsMessage
    ws.onerror = () => { toast.error("连接失败，请重试"); setIsConnecting(false) }
    ws.onclose = (event) => {
      console.log("WebSocket 连接关闭:", event.code, event.reason)
      setIsConnected(false); setIsConnecting(false)
      cleanupMedia()
      if (audioContextRef.current) { audioContextRef.current.close().catch(() => {}); audioContextRef.current = null }
    }
  }, [startCamera, handleWsMessage, cleanupMedia])

  const endCall = useCallback(() => {
    cleanupMedia(); closeWs()
    if (audioContextRef.current) { audioContextRef.current.close().catch(() => {}); audioContextRef.current = null }
    setIsConnected(false); setIsConnecting(false); setIsMuted(false)
    setIsVideoOff(false); setIsSpeakerMuted(false); setShowVoicePanel(false)
    setMessages([]); setCurrentTranscript("")
    onClose()
  }, [cleanupMedia, closeWs, onClose])

  const switchVoice = useCallback((voiceId: string) => {
    setCurrentVoice(voiceId)
    setShowVoicePanel(false)
    if (wsRef.current?.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify({
        type: "session.update",
        event_id: `evt_${crypto.randomUUID()}`,
        session: { voice: voiceId },
      }))
    }
  }, [])

  const toggleMute = useCallback(() => setIsMuted(prev => !prev), [])
  const switchCamera = useCallback(async () => {
    const stream = mediaStreamRef.current
    if (!stream) return
    const front = !isFrontCamera
    // 停掉旧视频轨道
    stream.getVideoTracks().forEach(t => t.stop())
    try {
      const md = navigator.mediaDevices
      const newStream = await md.getUserMedia({
        video: { facingMode: front ? "user" : "environment", width: 640, height: 480 },
      })
      newStream.getAudioTracks().forEach(t => stream.addTrack(t))
      mediaStreamRef.current = newStream
      if (videoRef.current) videoRef.current.srcObject = newStream
      // 重新绑定音频采集
      if (sourceNodeRef.current && audioContextRef.current) {
        try { sourceNodeRef.current.disconnect() } catch { /* */ }
        const source = audioContextRef.current.createMediaStreamSource(newStream)
        sourceNodeRef.current = source
        if (scriptProcessorRef.current) source.connect(scriptProcessorRef.current)
      }
      setIsFrontCamera(front)
    } catch {
 toast.error("切换摄像头失败")
    }
  }, [isFrontCamera])

  const toggleVideo = useCallback(() => {
    if (mediaStreamRef.current) {
      const vt = mediaStreamRef.current.getVideoTracks()[0]
      if (vt) { vt.enabled = isVideoOff; setIsVideoOff(prev => !prev) }
    }
  }, [isVideoOff])
  const toggleSpeaker = useCallback(() => setIsSpeakerMuted(prev => !prev), [])

  useEffect(() => {
    if (isOpen && !isConnected && !isConnecting) connectWebSocket()
  }, [isOpen, isConnected, isConnecting, connectWebSocket])
  useEffect(() => { return () => { cleanupMedia(); closeWs() } }, [])

  if (!isOpen) return null

  return (
    <div className="fixed inset-0 z-[100] flex flex-col bg-gradient-to-b from-[var(--background)] to-[var(--accent-1-muted)]">
      {/* 顶部状态栏 + 控制按钮 */}
      <div className="relative px-3 py-2.5 border-b border-white/20 bg-white/10 backdrop-blur-md">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <div className={cn("w-2 h-2 rounded-full", isConnecting ? "bg-yellow-500 animate-pulse" : isConnected ? "bg-green-500" : "bg-red-500")} />
            <span className="text-sm font-medium text-[var(--foreground)]">
              {isConnecting ? "连接中..." : isConnected ? "视频通话中" : "未连接"}
            </span>
          </div>
          <button onClick={endCall} className="p-2 rounded-full bg-[var(--critical)] text-white hover:opacity-90 transition-opacity">
            <PhoneOff className="h-5 w-5" />
          </button>
        </div>
        {/* 控制按钮行 */}
        <div className="flex items-center justify-center gap-3 mt-2">
          <button onClick={toggleMute} className={cn("p-3 rounded-full transition-all", isMuted ? "bg-[var(--critical)] text-white" : "bg-white/50 text-[var(--foreground)] hover:bg-white/70")}>
            {isMuted ? <MicOff className="h-5 w-5" /> : <Mic className="h-5 w-5" />}
          </button>
          <button onClick={toggleVideo} className={cn("p-3 rounded-full transition-all", isVideoOff ? "bg-[var(--critical)] text-white" : "bg-white/50 text-[var(--foreground)] hover:bg-white/70")}>
            {isVideoOff ? <VideoOff className="h-5 w-5" /> : <Video className="h-5 w-5" />}
          </button>
          <button onClick={switchCamera} className="p-3 rounded-full bg-white/50 text-[var(--foreground)] hover:bg-white/70 transition-all">
            <RefreshCw className="h-5 w-5" />
          </button>
          <button onClick={(e) => { e.stopPropagation(); setShowVoicePanel(prev => !prev) }}
            className={cn("flex items-center gap-1.5 px-3.5 py-2 rounded-full transition-all text-[13px] font-medium", showVoicePanel ? "bg-[var(--accent-1)] text-white" : "bg-white/50 text-[var(--foreground)] hover:bg-white/70")}>
            <Music className="h-4 w-4" />
            <span>{currentVoice}</span>
          </button>
          <button onClick={toggleSpeaker} className={cn("p-3 rounded-full transition-all", isSpeakerMuted ? "bg-[var(--critical)] text-white" : "bg-white/50 text-[var(--foreground)] hover:bg-white/70")}>
            {isSpeakerMuted ? <VolumeX className="h-5 w-5" /> : <Volume2 className="h-5 w-5" />}
          </button>
        </div>
        {/* 音色选择面板 */}
        {showVoicePanel && (
          <div className="absolute top-full left-0 right-0 mt-1 mx-2 bg-white rounded-2xl shadow-xl border border-[var(--card-border)] overflow-hidden z-50" onClick={e => e.stopPropagation()}>
            <div className="px-4 py-2.5 border-b border-gray-100">
              <span className="text-xs font-semibold text-[var(--foreground-muted)]">切换音色</span>
            </div>
            <div className="py-1">
              {VOICES.map(v => (
                <button key={v.id} onClick={() => switchVoice(v.id)}
                  className={cn("w-full text-left px-4 py-2.5 flex items-center justify-between transition-colors", v.id === currentVoice ? "bg-[var(--accent-1)]/10" : "hover:bg-gray-50")}>
                  <div>
                    <span className={cn("text-[14px] font-medium", v.id === currentVoice ? "text-[var(--accent-1)]" : "text-[var(--foreground)]")}>{v.label}</span>
                    <span className="text-[12px] text-[var(--foreground-muted)] ml-2">{v.desc}</span>
                  </div>
                  {v.id === currentVoice && <span className="text-[12px] text-[var(--accent-1)]">当前</span>}
                </button>
              ))}
            </div>
          </div>
        )}
      </div>

      {/* 主要内容区 */}
      <div className="flex-1 flex flex-col md:flex-row overflow-hidden">
        {/* 左侧：视频 */}
        <div className="relative w-full md:w-1/2 h-1/2 md:h-full bg-black/5">
          <video ref={videoRef} autoPlay playsInline muted className={cn("w-full h-full object-cover", isVideoOff && "opacity-0")} />
          {isVideoOff && (
            <div className="absolute inset-0 flex items-center justify-center bg-[var(--accent-1-muted)]">
              <div className="flex flex-col items-center gap-2">
                <div className="w-20 h-20 rounded-full bg-[var(--accent-1)]/20 flex items-center justify-center"><User className="w-10 h-10 text-[var(--accent-1)]" /></div>
                <span className="text-sm text-[var(--foreground-muted)]">摄像头已关闭</span>
              </div>
            </div>
          )}
          <div className="absolute bottom-4 right-4 w-32 h-32 md:w-40 md:h-40 rounded-2xl overflow-hidden border-2 border-white/30 shadow-lg bg-[var(--accent-2-muted)]">
            <div className="w-full h-full flex items-center justify-center"><Bot className="w-12 h-12 md:w-16 md:h-16 text-[var(--accent-2)]" /></div>
            {isConnected && <div className="absolute bottom-2 left-0 right-0 text-center"><span className="text-xs font-medium text-[var(--foreground)] bg-black/30 px-2 py-0.5 rounded-full">{currentVoice}</span></div>}
          </div>
        </div>

        {/* 右侧：对话 */}
        <div className="w-full md:w-1/2 h-1/2 md:h-full flex flex-col border-t md:border-t-0 md:border-l border-white/20 bg-white/5 backdrop-blur-sm">
          <div className="px-4 py-3 border-b border-white/20">
            <h3 className="text-sm font-semibold text-[var(--foreground)]">对话记录</h3>
          </div>
          <div className="flex-1 overflow-y-auto px-4 py-3 space-y-3">
            {messages.length === 0 && !currentTranscript && (
              <div className="flex flex-col items-center justify-center h-full text-center">
                <Bot className="w-10 h-10 text-[var(--accent-2)] mb-3" />
                <p className="text-sm text-[var(--foreground-muted)]">开始说话吧，孕期小伴正在听...</p>
              </div>
            )}
            {messages.map((msg) => (
              <div key={msg.id} className={cn("flex flex-col animate-in fade-in slide-in-from-bottom-2 duration-200", msg.role === "user" ? "items-end" : "items-start")}>
                <div className={cn("max-w-[80%] rounded-2xl px-4 py-2.5", msg.role === "user" ? "bg-[var(--accent-2)] text-[var(--foreground)] rounded-br-md" : "bg-white/80 text-[var(--foreground)] rounded-bl-md border border-white/50")}>
                  <p className="text-[14px] leading-relaxed">{msg.content}</p>
                </div>
                <span className="text-[11px] text-[var(--foreground-muted)] mt-1 px-1">{msg.timestamp.toLocaleTimeString("zh-CN", { hour: "2-digit", minute: "2-digit" })}</span>
              </div>
            ))}
            {currentTranscript && (
              <div className="flex flex-col items-start animate-in fade-in duration-200">
                <div className="max-w-[80%] rounded-2xl px-4 py-2.5 bg-white/80 text-[var(--foreground)] rounded-bl-md border border-white/50">
                  <p className="text-[14px] leading-relaxed">{currentTranscript}</p>
                  <span className="inline-block w-1.5 h-4 ml-1 bg-[var(--accent-2)] animate-pulse" />
                </div>
              </div>
            )}
            <div ref={messagesEndRef} />
          </div>
        </div>
      </div>

    </div>
  )
}

// 视频通话按钮组件
interface VideoCallButtonProps {
  onClick: () => void
  disabled?: boolean
}

export function VideoCallButton({ onClick, disabled }: VideoCallButtonProps) {
  return (
    <button onClick={onClick} disabled={disabled} className={cn("flex items-center gap-1.5 px-3 py-2 rounded-lg text-[13px] font-medium transition-all", "bg-[var(--accent-2)]/10 text-[var(--accent-2)] border border-[var(--accent-2)]/30", "hover:bg-[var(--accent-2)]/20 active:scale-95", disabled && "opacity-50 cursor-not-allowed")}>
      <Video className="h-4 w-4" strokeWidth={2} />
      <span>视频通话</span>
    </button>
  )
}
