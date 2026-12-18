const REFRESH = 30; // 前端轮询间隔（秒）
let countdown = REFRESH;

const $ = (id) => document.getElementById(id);

function esc(s) {
  return String(s ?? "").replace(/[&<>"']/g, (c) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
  }[c]));
}

function fmtTime(iso) {
  if (!iso) return "–";
  try {
    const d = new Date(iso);
    return d.toLocaleString("zh-CN", { hour12: false });
  } catch { return iso; }
}

function badge(status, playable) {
  if (status === "retired") return `<span class="badge retired">已退役</span>`;
  if (status === "held") return `<span class="badge">搁置</span>`;
  if (playable) return `<span class="badge playing">可游玩</span>`;
  return `<span class="badge">${esc(status)}</span>`;
}

function milestonesHtml(ms) {
  return (ms || []).map((m) =>
    `<span class="ms ${m.done ? "done" : ""}">${m.done ? "✓ " : ""}${esc(m.label)}</span>`
  ).join("");
}

function cardHtml(b, i) {
  const repo = b.repo_url
    ? `<a href="${esc(b.repo_url)}" target="_blank" rel="noopener">仓库 · ${esc(b.repo || b.id)}</a>`
    : `<span>无公开仓库</span>`;
  const fps = b.fps ? `<span>帧率 <b>${esc(b.fps)}</b></span>` : "";
  const rt = b.rt ? `<span>光追 <b>${esc(b.rt)}</b></span>` : "";
  return `
  <article class="card">
    <div class="rank">${i + 1}</div>
    <div class="card-main">
      <div class="card-head">
        <h2>${esc(b.name)}</h2>
        ${badge(b.status, b.playable)}
      </div>
      <div class="score-row">
        <div class="score-num">${b.score.toFixed(1)}%</div>
        <div class="bar"><i style="width:${Math.min(100, b.score)}%"></i></div>
      </div>
      <div class="milestones">${milestonesHtml(b.milestones)}</div>
      <div class="card-info">
        <span>测试者 <b>${b.testers}</b></span>
        <span>报告 <b>${b.reports}</b></span>
        ${fps}${rt}
        ${repo}
      </div>
    </div>
  </article>`;
}

function render(data) {
  const msg = $("status-msg");
  if (data.error) {
    msg.textContent = "回源失败：" + data.error;
    msg.classList.add("error");
  } else {
    msg.textContent = "数据已同步，每 30 秒刷新";
    msg.classList.remove("error");
  }
  $("m-testers").textContent = data.totals?.testers ?? "–";
  $("m-reports").textContent = data.totals?.reports ?? "–";
  $("m-updated").textContent = "官方数据更新：" + fmtTime(data.updated);
  $("m-reference").textContent = data.reference ? "基准：" + data.reference : "";
  $("board").innerHTML = (data.top5 || []).map(cardHtml).join("");
}

async function load() {
  try {
    const r = await fetch("/api/top5", { cache: "no-store" });
    const data = await r.json();
    render(data);
  } catch (e) {
    const msg = $("status-msg");
    msg.textContent = "本地服务连接失败：" + e.message;
    msg.classList.add("error");
  }
  countdown = REFRESH;
}

setInterval(() => {
  countdown -= 1;
  $("refresh-countdown").textContent = countdown + "s";
  if (countdown <= 0) load();
}, 1000);

load();
