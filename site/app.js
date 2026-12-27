"use strict";

const STRINGS = {
  en: {
    navLeaderboard: "Leaderboard", navCategories: "Categories", navAbout: "About",
    tagline: "Measuring how well AI actually understands Amharic.",
    statusBadge: "v0.1 pilot — no rankings yet",
    status: "20 public dev tasks are live for inspection; the 140-task held-out test set is in preparation. Dev scores must never be quoted as a ranking.",
    statDev: "public dev tasks", statHeldout: "held-out tasks planned",
    statCategories: "categories", statRankings: "rankings published",
    leaderboard: "Leaderboard", whatItTests: "What it tests",
    priorWork: "Tasks are written fresh in Amharic, not translated from English. Prior work — EthioNLP, ProverbEval, EthioBenchmark — is cited in the repository; AmharicEval does not claim to be the first Amharic benchmark.",
    aboutTitle: "About Ananya",
    aboutBody: "AmharicEval is built by Ananya Derjew Zewudie, a Grade 11 student in Motta, Ethiopia, building software phone-only.",
    motto: "“My power is built, not inherited.”",
    footerLicense: "Code MIT · Data CC BY 4.0",
    footerUpdated: "Updated 27 December 2026",
    loading: "Loading…",
    placeholder: "Pilot — results coming. No rankings yet.",
    all: "All", devTasks: "dev tasks",
    colRank: "Rank", colModel: "Model", colProvider: "Provider",
    colCategory: "Category", colScore: "Score", colN: "n", colDate: "Date",
  },
  am: {
    navLeaderboard: "የደረጃ ሰንጠረዥ", navCategories: "ምድቦች", navAbout: "ስለ እኔ",
    tagline: "AI አማርኛን በእርግጥ ምን ያህል እንደሚረዳ መለካት።",
    statusBadge: "v0.1 ሙከራ — ገና ደረጃ የለም",
    status: "20 የልምምድ ጥያቄዎች ለፍተሻ ተለቅቀዋል፤ የ140 ጥያቄዎች የተደበቀ የፈተና ስብስብ እየተዘጋጀ ነው። የልምምድ ውጤትን ለደረጃ መጥቀስ አይገባም።",
    statDev: "የተለቀቁ የልምምድ ጥያቄዎች", statHeldout: "የታቀዱ የተደበቁ ጥያቄዎች",
    statCategories: "ምድቦች", statRankings: "የታተሙ ደረጃዎች",
    leaderboard: "የደረጃ ሰንጠረዥ", whatItTests: "ምን ይፈትናል",
    priorWork: "ጥያቄዎቹ ከእንግሊዝኛ ሳይተረጎሙ በአማርኛ አዲስ የተጻፉ ናቸው። የቀደሙ ሥራዎች — EthioNLP፣ ProverbEval፣ EthioBenchmark — በrepository ውስጥ ተጠቅሰዋል፤ AmharicEval የመጀመሪያው የአማርኛ benchmark እንደሆነ አይናገርም።",
    aboutTitle: "ስለ አናኒያ",
    aboutBody: "AmharicEval በአናኒያ ደርጀው ዘውዲኤ የተሠራ ነው፤ በሞጣ፣ ኢትዮጵያ የ11ኛ ክፍል ተማሪ ሲሆን በስልክ ብቻ software ይገነባል።",
    motto: "«ኃይሌን የምሠራው እንጂ የምወርሰው አይደለም።»",
    footerLicense: "ኮድ MIT · ውሂብ CC BY 4.0",
    footerUpdated: "የተዘመነው 27 ዲሴምበር 2026",
    loading: "እየጫነ ነው…",
    placeholder: "ሙከራ — ውጤቶች በቅርቡ ይመጣሉ። ገና ደረጃ የለም።",
    all: "ሁሉም", devTasks: "የልምምድ ጥያቄዎች",
    colRank: "ደረጃ", colModel: "ሞዴል", colProvider: "አቅራቢ",
    colCategory: "ምድብ", colScore: "ውጤት", colN: "n", colDate: "ቀን",
  },
};

const CATEGORY_LABELS = {
  en: {
    "translation": "Translation", "qa": "QA",
    "summarization": "Summarization", "proverbs": "Proverbs",
    "reasoning": "Reasoning", "instruction": "Instruction",
    "code-switching": "Code-switching",
  },
  am: {
    "translation": "ትርጉም", "qa": "ጥያቄና መልስ",
    "summarization": "ማጠቃለያ", "proverbs": "ምሳሌያዊ አነጋገሮች",
    "reasoning": "አመክንዮ", "instruction": "መመሪያ መከተል",
    "code-switching": "የቋንቋ መቀላቀል",
  },
};

let lang = "en";
let categories = [];
let allResults = [];
let activeCategory = "all";

function t(key) { return STRINGS[lang][key] || key; }
function catLabel(id) { return CATEGORY_LABELS[lang][id] || id; }
function escapeHtml(value) {
  return String(value).replace(/[&<>"']/g, (ch) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
  }[ch]));
}

