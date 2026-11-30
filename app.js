"use strict";

const state = {
  games: [],
  authors: [],
  sortKey: "launchCount",
  sortDir: -1, // -1: 降順, 1: 昇順
};

const jstDateTime = new Intl.DateTimeFormat("ja-JP", {
  timeZone: "Asia/Tokyo",
  year: "numeric", month: "2-digit", day: "2-digit",
  hour: "2-digit", minute: "2-digit", hour12: false,
});
const jstDate = new Intl.DateTimeFormat("ja-JP", {
  timeZone: "Asia/Tokyo",
  year: "numeric", month: "2-digit", day: "2-digit",
});

function fmtDateTime(iso) {
  if (!iso) return "-";
  return jstDateTime.format(new Date(iso)).replace(/\//g, "-");
}
function jstDay(iso) {
  // 期間フィルタ用に JST の YYYY-MM-DD を返す
  if (!iso) return "";
  const parts = jstDate.formatToParts(new Date(iso));
  const get = (t) => parts.find((p) => p.type === t).value;
  return `${get("year")}-${get("month")}-${get("day")}`;
}
function num(n) {
  return n == null ? "-" : n.toLocaleString("ja-JP");
}

function renderCards() {
  const wrap = document.getElementById("author-cards");
  wrap.innerHTML = "";
  const mk = (name, list) => {
    const launch = list.reduce((s, g) => s + (g.launchCount || 0), 0);
    const children = list.reduce((s, g) => s + (g.children || 0), 0);
    const div = document.createElement("div");
    div.className = "card";
    div.innerHTML =
      `<div class="name"></div>` +
      `<div class="nums">作品 <b>${list.length}</b> 件<br>` +
      `起動数合計 <b>${num(launch)}</b><br>` +
      `子作品合計 <b>${num(children)}</b></div>`;
    div.querySelector(".name").textContent = name;
    wrap.appendChild(div);
  };
  mk("全体", state.games);
  // 作者名で完全一致する作者がいれば、その作者のカードも出す
  const q = document.getElementById("f-author").value.trim();
  const matched = [...new Set(state.games.map((g) => g.author))]
    .filter((a) => a === q);
  const featured = matched.length ? matched : state.authors;
  for (const a of featured) {
    const list = state.games.filter((g) => g.author === a);
    if (list.length) mk(a, list);
  }
}

function currentList() {
  const author = document.getElementById("f-author").value.trim();
  const field = document.getElementById("f-date-field").value;
  const from = document.getElementById("f-from").value;
  const to = document.getElementById("f-to").value;
  const text = document.getElementById("f-text").value.trim();

  let list = state.games.filter((g) => {
    if (author && !g.author.includes(author)) return false;
    if (text && !g.title.includes(text)) return false;
    if (from || to) {
      const day = jstDay(g[field]);
      if (!day) return false;
      if (from && day < from) return false;
      if (to && day > to) return false;
    }
    return true;
  });

  const k = state.sortKey;
  const dir = state.sortDir;
  list.sort((a, b) => {
    let va = a[k], vb = b[k];
    if (va == null) va = -Infinity;
    if (vb == null) vb = -Infinity;
    if (typeof va === "string") return dir * va.localeCompare(vb, "ja");
    return dir * (va - vb);
  });
  return list;
}

function renderTable() {
  const list = currentList();
  const MAX_ROWS = 1000;
  const shown = list.slice(0, MAX_ROWS);
  const tbody = document.querySelector("#games tbody");
  tbody.innerHTML = "";
  for (const g of shown) {
    const tr = document.createElement("tr");

    const tdId = document.createElement("td");
    tdId.className = "id";
    tdId.textContent = g.lg;

    const tdTitle = document.createElement("td");
    tdTitle.className = "title";
    if (g.icon) {
      const img = document.createElement("img");
      img.src = g.icon;
      img.alt = "";
      img.loading = "lazy";
      tdTitle.appendChild(img);
    }
    const a = document.createElement("a");
    a.href = g.url;
    a.target = "_blank";
    a.rel = "noopener";
    a.textContent = g.title;
    tdTitle.appendChild(a);

    const tdAuthor = document.createElement("td");
    tdAuthor.textContent = g.author;

    const tdLaunch = document.createElement("td");
    tdLaunch.className = "num";
    tdLaunch.textContent = num(g.launchCount);

    const tdChildren = document.createElement("td");
    tdChildren.className = "num";
    tdChildren.textContent = num(g.children);

    const tdCreated = document.createElement("td");
    tdCreated.className = "date";
    tdCreated.textContent = fmtDateTime(g.createdAt);

    const tdUpdated = document.createElement("td");
    tdUpdated.className = "date";
    tdUpdated.textContent = fmtDateTime(g.updatedAt);

    tr.append(tdId, tdTitle, tdAuthor, tdLaunch, tdChildren, tdCreated, tdUpdated);
    tbody.appendChild(tr);
  }
  document.getElementById("empty").hidden = list.length > 0;
  document.getElementById("hit-count").textContent =
    list.length > MAX_ROWS
      ? `${list.length.toLocaleString("ja-JP")} 件（上位 ${MAX_ROWS.toLocaleString("ja-JP")} 件を表示。条件で絞ってください）`
      : `${list.length.toLocaleString("ja-JP")} 件`;

  document.querySelectorAll("th.sortable").forEach((th) => {
    const arrow = th.querySelector(".arrow");
    if (arrow) arrow.remove();
    if (th.dataset.key === state.sortKey) {
      const s = document.createElement("span");
      s.className = "arrow";
      s.textContent = state.sortDir === -1 ? "▼" : "▲";
      th.appendChild(s);
    }
  });
}

async function init() {
  // データは履歴を持たない data ブランチに置く（常に最新の1件だけ）
  let res = await fetch(
    "https://raw.githubusercontent.com/stylescrush/namagame-db/data/data/games.json",
    { cache: "no-store" }
  ).catch(() => null);
  if (!res || !res.ok) {
    res = await fetch("data/games.json", { cache: "no-store" });
  }
  const data = await res.json();
  state.games = data.games;
  state.authors = data.authors;

  document.getElementById("generated-at").textContent = fmtDateTime(data.generatedAt);

  renderCards();
  renderTable();

  for (const id of ["f-author", "f-date-field", "f-from", "f-to", "f-text"]) {
    document.getElementById(id).addEventListener("input", () => {
      renderCards();
      renderTable();
    });
  }
  document.getElementById("f-clear").addEventListener("click", () => {
    document.getElementById("f-author").value = "";
    document.getElementById("f-date-field").value = "createdAt";
    document.getElementById("f-from").value = "";
    document.getElementById("f-to").value = "";
    document.getElementById("f-text").value = "";
    renderCards();
    renderTable();
  });
  document.querySelectorAll("th.sortable").forEach((th) => {
    th.addEventListener("click", () => {
      const key = th.dataset.key;
      if (state.sortKey === key) {
        state.sortDir *= -1;
      } else {
        state.sortKey = key;
        state.sortDir = key === "title" || key === "author" ? 1 : -1;
      }
      renderTable();
    });
  });
}

init();
