# -*- coding: utf-8 -*-
import json, sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "app"))
import app as A

with open(os.path.expandvars(r"%TEMP%\community.json"), encoding="utf-8") as f:
    payload = json.load(f)

builds = payload.get("builds") or {}
rows = [A._norm_build(bid, b) for bid, b in builds.items()]
rows.sort(key=lambda r: (r["status"] != "retired", r["score"]), reverse=True)
for i, r in enumerate(rows[:5], 1):
    print(f"{i}. {r['name']:<22} score={r['score']:<5} playable={r['playable']} "
          f"testers={r['testers']} fps={r['fps']} repo={r['repo_url']}")
print("totals:", payload.get("totals"), "updated:", payload.get("updated"))
