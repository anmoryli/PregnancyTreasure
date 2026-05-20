import { useRouter } from "next/navigation"
import { useCallback } from "react"

/**
 * 返回上一页的 hook
 * 优先使用浏览器历史返回上一级，若历史栈不足则跳转到 defaultPath
 */
export function useBack(defaultPath: string) {
  const router = useRouter()
  return useCallback(() => {
    if (typeof window !== "undefined" && window.history.length > 1) {
      router.back()
    } else {
      router.push(defaultPath)
    }
  }, [router, defaultPath])
}
