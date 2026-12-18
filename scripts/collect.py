# -*- coding: utf-8 -*-
"""
备用站采集器（GitHub Actions 每 3 小时运行）：
1. 回源 PortWatch community.json，归一化 Top5；
2. 对各项目对应的 GitHub 仓库调 GitHub API，补 star / fork / 最近推送 / issues / 描述；
3. 结果写入 data/top5.json，供 backup/ 静态备用页读取。

仅用标准库，Actions 无需安装第三方依赖。
"""
import json
import os
import re
import time
import urllib.request
import urllib.error
from datetime import datetime, timezone

SOURCE_URL = os.environ.get("SOURCE_URL", "https://portwatch-vi.xyz/data/community.json")
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_PATH = os.path.join(BASE_DIR, "data", "top5.json")
FETCH_TIMEOUT = 15
TOP_N = 5
UA = {"User-Agent": "portwatch-backup-collector/1.0"}
GITHUB_TOKEN = os.environ.get("GITHUB_TOKEN", "")

MILESTONES = [
    ("loads", "加载"),
    ("boots", "启动"),
    ("menu", "主菜单"),
    ("world", "进世界"),
    ("playable", "可游玩"),
]


def http_get(url, headers=None):
    h = dict(UA)
    if headers:
        h.update(headers)
    req = urllib.request.Request(url, headers=h)
    with urllib.request.urlopen(req, timeout=FETCH_TIMEOUT) as resp:
        return resp.read().decode("utf-8", "replace")


def repo_parts(repo_url):
    if not repo_url:
        return None
    m = re.match(r"https?://github\.com/([^/]+)/([^/]+)/?", repo_url)
    return (m.group(1), m.group(2)) if m else None


def gh_repo_info(repo_url):
    parts = repo_parts(repo_url)
    if not parts:
        return None
    owner, name = parts
    headers = {"Accept": "application/vnd.github+json"}
    if GITHUB_TOKEN:
        headers["Authorization"] = f"Bearer {GITHUB_TOKEN}"
    try:
        d = json.loads(http_get(f"https://api.github.com/repos/{owner}/{name}", headers))
        return {
            "stars": d.get("stargazers_count"),
            "forks": d.get("forks_count"),
            "open_issues": d.get("open_issues_count"),
            "pushed_at": d.get("pushed_at"),
            "description": d.get("description"),
            "fork": bool(d.get("fork")),
        }
    except urllib.error.HTTPError as e:
        return {"error": f"HTTP {e.code}"}
    except Exception as e:
        return {"error": f"{type(e).__name__}: {e}"}


def norm_build(bid, b):
    lab = b.get("lab") or {}
    gta = b.get("gta") or {}
    fps = b.get("fpsRange")
    fps_text = None
    if isinstance(fps, list) and len(fps) == 2 and fps[0] is not None:
        fps_text = f"{fps[0]:.1f} ~ {fps[1]:.1f}"
    elif isinstance(fps, list) and len(fps) == 1 and fps[0] is not None:
        fps_text = f"{fps[0]:.1f}"
    milestones = [{"key": k, "label": l, "done": bool(gta.get(k))} for k, l in MILESTONES]
    repo = (b.get("repo") or "").strip()
    repo_url = None
    if repo:
        if repo.startswith("http://") or repo.startswith("https://"):
            repo_url = repo
        elif "/" in repo:
            repo_url = "https://github.com/" + repo
    return {
        "id": bid,
        "name": b.get("name") or bid,
        "status": b.get("status") or "unknown",
        "score": round(lab.get("score") or 0, 1),
        "playable": bool(lab.get("playable")),
        "reached": lab.get("reached") or "",
        "testers": b.get("testers") or 0,
        "reports": b.get("reports") or 0,
        "fps": fps_text,
        "rt": b.get("rt"),
        "repo": repo or None,
        "repo_url": repo_url,
        "milestones": milestones,
    }


def load_old():
    try:
        with open(OUT_PATH, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return None


def main():
    now = datetime.now(timezone.utc).isoformat()
    old = load_old()
    try:
        payload = json.loads(http_get(SOURCE_URL))
        builds = payload.get("builds") or {}
        rows = [norm_build(bid, b) for bid, b in builds.items()]
        rows.sort(key=lambda r: (r["status"] != "retired", r["score"]), reverse=True)
        top5 = rows[:TOP_N]
        for row in top5:
            row["gh"] = gh_repo_info(row["repo_url"])
            time.sleep(0.3)  # 平缓 GitHub API 限额
        out = {
            "updated": payload.get("updated"),
            "source": SOURCE_URL,
            "reference": payload.get("reference"),
            "totals": payload.get("totals") or {"testers": None, "reports": None},
            "fetched_at": now,
            "collector": "github-actions",
            "top5": top5,
            "error": None,
        }
    except Exception as exc:
        # 回源失败：保留旧缓存，标注错误，避免清空备用页
        out = old or {"top5": [], "totals": {}, "source": SOURCE_URL, "top5": []}
        out["error"] = f"{type(exc).__name__}: {exc}"
        out["fetched_at"] = now

    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    with open(OUT_PATH, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print(f"collected {len(out.get('top5', []))} items -> {OUT_PATH}")


if __name__ == "__main__":
    main()
