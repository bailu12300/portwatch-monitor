const $ = (id) => document.getElementById(id);

function esc(s) {
  return String(s ?? "").replace(/[&<>"']/g, (c) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
  }[c]));
}

function fmtTime(iso) {
  if (!iso) return "–";
  try {
    return new Date(iso).toLocaleString("zh-CN", { hour12: false });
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

function ghHtml(gh) {
  if (!gh) return `<div class="gh-row"><span>未关联 GitHub 仓库</span></div>`;
  if (gh.error) return `<div class="gh-row"><span>仓库探测：${esc(gh.error)}</span></div>`;
  const desc = gh.description ? `<div class="gh-desc">${esc(gh.description)}</div>` : "";
  return `
    <div class="gh-row">
      <span>⭐ <b>${gh.stars ?? "–"}</b> stars</span>
      <span>⑂ <b>${gh.forks ?? "–"}</b> forks</span>
      <span>Issues <b>${gh.open_issues ?? "–"}</b></span>
      <span>最近推送 <b>${fmtTime(gh.pushed_at)}</b></span>
      ${desc}
    </div>`;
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
      ${ghHtml(b.gh)}
    </div>
  </article>`;
}

function render(data) {
  const msg = $("status-msg");
  if (data.error) {
    msg.textContent = "回源失败（沿用上次缓存）：" + data.error;
    msg.classList.add("error");
  } else {
    msg.textContent = "备用数据 · 由 GitHub Actions 每 3 小时刷新";
    msg.classList.remove("error");
  }
  $("m-testers").textContent = data.totals?.testers ?? "–";
  $("m-reports").textContent = data.totals?.reports ?? "–";
  $("m-updated").textContent = "采集时间：" + fmtTime(data.fetched_at);
  $("m-reference").textContent = data.reference ? "基准：" + data.reference : "";
  $("board").innerHTML = (data.top5 || []).map(cardHtml).join("");
}

async function load() {
  try {
    const r = await fetch("../data/top5.json", { cache: "no-store" });
    const data = await r.json();
    render(data);
  } catch (e) {
    const msg = $("status-msg");
    msg.textContent = "备用数据读取失败：" + e.message;
    msg.classList.add("error");
  }
}

load();
