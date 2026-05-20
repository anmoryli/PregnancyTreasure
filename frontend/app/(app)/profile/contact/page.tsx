"use client"

import { useState } from "react"
import { useBack } from "@/lib/use-back"
import { ArrowLeft, Mail, Send } from "lucide-react"
import { Input } from "@/components/ui/input"
import { Button } from "@/components/ui/button"
import { Label } from "@/components/ui/label"
import { Textarea } from "@/components/ui/textarea"
import { toast } from "sonner"
import { useAuth } from "@/lib/auth-context"
import { apiPost } from "@/lib/api"

const SUPPORT_EMAIL = "anmory@qq.com"

export default function ContactPage() {
  const goBack = useBack("/profile/help")
  const { user } = useAuth()
  const [subject, setSubject] = useState("")
  const [content, setContent] = useState("")
  const [sending, setSending] = useState(false)

  const handleCopyEmail = () => {
    navigator.clipboard.writeText(SUPPORT_EMAIL)
    toast.success("邮箱已复制到剪贴板")
  }

  const handleSend = async () => {
    setSending(true)
    try {
      await apiPost<void>("/api/feedback/send", {
        subject: subject || "孕期宝软件 - 用户咨询",
        content: content || "",
        userId: user?.userId,
      })
      toast.success("已发送，我们会尽快回复")
      setSubject("")
      setContent("")
    } catch (e) {
      toast.error(e instanceof Error ? e.message : "发送失败，请稍后重试")
    } finally {
      setSending(false)
    }
  }

  return (
    <div className="min-h-dvh">
      <div className="sticky top-0 z-10 flex items-center gap-3 px-4 py-4" style={{ background: "rgba(255,255,255,0.45)", backdropFilter: "blur(24px) saturate(1.3)", WebkitBackdropFilter: "blur(24px) saturate(1.3)" }}>
        <button
          onClick={goBack}
          className="flex h-9 w-9 items-center justify-center rounded-full bg-secondary transition-colors active:bg-secondary/80"
        >
          <ArrowLeft className="h-5 w-5" />
        </button>
        <h1 className="text-lg font-semibold">联系客服</h1>
      </div>

      <div className="space-y-6 px-4 pb-8">
        <div className="rounded-2xl bg-card p-5">
          <div className="flex items-center gap-3">
            <div className="flex h-12 w-12 items-center justify-center rounded-full bg-primary/10 text-primary">
              <Mail className="h-6 w-6" />
            </div>
            <div>
              <p className="text-sm font-medium text-foreground">客服邮箱</p>
              <p className="mt-0.5 text-base text-muted-foreground">{SUPPORT_EMAIL}</p>
            </div>
            <Button variant="outline" size="sm" onClick={handleCopyEmail} className="ml-auto">
              复制
            </Button>
          </div>
        </div>

        <div className="space-y-4">
          <p className="text-sm font-medium text-muted-foreground">发送邮件咨询</p>
          <div>
            <Label htmlFor="subject">主题</Label>
            <Input
              id="subject"
              value={subject}
              onChange={(e) => setSubject(e.target.value)}
              placeholder="简要描述您的问题"
              className="mt-2"
            />
          </div>
          <div>
            <Label htmlFor="content">内容（可选）</Label>
            <Textarea
              id="content"
              value={content}
              onChange={(e) => setContent(e.target.value)}
              placeholder="请详细描述您遇到的问题或建议…"
              className="mt-2 min-h-[120px]"
            />
          </div>
          <Button onClick={handleSend} disabled={sending} className="w-full">
            <Send className="mr-2 h-4 w-4" />
            {sending ? "发送中…" : "发送邮件"}
          </Button>
        </div>

        <p className="text-xs text-muted-foreground">
          我们通常在 1-2 个工作日内回复。如有紧急问题，请直接发送邮件至上述地址。
        </p>
      </div>
    </div>
  )
}
