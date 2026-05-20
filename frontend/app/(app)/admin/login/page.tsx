"use client"

import { useState } from "react"
import { useRouter } from "next/navigation"
import { useAuth } from "@/lib/auth-context"
import { toast } from "sonner"
import { Lock } from "lucide-react"

export default function AdminLoginPage() {
  const router = useRouter()
  const { setUser } = useAuth()
  const [username, setUsername] = useState("")
  const [password, setPassword] = useState("")
  const [loading, setLoading] = useState(false)

  const handleLogin = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!username || !password) {
      toast.error("请输入账号和密码")
      return
    }
    setLoading(true)
    try {
      const formData = new FormData()
      formData.append("username", username)
      formData.append("password", password)
      const res = await fetch("/api-backend/api/user/login", {
        method: "POST",
        body: formData,
      })
      const data = await res.json()
      if (data.success && data.data?.isAdmin) {
        setUser(data.data)
        router.push("/admin")
      } else {
        toast.error("不是管理员账号，无法登录后台")
      }
    } catch {
      toast.error("登录失败，请重试")
    } finally {
      setLoading(false)
    }
  }

  return (
    <div style={{
      minHeight: "100vh",
      display: "flex",
      alignItems: "center",
      justifyContent: "center",
      background: "linear-gradient(135deg, #FDFAF7 0%, #F0EDEA 100%)",
      padding: "20px"
    }}>
      <div style={{
        background: "white",
        borderRadius: "24px",
        padding: "48px 40px",
        width: "100%",
        maxWidth: "400px",
        boxShadow: "0 8px 32px rgba(139, 135, 132, 0.12)"
      }}>
        <div style={{ textAlign: "center", marginBottom: "32px" }}>
          <div style={{
            width: "64px",
            height: "64px",
            background: "linear-gradient(135deg, #E3B8B0 0%, #F19C8C 100%)",
            borderRadius: "16px",
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            margin: "0 auto 16px"
          }}>
            <Lock size={28} color="white" />
          </div>
          <h1 style={{ fontSize: "24px", fontWeight: 600, color: "#3D3B39", margin: 0 }}>
            孕期宝软件 - 管理员登录
          </h1>
          <p style={{ color: "#8A8885", marginTop: "8px", fontSize: "14px" }}>
            请输入管理员账号密码
          </p>
        </div>

        <form onSubmit={handleLogin}>
          <div style={{ marginBottom: "20px" }}>
            <label style={{
              display: "block",
              fontSize: "14px",
              fontWeight: 500,
              color: "#3D3B39",
              marginBottom: "8px"
            }}>
              账号
            </label>
            <input
              type="text"
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              placeholder="请输入账号"
              style={{
                width: "100%",
                padding: "12px 16px",
                border: "1px solid rgba(139, 135, 132, 0.2)",
                borderRadius: "12px",
                fontSize: "16px",
                outline: "none",
                boxSizing: "border-box",
                transition: "border-color 0.2s"
              }}
            />
          </div>

          <div style={{ marginBottom: "24px" }}>
            <label style={{
              display: "block",
              fontSize: "14px",
              fontWeight: 500,
              color: "#3D3B39",
              marginBottom: "8px"
            }}>
              密码
            </label>
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="请输入密码"
              style={{
                width: "100%",
                padding: "12px 16px",
                border: "1px solid rgba(139, 135, 132, 0.2)",
                borderRadius: "12px",
                fontSize: "16px",
                outline: "none",
                boxSizing: "border-box",
                transition: "border-color 0.2s"
              }}
            />
          </div>

          <button
            type="submit"
            disabled={loading}
            style={{
              width: "100%",
              padding: "14px",
              background: loading ? "#ccc" : "linear-gradient(135deg, #E3B8B0 0%, #F19C8C 100%)",
              color: "white",
              border: "none",
              borderRadius: "12px",
              fontSize: "16px",
              fontWeight: 600,
              cursor: loading ? "not-allowed" : "pointer",
              transition: "opacity 0.2s"
            }}
          >
            {loading ? "登录中..." : "登录"}
          </button>
        </form>
      </div>
    </div>
  )
}