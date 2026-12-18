# -*- coding: utf-8 -*-
"""PortWatch VI Top5 监控服务：定时抓取官方 community.json，展示进度前 5 的移植项目。"""
import json
import threading
import time
import urllib.request
from datetime import datetime, timezone

from flask import Flask, jsonify, send_from_directory

SOURCE_URL = "https://portwatch-vi.xyz/data/community.json"
REFRESH_SECONDS = 300      # 后端定时回源间隔
FETCH_TIMEOUT = 15
TOP_N = 5
UA = {"User-Agent": "PortWatch-Monitor/1.0 (+local lan)"}

app = Flask(__name__, static_folder="static")
LOCK = threading.Lock()
CACHE = {
    "updated": None,
    "source": SOURCE_URL,
    "totals": {"testers": None, "reports": None},
    "reference": None,
    "top5": [],
    "fetched_at": None,
    "error": None,
}

MILESTONES = [
    ("loads", "加载"),
    ("boots", "启动"),
    ("menu", "主菜单"),
    ("world", "进世界"),
    ("playable", "可游玩"),
]


def _repo_url(repo):
    if not repo:
        return None
    repo = repo.strip()
    if repo.startswith("http://") or repo.startswith("https://"):
        return repo
    if "/" in repo:
        return "https://github.com/" + repo
    return None


def _norm_build(bid, b):
    lab = b.get("lab") or {}
    gta = b.get("gta") or {}
    fps = b.get("fpsRange")
    fps_text = None
    if isinstance(fps, list) and len(fps) == 2 and fps[0] is not None:
        fps_text = f"{fps[0]:.1f} ~ {fps[1]:.1f}"
    elif isinstance(fps, list) and len(fps) == 1 and fps[0] is not None:
        fps_text = f"{fps[0]:.1f}"

    milestones = []
    for key, label in MILESTONES:
        milestones.append({"key": key, "label": label, "done": bool(gta.get(key))})

    repo = b.get("repo") or ""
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
        "repo_url": _repo_url(repo),
        "milestones": milestones,
    }


def fetch_once():
    try:
        req = urllib.request.Request(SOURCE_URL, headers=UA)
        with urllib.request.urlopen(req, timeout=FETCH_TIMEOUT) as resp:
            payload = json.loads(resp.read().decode("utf-8", "replace"))
        builds = payload.get("builds") or {}
        rows = [_norm_build(bid, b) for bid, b in builds.items()]
        # 主榜按 Lab 评分降序；退役/搁置项目排后
        rows.sort(key=lambda r: (r["status"] != "retired", r["score"]), reverse=True)
        top5 = rows[:TOP_N]
        with LOCK:
            CACHE["updated"] = payload.get("updated")
            CACHE["reference"] = payload.get("reference")
            CACHE["totals"] = payload.get("totals") or {"testers": None, "reports": None}
            CACHE["top5"] = top5
            CACHE["fetched_at"] = datetime.now(timezone.utc).isoformat()
            CACHE["error"] = None
    except Exception as exc:  # 保留旧缓存，记录错误
        with LOCK:
            CACHE["error"] = f"{type(exc).__name__}: {exc}"
            CACHE["fetched_at"] = datetime.now(timezone.utc).isoformat()


def _loop():
    fetch_once()
    while True:
        time.sleep(REFRESH_SECONDS)
        fetch_once()


@app.route("/")
def index():
    return send_from_directory(app.static_folder, "index.html")


@app.route("/health")
def health():
    return jsonify({"ok": True})


@app.route("/api/top5")
def api_top5():
    with LOCK:
        return jsonify(CACHE)


# gunicorn 以 app:app 方式导入时不会执行 __main__，线程必须在模块级启动
threading.Thread(target=_loop, daemon=True).start()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8445, debug=False)
