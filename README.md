# GTA VI PC 移植进度监控 · PortWatch Top 5

容器化监控服务，定时抓取 [PortWatch VI](https://portwatch-vi.xyz/#top) 的 Lab 评分数据，
按进度评分展示排名前 5 的社区移植 / 重编译项目，附带仓库地址、里程碑、帧率、测试者与报告数。

## 在线备用站（GitHub Pages 托管）

🔗 **备用站地址**：https://bailu12300.github.io/portwatch-monitor/backup/

> 由 GitHub Actions 每 3 小时采集一次快照，无需自建服务器即可访问；国内访问若打不开通常是 `github.io` 网络原因，挂代理即可。

仓库提供**两套形态**：

- **主站**：Flask 容器常驻，后端定时回源，前端实时轮询。
- **备用站**：纯静态页面，由 GitHub Actions 每 3 小时采集一次（回源榜单 + 调 GitHub API 补仓库活跃度），结果写回仓内 JSON，GitHub Pages 托管；不占自己服务器，主站不可用时仍可访问。

## 功能

- 后端每 5 分钟回源 `https://portwatch-vi.xyz/data/community.json`，内存缓存 Top 5。
- 前端每 30 秒轮询 `/api/top5`，进度条 / 里程碑 / 帧率 / 测试者 / 光追 / 仓库链接。
- 备用站通过 GitHub API 补充各仓库的 star、fork、issues、最近推送时间与描述。
- 响应式布局，桌面与手机单列自适应。

## 榜单口径

- 排序字段：`lab.score`（PortWatch Lab 当前评分，0–100）；已退役（retired）项目排后。
- 里程碑：加载 → 启动 → 主菜单 → 进世界 → 可游玩。
- 仓库地址：`owner/name` 自动拼成 `https://github.com/owner/name`；无公开仓库则标注「无公开仓库」。

## 目录结构

```
portwatch-monitor/
├── app/                        # 主站 Flask 容器
│   ├── app.py                  # 后端接口、定时抓取线程
│   ├── requirements.txt
│   └── static/
│       ├── index.html / style.css / app.js
├── backup/                     # 备用站纯静态页（GitHub Pages）
│   ├── index.html
│   ├── style.css
│   └── app.js                  # 读取 ../data/top5.json 渲染
├── scripts/
│   └── collect.py             # Actions 采集脚本：回源 + GitHub API → data/top5.json
├── data/
│   └── top5.json              # 备用站数据（Actions 写回）
├── .github/workflows/backup.yml# 每 3 小时采集 + 手动触发
├── Dockerfile
└── docker-compose.yml
```

## 主站部署（Docker）

容器内为纯 HTTP，监听本地回环，前置 Caddy / Nginx 反代 443 提供 HTTPS。

```bash
docker compose up -d --build
```

| 项 | 值 |
| --- | --- |
| 容器名 | `portwatch-monitor` |
| 端口 | `127.0.0.1:8445`（容器内纯 HTTP） |
| 健康检查 | `GET /health` |

### 环境变量

| 变量 | 说明 |
| --- | --- |
| `PORT` | 容器内服务端口（默认 8445） |

## 备用站（GitHub Actions + Pages）

### 工作流

`.github/workflows/backup.yml`：

- 定时：cron `0 */3 * * *`（每 3 小时，UTC）；
- 支持仓库页面 `Actions` 手动触发（`workflow_dispatch`）；
- 运行 `scripts/collect.py`：回源 community.json → 归一化 Top5 → 对各仓库调 GitHub API 取活跃度 → 写 `data/top5.json`；
- 自动把刷新后的 JSON 提交回 `main` 分支。

### 启用 GitHub Pages

1. 仓库 **Settings → Pages**；
2. **Source** 选 `Deploy from a branch`，分支 `main`，目录选根目录 `/ (root)`；
3. 保存后备用页地址为：`https://bailu12300.github.io/portwatch-monitor/backup/`。

> 备用页在 `backup/` 子目录，数据文件在 `data/`，页面用相对路径读取，子目录部署即可正常工作。

### 本地试跑采集脚本

```bash
python scripts/collect.py
# 生成 data/top5.json
```

## 接口（主站）

- `GET /health` — 健康检查 `{"ok":true}`
- `GET /api/top5` — 缓存的 Top 5、总数、官方更新时间、基准平台、错误信息
- `GET /` — 监控页面

## 已知限制

- 备用站数据为每 3 小时快照，非实时；回源失败时沿用上次缓存。
- GitHub API 未认证限额 60 次/小时；Actions 内使用 `GITHUB_TOKEN` 自动提额到 5000 次/小时。
- 本服务为只读榜单监控，不转发任何媒体流。

## 开源约定

本项目按 GPL 要求开放源码，分发时请保留开源声明。底层用到的 Flask、coturn、WebRTC、GitHub Actions 等开源组件，请遵循其各自协议。