function renderChips() {
  const box = document.getElementById("category-chips");
  const total = categories.reduce((sum, c) => sum + (c.dev_tasks || 0), 0);
  const chips = [{ id: "all", label: t("all"), count: total }]
    .concat(categories.map((c) => ({
      id: c.id, label: catLabel(c.id), count: c.dev_tasks || 0,
    })));
  box.innerHTML = chips.map((chip) =>
    `<button type="button" class="chip" data-category="${escapeHtml(chip.id)}"` +
    ` aria-pressed="${activeCategory === chip.id}">` +
    `${escapeHtml(chip.label)} <span class="count">(${chip.count})</span></button>`
  ).join("");
  box.querySelectorAll(".chip").forEach((button) => {
    button.addEventListener("click", () => {
      activeCategory = button.dataset.category;
      renderChips();
      renderLeaderboard();
      // Re-rendering replaces the button; restore focus for keyboard users.
      const next = box.querySelector(
        `.chip[data-category="${activeCategory}"]`);
      if (next) next.focus({ preventScroll: true });
    });
  });
}

function renderCategoryList() {
  const list = document.getElementById("category-list");
  list.innerHTML = categories.map((c) =>
    `<li>${escapeHtml(catLabel(c.id))} ` +
    `<span class="count">· ${c.dev_tasks || 0} ${escapeHtml(t("devTasks"))}</span></li>`
  ).join("");
}

function renderLeaderboard() {
  const box = document.getElementById("leaderboard");
  const rows = allResults
    .filter((r) => activeCategory === "all" || r.category === activeCategory)
    .slice()
    .sort((a, b) => b.score - a.score);
  if (rows.length === 0) {
    box.innerHTML = `<p class="placeholder">${escapeHtml(t("placeholder"))}</p>`;
    return;
  }
  const body = rows.map((r, index) => {
    const percent = Math.round(r.score * 1000) / 10;
    const ci = Array.isArray(r.ci95)
      ? ` <span class="count">[${Math.round(r.ci95[0] * 100)}–${Math.round(r.ci95[1] * 100)}]</span>`
      : "";
    return `<tr><td class="num">${index + 1}</td>` +
      `<td>${escapeHtml(r.model)}</td>` +
      `<td class="hide-mobile">${escapeHtml(r.provider || "")}</td>` +
      `<td>${escapeHtml(catLabel(r.category))}</td>` +
      `<td class="num score-cell">${percent}%${ci}` +
      `<span class="score-bar" aria-hidden="true"><span style="width:${percent}%"></span></span></td>` +
      `<td class="num">${escapeHtml(r.n)}</td>` +
      `<td class="hide-mobile">${escapeHtml(r.date || "")}</td></tr>`;
  }).join("");
  box.innerHTML =
    `<div class="table-scroll"><table><thead><tr>` +
    `<th class="num">${t("colRank")}</th><th>${t("colModel")}</th>` +
    `<th class="hide-mobile">${t("colProvider")}</th><th>${t("colCategory")}</th>` +
    `<th class="num">${t("colScore")}</th><th class="num">${t("colN")}</th>` +
    `<th class="hide-mobile">${t("colDate")}</th>` +
    `</tr></thead><tbody>${body}</tbody></table></div>`;
}

function setLanguage(next) {
  const changed = next !== lang;
  lang = next;
  if (changed) {
    document.body.classList.remove("lang-switching");
    void document.body.offsetWidth; // restart the fade animation
    document.body.classList.add("lang-switching");
    setTimeout(() => document.body.classList.remove("lang-switching"), 260);
  }
  document.documentElement.lang = lang === "am" ? "am" : "en";
  document.querySelectorAll("[data-i18n]").forEach((el) => {
    el.textContent = t(el.dataset.i18n);
  });
  document.getElementById("btn-en").classList.toggle("active", lang === "en");
  document.getElementById("btn-am").classList.toggle("active", lang === "am");
  document.getElementById("btn-en").setAttribute("aria-pressed", String(lang === "en"));
  document.getElementById("btn-am").setAttribute("aria-pressed", String(lang === "am"));
  renderChips();
  renderCategoryList();
  renderLeaderboard();
}

/* Tabbed app shell: one panel at a time, hash routing, arrow-key support. */
const TABS = ["leaderboard", "categories", "about"];
function selectTab(name, focus) {
  if (!TABS.includes(name)) name = "leaderboard";
  TABS.forEach((tab) => {
    const button = document.getElementById("tab-" + tab);
    const panel = document.getElementById("panel-" + tab);
    const selected = tab === name;
    button.setAttribute("aria-selected", String(selected));
    button.tabIndex = selected ? 0 : -1;
    panel.hidden = !selected;
    if (selected && focus) button.focus();
  });
  if (location.hash !== "#" + name) {
    history.replaceState(null, "", "#" + name);
  }
}
TABS.forEach((tab, index) => {
  const button = document.getElementById("tab-" + tab);
  button.addEventListener("click", () => selectTab(tab, false));
  button.addEventListener("keydown", (event) => {
    let next = null;
    if (event.key === "ArrowRight") next = TABS[(index + 1) % TABS.length];
    if (event.key === "ArrowLeft") next = TABS[(index + TABS.length - 1) % TABS.length];
    if (event.key === "Home") next = TABS[0];
    if (event.key === "End") next = TABS[TABS.length - 1];
    if (next) { event.preventDefault(); selectTab(next, true); }
  });
});
window.addEventListener("hashchange", () =>
  selectTab(location.hash.replace("#", ""), false));
selectTab(location.hash.replace("#", ""), false);

document.getElementById("btn-en").addEventListener("click", () => setLanguage("en"));
document.getElementById("btn-am").addEventListener("click", () => setLanguage("am"));

fetch("data/results.json")
  .then((res) => res.json())
  .then((data) => {
    categories = (data.categories || []).map((c) =>
      typeof c === "string" ? { id: c, dev_tasks: 0 } : c);
    allResults = data.results || [];
    setLanguage(lang);
  })
  .catch(() => setLanguage(lang));
