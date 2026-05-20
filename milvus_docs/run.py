"""
Milvus 中文文档爬虫 v2
========================

关键修正：
  - 正确的仓库是 milvus-io/web-content (不是 milvus-docs)
  - 分支是 master (不是 v2.6.x)
  - 中文 md 路径: localization/v2.6.x/site/zh/**/*.md

验证过的路径证据 (来自 GitHub 搜索):
  localization/v2.5.x/site/zh/release_notes.md
  localization/v2.6.x/site/zh/...

策略（双路 + 自动探测）：
  路线 A: 用 GitHub Trees API 一次拿到整棵仓库树，筛选中文 md 文件
          (master 分支全量 1.5万+ 文件, Trees API 会有 truncated 警告但对我们够用,
           因为我们会用 contents API 降级补充)
  路线 B: 如果 Trees API 被截断或失败, 用 Contents API 递归遍历 localization/v{ver}/site/zh

用法：
  python milvus_docs_crawler_v2.py                  # 默认抓 v2.6.x
  python milvus_docs_crawler_v2.py --version v2.5.x
  python milvus_docs_crawler_v2.py --output ./docs --workers 8
  python milvus_docs_crawler_v2.py --token ghp_xxx  # 带 token 提速/避免限速
  python milvus_docs_crawler_v2.py --lang en        # 抓英文版而不是中文版
"""

import argparse
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import requests

try:
    from tqdm import tqdm
except ImportError:
    def tqdm(x, **kwargs):
        return x


# ============ 常量（已验证） ============
REPO_OWNER = "milvus-io"
REPO_NAME = "web-content"
BRANCH = "master"  # 重要：这个仓库用的是 master 单分支

GITHUB_API = f"https://api.github.com/repos/{REPO_OWNER}/{REPO_NAME}"
GITHUB_RAW = f"https://raw.githubusercontent.com/{REPO_OWNER}/{REPO_NAME}/{BRANCH}"

DEFAULT_VERSION = "v2.6.x"
DEFAULT_LANG = "zh"  # 可选 zh / en
DEFAULT_OUTPUT = "./milvus_docs_zh"
DEFAULT_WORKERS = 6

REQUEST_TIMEOUT = 30
RETRY_TIMES = 3
RETRY_DELAY = 2

HEADERS_BASE = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                  "AppleWebKit/537.36 (KHTML, like Gecko) "
                  "Chrome/122.0.0.0 Safari/537.36",
    "Accept": "application/vnd.github+json",
    "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
}


# ============ 工具 ============
def log(msg, level="INFO"):
    prefix = {"INFO": "[*]", "OK": "[+]", "WARN": "[!]", "ERR": "[x]"}.get(level, "[-]")
    print(f"{prefix} {msg}", flush=True)


def safe_get(url, session, max_retries=RETRY_TIMES):
    last_err = None
    for i in range(max_retries):
        try:
            r = session.get(url, timeout=REQUEST_TIMEOUT)
            if r.status_code == 200:
                return r
            if r.status_code == 404:
                return None
            if r.status_code == 403:
                # 可能是限速
                reset = r.headers.get("X-RateLimit-Reset")
                remaining = r.headers.get("X-RateLimit-Remaining", "?")
                log(f"403 Forbidden (可能触发 API 限速, 剩余 {remaining})", "WARN")
                if reset:
                    wait = max(0, int(reset) - int(time.time())) + 5
                    if wait < 120:
                        log(f"等待 {wait}s 后重试...", "WARN")
                        time.sleep(wait)
                        continue
                last_err = "403 rate limit"
                break
            last_err = f"HTTP {r.status_code}"
        except Exception as e:
            last_err = str(e)
        if i < max_retries - 1:
            time.sleep(RETRY_DELAY * (i + 1))
    if last_err:
        log(f"请求失败 {url}: {last_err}", "ERR")
    return None


def ensure_dir(path):
    Path(path).mkdir(parents=True, exist_ok=True)


def save_file(path, content):
    ensure_dir(os.path.dirname(path))
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)


# ============ 策略 A: Trees API ============
def fetch_tree(session):
    """用 Git Trees API 一次拿到整棵 master 分支"""
    url = f"{GITHUB_API}/git/trees/{BRANCH}?recursive=1"
    log(f"获取仓库目录树: {url}")
    r = safe_get(url, session)
    if not r:
        return None, True
    data = r.json()
    truncated = data.get("truncated", False)
    tree = data.get("tree", [])
    log(f"Trees API 返回 {len(tree)} 条记录 (truncated={truncated})")
    return tree, truncated


def filter_lang_md(tree, version, lang):
    """筛选 localization/{version}/site/{lang}/**/*.md"""
    prefix = f"localization/{version}/site/{lang}/"
    files = []
    for item in tree:
        if item.get("type") != "blob":
            continue
        path = item.get("path", "")
        if not path.endswith(".md"):
            continue
        if not path.startswith(prefix):
            continue
        rel = path[len(prefix):]
        files.append((path, rel))
    return files


# ============ 策略 B: Contents API 递归 ============
def list_contents_recursive(session, repo_path):
    """
    递归列出 repo_path 下所有文件。
    用于 Trees API 失败或截断时兜底。
    """
    url = f"{GITHUB_API}/contents/{repo_path}?ref={BRANCH}"
    r = safe_get(url, session)
    if not r:
        return []
    items = r.json()
    if not isinstance(items, list):
        return []
    results = []
    for it in items:
        if it.get("type") == "file":
            if it.get("name", "").endswith(".md"):
                results.append(it["path"])
        elif it.get("type") == "dir":
            results.extend(list_contents_recursive(session, it["path"]))
    return results


