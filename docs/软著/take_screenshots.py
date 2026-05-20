"""
软著截图脚本 - 截取孕期宝各页面截图
"""
import asyncio
import os
from playwright.async_api import async_playwright

BASE_URL = "http://localhost:3000"
SCREENSHOT_DIR = "/root/apps/yunqibao/docs/软著/screenshots"
os.makedirs(SCREENSHOT_DIR, exist_ok=True)

# 需要截图的页面列表 (路径, 文件名, 说明)
PAGES = [
    ("/", "01-home", "首页"),
    ("/records", "02-records", "记录列表"),
    ("/records/new", "03-record-new", "新建记录"),
    ("/chat", "04-chat", "AI对话"),
    ("/community", "05-community", "社区"),
    ("/health", "06-health", "健康"),
    ("/health/weight", "07-health-weight", "体重记录"),
    ("/health/fetal", "08-health-fetal", "胎儿记录"),
    ("/family", "09-family", "家庭"),
    ("/profile", "10-profile", "个人中心"),
    ("/profile/settings", "11-settings", "设置"),
    ("/articles", "12-articles", "知识文章"),
    ("/relax", "13-relax", "放松"),
    ("/tasks", "14-tasks", "待办"),
    ("/scenario", "15-scenario", "情景演绎"),
    ("/notifications", "16-notifications", "通知"),
]


async def take_screenshots():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True, args=["--no-sandbox"])
        context = await browser.new_context(
            viewport={"width": 390, "height": 844},  # iPhone 14 尺寸
            device_scale_factor=2,
        )
        page = await context.new_page()

        for path, filename, desc in PAGES:
            url = f"{BASE_URL}{path}"
            try:
                print(f"截图: {desc} ({path})...")
                await page.goto(url, wait_until="networkidle", timeout=15000)
                await page.wait_for_timeout(1000)  # 等待动画完成
                filepath = os.path.join(SCREENSHOT_DIR, f"{filename}.png")
                await page.screenshot(path=filepath, full_page=False)
                print(f"  -> {filepath}")
            except Exception as e:
                print(f"  !! 截图失败: {e}")
                # 尝试简单截图
                try:
                    await page.goto(url, timeout=10000)
                    filepath = os.path.join(SCREENSHOT_DIR, f"{filename}.png")
                    await page.screenshot(path=filepath, full_page=False)
                    print(f"  -> {filepath} (简单模式)")
                except Exception as e2:
                    print(f"  !! 最终失败: {e2}")

        await browser.close()
        print(f"\n截图完成，保存在 {SCREENSHOT_DIR}")


if __name__ == "__main__":
    asyncio.run(take_screenshots())