def discover_via_contents_api(session, version, lang):
    log(f"改用 Contents API 递归遍历 (较慢)...")
    base = f"localization/{version}/site/{lang}"
    paths = list_contents_recursive(session, base)
    prefix_len = len(base) + 1
    return [(p, p[prefix_len:]) for p in paths]


# ============ 下载 ============
def download_files(files, output_dir, session, workers):
    """多线程下载 markdown 源文件"""
    if not files:
        log("没有发现任何文件", "ERR")
        return False

    log(f"共 {len(files)} 个 md 文件，开始下载...")

    def _dl(args):
        repo_path, rel = args
        raw_url = f"{GITHUB_RAW}/{repo_path}"
        local = os.path.join(output_dir, rel)
        if os.path.exists(local):
            return "skip", rel
        # raw.githubusercontent.com 不需要 API header
        for i in range(RETRY_TIMES):
            try:
                r = requests.get(raw_url, headers={"User-Agent": HEADERS_BASE["User-Agent"]},
                                 timeout=REQUEST_TIMEOUT)
                if r.status_code == 200:
                    save_file(local, r.text)
                    return "ok", rel
                if r.status_code == 404:
                    return "404", rel
            except Exception:
                pass
            time.sleep(RETRY_DELAY * (i + 1))
        return "fail", rel

    ok = skip = fail = nf = 0
    fails = []
    with ThreadPoolExecutor(max_workers=workers) as ex:
        futs = {ex.submit(_dl, f): f for f in files}
        for fu in tqdm(as_completed(futs), total=len(futs), desc="下载中"):
            status, name = fu.result()
            if status == "ok":
                ok += 1
            elif status == "skip":
                skip += 1
            elif status == "404":
                nf += 1
            else:
                fail += 1
                fails.append(name)

    log(f"完成: 成功={ok} 跳过(已存在)={skip} 404={nf} 失败={fail}", "OK")
    if fails:
        log("失败的文件:", "WARN")
        for n in fails[:15]:
            log(f"    {n}", "WARN")
        if len(fails) > 15:
            log(f"    ... 共 {len(fails)} 个", "WARN")
    return (ok + skip) > 0


# ============ 主流程 ============
def main():
    parser = argparse.ArgumentParser(description="Milvus 中文文档爬虫 v2")
    parser.add_argument("--version", default=DEFAULT_VERSION,
                        help=f"Milvus 文档版本 (默认 {DEFAULT_VERSION})")
    parser.add_argument("--lang", default=DEFAULT_LANG, choices=["zh", "en"],
                        help="语言: zh 或 en (默认 zh)")
    parser.add_argument("--output", default=DEFAULT_OUTPUT,
                        help="输出目录")
    parser.add_argument("--workers", type=int, default=DEFAULT_WORKERS,
                        help="并发线程数")
    parser.add_argument("--token", default=os.environ.get("GITHUB_TOKEN"),
                        help="GitHub Personal Access Token (可选, 提速避免限速)")
    args = parser.parse_args()

    ensure_dir(args.output)
    log(f"仓库: {REPO_OWNER}/{REPO_NAME} (分支 {BRANCH})")
    log(f"版本: {args.version}, 语言: {args.lang}")
    log(f"目标路径: localization/{args.version}/site/{args.lang}/")
    log(f"输出目录: {os.path.abspath(args.output)}")
    log(f"并发数: {args.workers}")

    # 准备 session
    session = requests.Session()
    session.headers.update(HEADERS_BASE)
    if args.token:
        session.headers["Authorization"] = f"Bearer {args.token}"
        log("已启用 GitHub Token (限速 5000/h)")
    else:
        log("未提供 token (匿名限速 60/h, 建议设置 GITHUB_TOKEN 环境变量)", "WARN")

    # 策略 A: Trees API
    log("=" * 50)
    log("策略 A: GitHub Trees API 全量获取")
    log("=" * 50)
    tree, truncated = fetch_tree(session)

    files = []
    if tree:
        files = filter_lang_md(tree, args.version, args.lang)
        log(f"Trees API 筛选出 {len(files)} 个 {args.lang} md 文件")

    # 策略 B: 如果 Trees 被截断或没找到文件, 用 Contents API 补充
    if truncated or not files:
        if truncated:
            log("Trees 被截断, 改用 Contents API 精准遍历", "WARN")
        elif not files:
            log("Trees API 中没找到文件, 改用 Contents API 直接定位目标目录", "WARN")

        log("=" * 50)
        log("策略 B: Contents API 递归遍历")
        log("=" * 50)
        files_b = discover_via_contents_api(session, args.version, args.lang)
        log(f"Contents API 发现 {len(files_b)} 个 md 文件")
        if files_b:
            # 合并去重
            seen = {f[0] for f in files}
            for item in files_b:
                if item[0] not in seen:
                    files.append(item)

    if not files:
        log("两种策略都没找到任何文件，请检查：", "ERR")
        log(f"  1. 版本号是否存在: https://github.com/{REPO_OWNER}/{REPO_NAME}/tree/{BRANCH}/localization", "ERR")
        log(f"  2. 是否触发了 API 限速 (建议加 --token)", "ERR")
        return 1

    # 下载
    log("=" * 50)
    log(f"开始下载共 {len(files)} 个 {args.lang} md 文件")
    log("=" * 50)
    success = download_files(files, args.output, session, args.workers)

    if success:
        log(f"全部完成! 文件已保存到 {os.path.abspath(args.output)}", "OK")
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())