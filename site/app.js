"use strict";

/* AmharicEval leaderboard app.
   Data: data/results.json. Two result shapes are accepted so the file can
   evolve without breaking the site:
   A) flat rows:   {model, provider, category, score, ci95, n, date}
   B) per model:   {model, provider, date, overall:{mean,n,ci95},
                    categories:{translation:{mean,n,ci95}, ...},
                    errors:[{category, prompt, expected, prediction}]}
   Top-level errors/examples/error_examples arrays are also read.
   Scores may be 0-1 or 0-100. Empty results render honest pilot states. */

const STRINGS = {
  en: {
    navLeaderboard: "Leaderboard", navTry: "Try it", navCategories: "Categories",
    tryTitle: "Try it yourself",
    tryHint: "10 questions from the public dev set — the same kind models face, answered by you.",
    quizAnswerLabel: "Your answer", quizPlaceholder: "Type your answer…",
    quizCheck: "Check", quizNext: "Next →", quizRestart: "Restart",
    quizProgress: "Question {n} of {total}", quizScore: "Score {score} / {total}",
    quizCorrect: "✓ Correct!", quizClose: "◐ Close — half a point.",
    quizWrong: "✗ Not quite.", quizEmpty: "Type an answer first.",
    quizExpected: "Expected answer:",
    quizFinal: "You scored {score} / {total}",
    quizFinalNote: "This was the public dev pilot — not the private held-out set. Models face 250 private tasks (270 in total with the 20 public dev tasks), so your score here is a taste, not a ranking.",
    tierTitle: "What models face — 270 tasks",
    tierDev: "Public dev", tierStandard: "Private standard",
    tierHard: "Private hard / expert", tierDiff: "Private differentiator",
    tierNote: "Private tasks never appear on this site. Only public dev questions are shown here.",
    diffEasy: "Easy", diffMedium: "Medium", diffHard: "Hard", diffExpert: "Expert",
    navCompare: "Compare", navErrors: "Errors", navSubmit: "Submit",
    navApi: "API", navAbout: "About",
    tagline: "Measuring how well AI actually understands Amharic.",
    statusBadge: "v0.1 pilot — no rankings yet",
    statusBadgeResults: "v0.1 pilot — dev results, not a ranking",
    status: "270 tasks in total: 20 public dev tasks are live for inspection; the 250-task private held-out set (140 standard + 50 hard/expert + 60 differentiator tier) is built and kept private, reported per tier. Dev scores must never be quoted as a ranking.",
    statDev: "public dev tasks", statHeldout: "private held-out tasks (140 + 50 + 60)",
    statCategories: "public dev categories", statModels: "models evaluated",
    leaderboard: "Leaderboard", whatItTests: "What it tests",
    leaderboardHint: "Select a model for its full category breakdown. Tick two models to compare them.",
    categoriesHint: "Per-category scores for every evaluated model. The whisker shows the 95% confidence interval.",
    priorWork: "Tasks are written fresh in Amharic, not translated from English, on an easy-to-expert difficulty ladder. Prior work — EthioNLP/EthioBenchmark, ProverbEval, Amharic-MMLU, AfroBench — is cited in the repository; AmharicEval does not claim to be the first Amharic benchmark. Proverb wordings are traditional and attested where a source was found, or explicitly flagged for native-reviewer confirmation.",
    aboutTitle: "About Ananya",
    aboutBody: "AmharicEval is built by Ananya Derjew Zewudie, a Grade 11 student in Motta, Ethiopia.",
    aboutMethod: "Scoring is fully open: exact match, numeric match, and character n-gram F1, with Wilson or bootstrap 95% confidence intervals. Results are reported per tier (20 dev / 140 standard private / 50 hard-expert private), never pooled silently. Every published run records the model ID, prompts, and raw outputs.",
    aboutLimits: "Honest limits: this is a small pilot. Dev-set scores check format and scoring only — they are not a ranking, and no ranking will be published before held-out runs.",
    motto: "“My power is built, not inherited.”",
    footerLicense: "Code MIT · Data CC BY 4.0",
    footerUpdated: "Updated 27 December 2026",
    loading: "Loading…",
    placeholder: "Pilot — results coming. No rankings yet.",
    placeholderSub: "Held-out runs will appear here reported per tier (140 standard + 50 hard/expert), with per-category scores and confidence intervals.",
    noCategoryData: "No scores in this category yet.",
    all: "All", devTasks: "dev tasks", overall: "Overall",
    colRank: "Rank", colModel: "Model", colProvider: "Provider",
    colScore: "Score", colN: "n", colDate: "Date", colCompare: "Compare",
    compareTitle: "Compare two models", modelA: "Model A", modelB: "Model B",
    swap: "⇄ Swap", delta: "Difference (A − B)",
    compareEmpty: "Comparison needs at least two evaluated models. None are published yet — this view activates with the first results.",
    compareOne: "Only one model is evaluated so far. A second model is needed to compare.",
    sameModel: "Pick two different models to compare.",
    errorsTitle: "Error examples",
    errorsHint: "Real model mistakes, published with the prompt, the expected answer, and what the model actually said.",
    errorsEmpty: "No error examples published yet.",
    errorsEmptySub: "Placeholder — this is the structure each published mistake will use. Nothing here is a real model output.",
    sampleTag: "Placeholder structure",
    prompt: "Prompt", expected: "Expected", got: "Model said",
    task: "Task", note: "Why it failed",
    submitTitle: "Submit a model", apiTitle: "API & data",
    detailOverall: "Overall score", detailCategories: "Category breakdown",
    detailErrors: "Published errors from this model",
    noErrorsForModel: "No published error examples for this model.",
    close: "Close", copy: "Copy", copied: "Copied ✓",
    themeAuto: "Theme: auto (tap for dark)", themeDark: "Theme: dark (tap for light)",
    themeLight: "Theme: light (tap for auto)",
    viewModel: "View details for",
    ci95: "95% CI",
  },
  am: {
    navLeaderboard: "የደረጃ ሰንጠረዥ", navTry: "ሞክረው", navCategories: "ምድቦች",
    tryTitle: "እራስዎ ይሞክሩ",
    tryHint: "ከተለቀቀው የልምምድ ስብስብ 10 ጥያቄዎች — ሞዴሎች የሚገጥሟቸው ዓይነት፣ መልሱ የእርስዎ ነው።",
    quizAnswerLabel: "መልስዎ", quizPlaceholder: "መልስዎን ይጻፉ…",
    quizCheck: "ፈትሽ", quizNext: "ቀጣይ →", quizRestart: "እንደገና ጀምር",
    quizProgress: "ጥያቄ {n} ከ{total}", quizScore: "ውጤት {score} / {total}",
    quizCorrect: "✓ ትክክል ነው!", quizClose: "◐ ቀርቧል — ግማሽ ነጥብ።",
    quizWrong: "✗ አልተሳካም።", quizEmpty: "መጀመሪያ መልስ ይጻፉ።",
    quizExpected: "የሚጠበቀው መልስ፦",
    quizFinal: "ውጤትዎ {score} / {total} ነው",
    quizFinalNote: "ይህ የተለቀቀው የልምምድ ሙከራ ነው — የተደበቀው ስብስብ አይደለም። ሞዴሎች 250 የተደበቁ ጥያቄዎችን ይገጥማሉ (ከ20ዎቹ የተለቀቁ ጋር በጠቅላላው 270)፤ ስለዚህ እዚህ ያገኙት ውጤት ጣዕም እንጂ ደረጃ አይደለም።",
    tierTitle: "ሞዴሎች የሚገጥሙት — 270 ጥያቄዎች",
    tierDev: "የተለቀቀ ልምምድ", tierStandard: "የተደበቀ መደበኛ",
    tierHard: "የተደበቀ ከባድ / ባለሙያ", tierDiff: "የተደበቀ ልዩ ፈታኝ",
    tierNote: "የተደበቁ ጥያቄዎች በዚህ ገጽ ላይ ፈጽሞ አይታዩም። እዚህ የሚታዩት የተለቀቁ የልምምድ ጥያቄዎች ብቻ ናቸው።",
    diffEasy: "ቀላል", diffMedium: "መካከለኛ", diffHard: "ከባድ", diffExpert: "ባለሙያ",
    navCompare: "አወዳድር", navErrors: "ስህተቶች", navSubmit: "አስገባ",
    navApi: "API", navAbout: "ስለ እኔ",
    tagline: "AI አማርኛን በእርግጥ ምን ያህል እንደሚረዳ መለካት።",
    statusBadge: "v0.1 ሙከራ — ገና ደረጃ የለም",
    statusBadgeResults: "v0.1 ሙከራ — የልምምድ ውጤት፣ ደረጃ አይደለም",
    status: "በጠቅላላው 270 ጥያቄዎች፤ 20 የልምምድ ጥያቄዎች ለፍተሻ ተለቅቀዋል፤ የ250 ጥያቄዎች የተደበቀ ስብስብ (140 መደበኛ + 50 ከባድ/ባለሙያ + 60 ልዩ) ተገንብቷል፣ private ነው፤ ውጤቶቹ በተናጠል ደረጃ ይታተማሉ። የልምምድ ውጤትን ለደረጃ መጥቀስ አይገባም።",
    statDev: "የተለቀቁ የልምምድ ጥያቄዎች", statHeldout: "የተደበቁ ጥያቄዎች (140 + 50 + 60)",
    statCategories: "የልምምድ ምድቦች", statModels: "የተፈተኑ ሞዴሎች",
    leaderboard: "የደረጃ ሰንጠረዥ", whatItTests: "ምን ይፈትናል",
    leaderboardHint: "ሙሉ የምድብ ዝርዝሩን ለማየት ሞዴል ይምረጡ። ለማወዳደር ሁለት ሞዴሎችን ምልክት ያድርጉ።",
    categoriesHint: "ለእያንዳንዱ ሞዴል የምድብ ውጤቶች። መስመሩ የ95% እምነት ክልልን ያሳያል።",
    priorWork: "ጥያቄዎቹ ከእንግሊዝኛ ሳይተረጎሙ በአማርኛ አዲስ የተጻፉ ናቸው፤ ከቀላል እስከ ባለሙያ ደረጃ። የቀደሙ ሥራዎች — EthioNLP/EthioBenchmark፣ ProverbEval፣ Amharic-MMLU፣ AfroBench — በrepository ውስጥ ተጠቅሰዋል፤ AmharicEval የመጀመሪያው የአማርኛ benchmark እንደሆነ አይናገርም። የምሳሌያዊ አነጋገሮች ቃላት ባህላዊ ናቸው፤ ምንጭ ሲገኝ ተመዝግቧል፣ ካልተገኘም ለተናጋሪ ገምጋሚ ማረጋገጫ በግልጽ ምልክት ተደርጎበታል።",
    aboutTitle: "ስለ አናኒያ",
    aboutBody: "AmharicEval በአናኒያ ደርጀው ዘውዲኤ የተሠራ ነው፤ በሞጣ፣ ኢትዮጵያ የ11ኛ ክፍል ተማሪ።",
    aboutMethod: "ውጤት አሰጣጡ ሙሉ በሙሉ ክፍት ነው፤ exact match፣ numeric match እና character n-gram F1፣ ከWilson ወይም bootstrap 95% እምነት ክልል ጋር። ውጤቶች በተናጠል ደረጃ ይታተማሉ (20 ልምምድ / 140 መደበኛ የተደበቀ / 50 ከባድ/ባለሙያ የተደበቀ)፤ በዝምታ አይደባለቁም። እያንዳንዱ የታተመ ሙከራ የሞዴሉን መለያ፣ ጥያቄዎችን እና ጥሬ መልሶችን ይመዘግባል።",
    aboutLimits: "እውነተኛ ገደብ፤ ይህ ትንሽ ሙከራ ነው። የልምምድ ውጤቶች ቅርጸትንና ውጤት አሰጣጥን ብቻ ይፈትሻሉ — ደረጃ አይደሉም፤ የተደበቁ ሙከራዎች ከመደረጋቸው በፊት ምንም ደረጃ አይታተምም።",
    footerLicense: "ኮድ MIT · ውሂብ CC BY 4.0",
    footerUpdated: "የተዘመነው 27 ዲሴምበር 2026",
    loading: "እየጫነ ነው…",
    placeholder: "ሙከራ — ውጤቶች በቅርቡ ይመጣሉ። ገና ደረጃ የለም።",
    placeholderSub: "የተደበቁ ሙከራዎች እዚህ በተናጠል ደረጃ (140 መደበኛ + 50 ከባድ/ባለሙያ)፣ በምድብ ውጤትና በእምነት ክልል ይታያሉ።",
    noCategoryData: "በዚህ ምድብ ገና ውጤት የለም።",
    all: "ሁሉም", devTasks: "የልምምድ ጥያቄዎች", overall: "ጠቅላላ",
    colRank: "ደረጃ", colModel: "ሞዴል", colProvider: "አቅራቢ",
    colScore: "ውጤት", colN: "n", colDate: "ቀን", colCompare: "አወዳድር",
    compareTitle: "ሁለት ሞዴሎችን አወዳድር", modelA: "ሞዴል A", modelB: "ሞዴል B",
    swap: "⇄ ቀያይር", delta: "ልዩነት (A − B)",
    compareEmpty: "ለማወዳደር ቢያንስ ሁለት የተፈተኑ ሞዴሎች ያስፈልጋሉ። ገና ምንም አልታተመም — ይህ ገጽ በመጀመሪያዎቹ ውጤቶች ይጀምራል።",
    compareOne: "እስካሁን አንድ ሞዴል ብቻ ተፈትኗል። ለማወዳደር ሁለተኛ ሞዴል ያስፈልጋል።",
    sameModel: "ለማወዳደር ሁለት የተለያዩ ሞዴሎችን ይምረጡ።",
    errorsTitle: "የስህተት ምሳሌዎች",
    errorsHint: "እውነተኛ የሞዴል ስህተቶች፤ ከጥያቄው፣ ከሚጠበቀው መልስ እና ሞዴሉ በእርግጥ ከተናገረው ጋር ይታተማሉ።",
    errorsEmpty: "ገና የስህተት ምሳሌ አልታተመም።",
    errorsEmptySub: "የቦታ ያዥ — እያንዳንዱ የሚታተም ስህተት የሚጠቀመው አወቃቀር ይህ ነው። እዚህ ያለው ምንም እውነተኛ የሞዴል መልስ አይደለም።",
    sampleTag: "የቦታ ያዥ አወቃቀር",
    prompt: "ጥያቄ", expected: "የሚጠበቀው", got: "ሞዴሉ ያለው",
    task: "ተግባር", note: "ለምን እንደሳተ",
    submitTitle: "ሞዴል አስገባ", apiTitle: "API እና ውሂብ",
    detailOverall: "ጠቅላላ ውጤት", detailCategories: "የምድብ ዝርዝር",
    detailErrors: "ከዚህ ሞዴል የታተሙ ስህተቶች",
    noErrorsForModel: "ለዚህ ሞዴል የታተመ የስህተት ምሳሌ የለም።",
    close: "ዝጋ", copy: "ቅዳ", copied: "ተቅድቷል ✓",
    themeAuto: "ገጽታ፤ ራስ-ሰር (ለጨለማ ንካ)", themeDark: "ገጽታ፤ ጨለማ (ለብርሃን ንካ)",
    themeLight: "ገጽታ፤ ብርሃን (ለራስ-ሰር ንካ)",
    viewModel: "ዝርዝሩን እይ፤",
    ci95: "95% CI",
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

const CATEGORY_DESCS = {
  en: {
    "translation": "Amharic ↔ English meaning, register, terminology",
    "qa": "Short factual and reading-comprehension answers",
    "summarization": "Faithful one-sentence summaries",
    "proverbs": "Meaning of proverbs and idioms (ምሳሌያዊ አነጋገሮች)",
    "reasoning": "Everyday math and logic asked in Amharic",
    "instruction": "Explicit format, length, and language instructions",
    "code-switching": "Mixed Amharic/English and transliterated Amharic",
  },
  am: {
    "translation": "የአማርኛ ↔ እንግሊዝኛ ትርጉም፣ አክብሮትና ቃላት",
    "qa": "አጫጭር እውነታዊና የንባብ መረዳት መልሶች",
    "summarization": "ታማኝ የአንድ ዓረፍተ ነገር ማጠቃለያዎች",
    "proverbs": "የምሳሌያዊ አነጋገሮች ትርጉም",
    "reasoning": "በአማርኛ የሚጠየቅ የዕለት ተዕለት ሒሳብና አመክንዮ",
    "instruction": "ግልጽ የቅርጸት፣ ርዝመትና ቋንቋ መመሪያዎች",
    "code-switching": "የተቀላቀለ አማርኛ/እንግሊዝኛና በላቲን ፊደል የተጻፈ አማርኛ",
  },
};

let lang = "en";
try { if (localStorage.getItem("ae-lang") === "am") lang = "am"; } catch (e) {}
let categories = [];        // [{id, dev_tasks}]
let models = [];            // normalized, see normalize()
let allErrors = [];         // normalized error examples
let activeCategory = "all"; // leaderboard chip
let errorCategory = "all";  // errors chip
let comparePicks = [];      // model ids ticked on the leaderboard (max 2)
let openModelId = null;

function t(key) { return STRINGS[lang][key] || STRINGS.en[key] || key; }
function catLabel(id) {
  if (id === "overall") return t("overall");
  return (CATEGORY_LABELS[lang] && CATEGORY_LABELS[lang][id]) || id;
}
function escapeHtml(value) {
  return String(value == null ? "" : value).replace(/[&<>"']/g, (ch) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
  }[ch]));
}
function normScore(v) {
  const n = Number(v);
  if (!isFinite(n)) return null;
  return n > 1 ? n / 100 : n; // accept 0-1 or 0-100
}
function pct(score) { return score == null ? "—" : (Math.round(score * 1000) / 10) + "%"; }
function ciText(ci) {
  if (!Array.isArray(ci) || ci.length < 2) return "";
  return "[" + Math.round(normScore(ci[0]) * 100) + "–" +
    Math.round(normScore(ci[1]) * 100) + "]";
}

/* Score bar with optional 95% CI whisker; pure CSS, no chart library. */
function barHtml(entry, variant) {
  if (!entry || entry.score == null) return "";
  const w = Math.max(0, Math.min(100, entry.score * 100));
  let whisker = "";
  if (Array.isArray(entry.ci95) && entry.ci95.length >= 2) {
    const lo = Math.max(0, Math.min(100, normScore(entry.ci95[0]) * 100));
    const hi = Math.max(lo, Math.min(100, normScore(entry.ci95[1]) * 100));
    whisker = `<span class="whisker" style="left:${lo}%;width:${hi - lo}%"></span>`;
  }
  const label = pct(entry.score) +
    (entry.ci95 ? " " + t("ci95") + " " + ciText(entry.ci95) : "");
  return `<span class="bar${variant ? " " + variant : ""}" role="img" ` +
    `aria-label="${escapeHtml(label)}">` +
    `<span class="fill" style="width:${w}%"></span>${whisker}</span>`;
}
function scoreHtml(entry, variant) {
  if (!entry || entry.score == null) return "—";
  const ci = entry.ci95 ? ` <span class="ci">${ciText(entry.ci95)}</span>` : "";
  return `<span class="score-num">${pct(entry.score)}</span>${ci}` +
    barHtml(entry, variant);
}

/* ---------- data normalization (shapes A and B, see header) ---------- */
function entryOf(v) {
  if (v == null) return null;
  if (typeof v === "number") return { score: normScore(v), n: null, ci95: null };
  const score = normScore(v.mean != null ? v.mean : v.score);
  if (score == null) return null;
  return { score, n: v.n != null ? v.n : null, ci95: v.ci95 || null };
}
function normalizeError(e, fallbackModel) {
  return {
    model: e.model || fallbackModel || "",
    category: e.category || "",
    task: e.task_id || e.task || e.id || "",
    prompt: e.prompt || e.question || "",
    expected: e.expected != null ? e.expected : (e.gold != null ? e.gold : ""),
    got: e.prediction != null ? e.prediction
      : (e.output != null ? e.output : (e.got != null ? e.got : "")),
    score: normScore(e.score),
    note: e.note || e.explanation || "",
  };
}
function normalize(data) {
  categories = (data.categories || []).map((c) =>
    typeof c === "string" ? { id: c, dev_tasks: 0 } : c);
  const byId = new Map();
  const ensure = (r) => {
    const id = String(r.model_id || r.model || "unknown");
    if (!byId.has(id)) {
      byId.set(id, {
        id, name: r.model || r.model_id || id, provider: r.provider || "",
        date: r.date || "", overall: null, cats: {}, errors: [],
      });
    }
    const m = byId.get(id);
    if (!m.provider && r.provider) m.provider = r.provider;
    if (!m.date && r.date) m.date = r.date;
    return m;
  };
  (data.results || []).forEach((r) => {
    const m = ensure(r);
    if (r.categories && typeof r.categories === "object") {
      Object.entries(r.categories).forEach(([cat, v]) => {
        const e = entryOf(v);
        if (e) m.cats[cat] = e;
      });
    }
    if (r.overall) m.overall = entryOf(r.overall) || m.overall;
    if (r.category && r.score != null) {
      const e = entryOf(r);
      if (r.category === "overall") m.overall = e;
      else if (e) m.cats[r.category] = e;
    } else if (r.score != null && !r.overall) {
      m.overall = entryOf(r) || m.overall;
    }
    ["errors", "examples", "error_examples"].forEach((k) => {
      if (Array.isArray(r[k])) {
        r[k].forEach((e) => m.errors.push(normalizeError(e, m.name)));
      }
    });
  });
  if (data.overall && (data.overall.model || data.overall.model_id)) {
    // Top-level overall block for a single-model file.
    const m = ensure(data.overall);
    m.overall = entryOf(data.overall) || m.overall;
  }
  allErrors = [];
  ["errors", "examples", "error_examples"].forEach((k) => {
    if (Array.isArray(data[k])) {
      data[k].forEach((e) => allErrors.push(normalizeError(e, "")));
    }
  });
  models = Array.from(byId.values());
  models.forEach((m) => {
    if (!m.overall) { // derive overall as the n-weighted category mean
      const entries = Object.values(m.cats);
      if (entries.length) {
        let sum = 0, weight = 0;
        entries.forEach((e) => {
          const w = e.n || 1;
          sum += e.score * w; weight += w;
        });
        m.overall = { score: sum / weight, n: weight, ci95: null };
      }
    }
    m.errors.forEach((e) => { if (!e.model) e.model = m.name; });
    allErrors = allErrors.concat(m.errors);
  });
  models.sort((a, b) =>
    ((b.overall && b.overall.score) || 0) - ((a.overall && a.overall.score) || 0));
  // Surface any category present in results but missing from the list.
  const known = new Set(categories.map((c) => c.id));
  models.forEach((m) => Object.keys(m.cats).forEach((id) => {
    if (!known.has(id)) { categories.push({ id, dev_tasks: 0 }); known.add(id); }
  }));
}
function modelById(id) { return models.find((m) => m.id === id) || null; }
function entryFor(m, cat) {
  return cat === "all" || cat === "overall" ? m.overall : (m.cats[cat] || null);
}

/* ---------- leaderboard ---------- */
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
      const next = box.querySelector(`.chip[data-category="${activeCategory}"]`);
      if (next) next.focus({ preventScroll: true });
    });
  });
}

function renderLeaderboard() {
  const box = document.getElementById("leaderboard");
  const rows = models
    .map((m) => ({ m, entry: entryFor(m, activeCategory) }))
    .filter((r) => r.entry && r.entry.score != null)
    .sort((a, b) => b.entry.score - a.entry.score);
  if (rows.length === 0) {
    box.innerHTML = `<p class="placeholder">${escapeHtml(
      models.length ? t("noCategoryData") : t("placeholder"))}` +
      (models.length ? "" :
        `<span class="sub">${escapeHtml(t("placeholderSub"))}</span>`) + `</p>`;
    return;
  }
  const body = rows.map((r, index) => {
    const m = r.m;
    const checked = comparePicks.includes(m.id) ? " checked" : "";
    return `<tr><td class="num">${index + 1}</td>` +
      `<td><button type="button" class="model-btn" data-model="${escapeHtml(m.id)}"` +
      ` aria-label="${escapeHtml(t("viewModel") + " " + m.name)}">${escapeHtml(m.name)}</button></td>` +
      `<td class="hide-mobile">${escapeHtml(m.provider)}</td>` +
      `<td class="num score-cell">${scoreHtml(r.entry)}</td>` +
      `<td class="num hide-mobile">${r.entry.n != null ? escapeHtml(r.entry.n) : "—"}</td>` +
      `<td class="hide-mobile">${escapeHtml(m.date)}</td>` +
      `<td class="num"><input type="checkbox" class="compare-check" data-compare="${escapeHtml(m.id)}"` +
      ` aria-label="${escapeHtml(t("colCompare") + ": " + m.name)}"${checked}></td></tr>`;
  }).join("");
  box.innerHTML =
    `<div class="table-scroll"><table><thead><tr>` +
    `<th class="num">${t("colRank")}</th><th>${t("colModel")}</th>` +
    `<th class="hide-mobile">${t("colProvider")}</th>` +
    `<th class="num">${t("colScore")}${activeCategory !== "all"
      ? " · " + escapeHtml(catLabel(activeCategory)) : ""}</th>` +
    `<th class="num hide-mobile">${t("colN")}</th>` +
    `<th class="hide-mobile">${t("colDate")}</th>` +
    `<th class="num">${t("colCompare")}</th>` +
    `</tr></thead><tbody>${body}</tbody></table></div>`;
  box.querySelectorAll(".model-btn").forEach((b) =>
    b.addEventListener("click", () => openDetail(b.dataset.model)));
  box.querySelectorAll(".compare-check").forEach((c) =>
    c.addEventListener("change", () => toggleComparePick(c.dataset.compare, c.checked)));
}

function toggleComparePick(id, on) {
  comparePicks = comparePicks.filter((x) => x !== id);
  if (on) {
    comparePicks.push(id);
    if (comparePicks.length > 2) comparePicks.shift();
  }
  renderLeaderboard();
  if (comparePicks.length === 2) {
    document.getElementById("compare-a").value = comparePicks[0];
    document.getElementById("compare-b").value = comparePicks[1];
    renderCompare();
    selectTab("compare", false);
  }
}

/* ---------- categories: per-category breakdown chart + cards ---------- */
function renderCategoryChart() {
  const box = document.getElementById("category-chart");
  if (!models.length) { box.innerHTML = ""; return; }
  box.innerHTML = `<div class="cat-chart">` + categories.map((c) => {
    const rows = models
      .map((m) => ({ m, entry: m.cats[c.id] || null }))
      .filter((r) => r.entry)
      .sort((a, b) => b.entry.score - a.entry.score);
    const inner = rows.length ? rows.map((r) =>
      `<div class="cat-row"><span class="who">${escapeHtml(r.m.name)}</span>` +
      barHtml(r.entry) +
      `<span class="val">${pct(r.entry.score)}` +
      (r.entry.ci95 ? ` <span class="ci">${ciText(r.entry.ci95)}</span>` : "") +
      `</span></div>`).join("")
      : `<p class="hint">${escapeHtml(t("noCategoryData"))}</p>`;
    return `<div class="cat-block"><h3>${escapeHtml(catLabel(c.id))}` +
      `<span class="count">${c.dev_tasks || 0} ${escapeHtml(t("devTasks"))}</span></h3>` +
      inner + `</div>`;
  }).join("") + `</div>`;
}
function renderCategoryList() {
  const list = document.getElementById("category-list");
  list.innerHTML = categories.map((c) =>
    `<li>${escapeHtml(catLabel(c.id))} ` +
    `<span class="count">· ${c.dev_tasks || 0} ${escapeHtml(t("devTasks"))}</span>` +
    `<span class="desc">${escapeHtml(
      (CATEGORY_DESCS[lang] && CATEGORY_DESCS[lang][c.id]) || "")}</span></li>`
  ).join("");
}

/* ---------- compare two models ---------- */
function renderCompareOptions() {
  ["compare-a", "compare-b"].forEach((id, i) => {
    const sel = document.getElementById(id);
    const prev = sel.value;
    sel.innerHTML = models.map((m) =>
      `<option value="${escapeHtml(m.id)}">${escapeHtml(m.name)}</option>`).join("");
    if (models.some((m) => m.id === prev)) sel.value = prev;
    else if (models[i]) sel.value = models[i].id;
    sel.disabled = models.length < 2;
  });
  document.getElementById("compare-swap").disabled = models.length < 2;
}
function renderCompare() {
  const box = document.getElementById("compare-result");
  if (models.length < 2) {
    box.innerHTML = `<p class="placeholder">${escapeHtml(
      models.length === 1 ? t("compareOne") : t("compareEmpty"))}</p>`;
    return;
  }
  const a = modelById(document.getElementById("compare-a").value) || models[0];
  const b = modelById(document.getElementById("compare-b").value) || models[1];
  if (a.id === b.id) {
    box.innerHTML = `<p class="placeholder">${escapeHtml(t("sameModel"))}</p>`;
    return;
  }
  const cats = ["overall"].concat(categories.map((c) => c.id));
  const rows = cats.map((cat) => {
    const ea = entryFor(a, cat), eb = entryFor(b, cat);
    if (!ea && !eb) return "";
    const line = (entry, variant, wins) =>
      `<div class="vs-line">${barHtml(entry, variant) || "<span></span>"}` +
      `<span class="val${wins ? " winner" : ""}">${entry ? pct(entry.score) : "—"}` +
      (entry && entry.ci95 ? ` <span class="ci">${ciText(entry.ci95)}</span>` : "") +
      `</span></div>`;
    let delta = `<span class="delta zero">—</span>`;
    if (ea && eb) {
      const d = Math.round((ea.score - eb.score) * 1000) / 10;
      const cls = d > 0 ? "pos" : d < 0 ? "neg" : "zero";
      delta = `<span class="delta ${cls}">${d > 0 ? "+" : ""}${d} pp</span>`;
    }
    return `<div class="vs-row"><span class="cat">${escapeHtml(catLabel(cat))}</span>` +
      `<div class="vs-bars">` +
      line(ea, "", ea && eb && ea.score > eb.score) +
      line(eb, "b", ea && eb && eb.score > ea.score) +
      `</div>${delta}</div>`;
  }).join("");
  box.innerHTML =
    `<p class="legend"><span><span class="sw a"></span>${escapeHtml(a.name)}</span>` +
    `<span><span class="sw b"></span>${escapeHtml(b.name)}</span>` +
    `<span class="ci">${escapeHtml(t("delta"))}</span></p>` + rows;
}

/* ---------- error examples gallery ---------- */
function errorCard(e, placeholder) {
  const tags = [
    placeholder ? `<span class="tag sample">${escapeHtml(t("sampleTag"))}</span>` : "",
    e.model ? `<span class="tag">${escapeHtml(e.model)}</span>` : "",
    e.category ? `<span class="tag">${escapeHtml(catLabel(e.category))}</span>` : "",
    e.task ? `<span class="tag">${escapeHtml(t("task"))} ${escapeHtml(e.task)}</span>` : "",
    e.score != null ? `<span class="tag">${pct(e.score)}</span>` : "",
  ].join("");
  const field = (label, value, cls) =>
    `<div><dt>${escapeHtml(label)}</dt><dd class="${cls || ""}">` +
    `${escapeHtml(value || "—")}</dd></div>`;
  return `<article class="error-card${placeholder ? " placeholder-card" : ""}">` +
    `<h3>${tags}</h3><dl>` +
    field(t("prompt"), e.prompt) +
    field(t("expected"), e.expected, "expected") +
    field(t("got"), e.got, "got") +
    `</dl>` +
    (e.note ? `<p class="note-line"><strong>${escapeHtml(t("note"))}:</strong> ` +
      `${escapeHtml(e.note)}</p>` : "") +
    `</article>`;
}
function renderErrorChips() {
  const box = document.getElementById("error-chips");
  const present = categories.filter((c) =>
    allErrors.some((e) => e.category === c.id));
  const chips = [{ id: "all", label: t("all"), count: allErrors.length }]
    .concat(present.map((c) => ({
      id: c.id, label: catLabel(c.id),
      count: allErrors.filter((e) => e.category === c.id).length,
    })));
  box.innerHTML = chips.map((chip) =>
    `<button type="button" class="chip" data-error-category="${escapeHtml(chip.id)}"` +
    ` aria-pressed="${errorCategory === chip.id}">` +
    `${escapeHtml(chip.label)} <span class="count">(${chip.count})</span></button>`
  ).join("");
  box.querySelectorAll(".chip").forEach((button) => {
    button.addEventListener("click", () => {
      errorCategory = button.dataset.errorCategory;
      renderErrorChips();
      renderErrors();
      const next = box.querySelector(
        `.chip[data-error-category="${errorCategory}"]`);
      if (next) next.focus({ preventScroll: true });
    });
  });
}
function renderErrors() {
  const box = document.getElementById("error-gallery");
  const rows = allErrors.filter((e) =>
    errorCategory === "all" || e.category === errorCategory);
  if (!rows.length) {
    // Clearly-labelled placeholder structure; no invented model output.
    box.innerHTML = `<p class="placeholder">${escapeHtml(t("errorsEmpty"))}` +
      `<span class="sub">${escapeHtml(t("errorsEmptySub"))}</span></p>` +
      `<div class="error-grid" style="margin-top:12px">` +
      errorCard({ model: "model-name", category: "proverbs", task: "prov-000",
        prompt: "…", expected: "…", got: "…", score: null, note: "…" }, true) +
      `</div>`;
    return;
  }
  box.innerHTML = `<div class="error-grid">` +
    rows.map((e) => errorCard(e, false)).join("") + `</div>`;
}

/* ---------- model detail dialog ---------- */
function openDetail(id) {
  const m = modelById(id);
  if (!m) return;
  openModelId = id;
  const dialog = document.getElementById("model-dialog");
  document.getElementById("dialog-title").textContent = m.name;
  document.getElementById("dialog-close").setAttribute("aria-label", t("close"));
  const meta = [
    [t("colProvider"), m.provider || "—"],
    [t("colDate"), m.date || "—"],
    [t("detailOverall"), m.overall ? pct(m.overall.score) +
      (m.overall.ci95 ? " " + ciText(m.overall.ci95) : "") : "—"],
    [t("colN"), m.overall && m.overall.n != null ? String(m.overall.n) : "—"],
  ].map(([k, v]) =>
    `<div><dt>${escapeHtml(k)}</dt><dd>${escapeHtml(v)}</dd></div>`).join("");
  const catRows = categories.map((c) => {
    const e = m.cats[c.id] || null;
    return `<div class="detail-row"><span class="cat">${escapeHtml(catLabel(c.id))}</span>` +
      (e ? barHtml(e) : "<span></span>") +
      `<span class="val">${e ? pct(e.score) : "—"}` +
      (e && e.ci95 ? ` <span class="ci">${ciText(e.ci95)}</span>` : "") +
      (e && e.n != null ? ` <span class="ci">n=${escapeHtml(e.n)}</span>` : "") +
      `</span></div>`;
  }).join("");
  const errs = m.errors.length
    ? `<div class="error-grid">` + m.errors.map((e) => errorCard(e, false)).join("") + `</div>`
    : `<p class="hint">${escapeHtml(t("noErrorsForModel"))}</p>`;
  document.getElementById("dialog-body").innerHTML =
    `<dl class="meta-grid">${meta}</dl>` +
    `<h3>${escapeHtml(t("detailCategories"))}</h3>${catRows}` +
    `<h3>${escapeHtml(t("detailErrors"))}</h3>${errs}`;
  if (!dialog.open) dialog.showModal();
}
document.getElementById("dialog-close").addEventListener("click", () =>
  document.getElementById("model-dialog").close());
document.getElementById("model-dialog").addEventListener("click", (event) => {
  if (event.target === event.currentTarget) event.currentTarget.close();
});
document.getElementById("model-dialog").addEventListener("close", () => {
  openModelId = null;
});

/* ---------- submit guide & API docs (localized, code stays literal) ---------- */
const DOCS = {
  en: {
    submit: `
<div class="doc-grid">
  <div class="doc-card"><h3>1 · Run your model</h3>
    <p>Run your model zero-shot on every <code>prompt</code> in the public dev set
    (<code>data/dev.jsonl</code>). Keep the exact model ID, date, and raw outputs —
    a result without them cannot be published.</p>
    <div class="code-wrap"><button type="button" class="copy-btn" data-copy>Copy</button>
<pre>{"id": "rea-003", "prediction": "2.5"}</pre></div>
    <p>Save one JSON object per line (JSONL): the task <code>id</code> and your
    model's raw <code>prediction</code>. Do not clean up or translate the output.</p></div>
  <div class="doc-card"><h3>2 · Score it locally</h3>
    <p>Python 3.10+, standard library only — no dependencies, works offline.</p>
    <div class="code-wrap"><button type="button" class="copy-btn" data-copy>Copy</button>
<pre>python3 scripts/validate_data.py
python3 eval/run_eval.py --dry-run
python3 eval/run_eval.py --predictions preds.jsonl --json results.json</pre></div>
    <p>You get per-category means with 95% confidence intervals (Wilson for binary
    scores, bootstrap otherwise), format-failure counts, and per-task detail.</p></div>
  <div class="doc-card"><h3>3 · Open a submission</h3>
    <ol>
      <li>Fork the repository and add your predictions file under <code>results/</code>.</li>
      <li>Include model name, provider, exact model ID, run date, and decoding settings.</li>
      <li>Open a pull request. Scores are re-run from your raw predictions before publishing.</li>
    </ol></div>
  <div class="doc-card"><h3>Honesty rules</h3>
    <ul>
      <li>Dev-set numbers check format and scoring — never quote them as a ranking.</li>
      <li>Rankings publish only after held-out runs (270 tasks in total: 20 public dev + 250 private — 140 standard + 50 hard/expert + 60 differentiator — reported per tier, never pooled silently; private tasks are not public).</li>
      <li>Proverb tasks use traditional, attested wordings: record an attestation URL, or explicitly flag the wording as not found online and needing native-reviewer confirmation. Never invent a proverb.</li>
      <li>Do not train on the dev tasks and then report dev scores.</li>
      <li>Published errors show the prompt, expected answer, and raw model output.</li>
    </ul></div>
  <div class="doc-card wide"><h3>Propose a new task</h3>
    <p>Tasks are written fresh in Amharic — never copied or translated from English
    benchmarks. One clear correct answer, honest difficulty and register tags,
    acceptable spelling variants listed (homophones ሀ/ሐ/ኀ, ሰ/ሠ, ጸ/ፀ are folded
    automatically). Tag difficulty on the easy-to-expert ladder. See
    <code>CONTRIBUTING.md</code> in the repository.</p></div>
</div>`,
    api: `
<div class="doc-grid">
  <div class="doc-card"><h3>Results JSON</h3>
    <p>Everything on this site is rendered from one static file. Fetch it directly —
    no key, no rate limit beyond your host's.</p>
    <div class="code-wrap"><button type="button" class="copy-btn" data-copy>Copy</button>
<pre>GET data/results.json</pre></div>
    <div class="code-wrap"><button type="button" class="copy-btn" data-copy>Copy</button>
<pre>const res = await fetch("data/results.json");
const data = await res.json();
console.log(data.version, data.results.length);</pre></div></div>
  <div class="doc-card"><h3>Repository data</h3>
    <ul>
      <li><code>data/dev.jsonl</code> — 20 public dev tasks (CC BY 4.0)</li>
      <li><code>eval/run_eval.py</code> — scorer CLI (MIT)</li>
      <li><code>docs/methodology.md</code> — prompts, scoring, reproducibility</li>
      <li><code>docs/limitations.md</code> — what this pilot cannot claim</li>
    </ul>
    <p>Code is MIT; data is CC BY 4.0. Cite AmharicEval and keep the pilot label
    when quoting any number.</p></div>
  <div class="doc-card wide"><h3>results.json schema</h3>
    <div class="table-scroll"><table class="field-table"><thead><tr>
      <th>Field</th><th>Type</th><th>Meaning</th></tr></thead><tbody>
      <tr><td><code>version</code></td><td>string</td><td>Benchmark version, e.g. "0.1.0"</td></tr>
      <tr><td><code>status</code></td><td>string</td><td>"pilot" until held-out rankings publish</td></tr>
      <tr><td><code>categories[]</code></td><td>array</td><td>{id, dev_tasks} per category</td></tr>
      <tr><td><code>results[]</code></td><td>array</td><td>One entry per model, or one row per model × category</td></tr>
      <tr><td><code>results[].model / provider / date</code></td><td>string</td><td>Model name, provider, run date (YYYY-MM-DD)</td></tr>
      <tr><td><code>results[].overall</code></td><td>object</td><td>{mean, n, ci95:[low, high]} — scores 0–1</td></tr>
      <tr><td><code>results[].categories</code></td><td>object</td><td>Per-category {mean, n, ci95}</td></tr>
      <tr><td><code>results[].errors[]</code></td><td>array</td><td>{category, task_id, prompt, expected, prediction, note}</td></tr>
    </tbody></table></div>
    <p>Flat rows are also accepted: {model, provider, category, score, ci95, n, date}.
    Scores may be 0–1 or 0–100; the site normalizes both.</p></div>
</div>`,
  },
  am: {
    submit: `
<div class="doc-grid">
  <div class="doc-card"><h3>1 · ሞዴልዎን ያሂዱ</h3>
    <p>ሞዴልዎን በተለቀቀው የልምምድ ስብስብ (<code>data/dev.jsonl</code>) ውስጥ ባለ እያንዳንዱ
    <code>prompt</code> ላይ ያለ ምሳሌ ያሂዱ። ትክክለኛውን የሞዴል መለያ፣ ቀንና ጥሬ መልሶችን
    ይያዙ — ያለ እነዚህ ውጤት ሊታተም አይችልም።</p>
    <div class="code-wrap"><button type="button" class="copy-btn" data-copy>ቅዳ</button>
<pre>{"id": "rea-003", "prediction": "2.5"}</pre></div>
    <p>በእያንዳንዱ መስመር አንድ JSON ነገር ያስቀምጡ (JSONL)፤ የተግባሩ <code>id</code> እና
    የሞዴልዎ ጥሬ <code>prediction</code>። መልሱን አያጽዱትም፣ አይተረጉሙትም።</p></div>
  <div class="doc-card"><h3>2 · እራስዎ ውጤት ይስጡ</h3>
    <p>Python 3.10+፣ መደበኛ ቤተ-መጽሐፍት ብቻ — ምንም ተጨማሪ ነገር የለም፣ ያለ ኢንተርኔት ይሠራል።</p>
    <div class="code-wrap"><button type="button" class="copy-btn" data-copy>ቅዳ</button>
<pre>python3 scripts/validate_data.py
python3 eval/run_eval.py --dry-run
python3 eval/run_eval.py --predictions preds.jsonl --json results.json</pre></div>
    <p>የምድብ አማካኞችን ከ95% እምነት ክልል ጋር (ለሁለትዮሽ ውጤት Wilson፣ ለሌላ bootstrap)፣
    የቅርጸት ስህተት ብዛትና የእያንዳንዱ ተግባር ዝርዝር ያገኛሉ።</p></div>
  <div class="doc-card"><h3>3 · ማስገባት ይክፈቱ</h3>
    <ol>
      <li>repositoryውን fork አድርገው የትንበያ ፋይልዎን በ<code>results/</code> ውስጥ ይጨምሩ።</li>
      <li>የሞዴሉን ስም፣ አቅራቢ፣ ትክክለኛ መለያ፣ የሙከራ ቀንና ቅንብሮችን ያካትቱ።</li>
      <li>pull request ይክፈቱ። ከመታተሙ በፊት ውጤቶቹ ከጥሬ ትንበያዎ እንደገና ይሰላሉ።</li>
    </ol></div>
  <div class="doc-card"><h3>የእውነት ሕጎች</h3>
    <ul>
      <li>የልምምድ ቁጥሮች ቅርጸትንና ውጤት አሰጣጥን ይፈትሻሉ — እንደ ደረጃ ፈጽሞ አይጥቀሷቸው።</li>
      <li>ደረጃ የሚታተመው ከተደበቁ ሙከራዎች በኋላ ብቻ ነው (በጠቅላላው 270 ጥያቄዎች፦ 20 የተለቀቁ + 250 የተደበቁ — 140 መደበኛ + 50 ከባድ/ባለሙያ + 60 ልዩ — በተናጠል ደረጃ፣ በዝምታ ሳይደባለቁ፤ የተደበቁት አልተለቀቁም)።</li>
      <li>የምሳሌያዊ አነጋገር ጥያቄዎች ባህላዊ፣ የተመሰከረላቸውን ቃላት ይጠቀማሉ፤ የምንጭ አገናኝ ይመዝግቡ፣ ወይም ቃሉ በመስመር ላይ እንዳልተገኘና የተናጋሪ ገምጋሚ ማረጋገጫ እንደሚያስፈልገው በግልጽ ምልክት ያድርጉ። ምሳሌያዊ አነጋገር ፈጽሞ አይፍጠሩ።</li>
      <li>በልምምድ ጥያቄዎች ላይ አሰልጥነው የልምምድ ውጤት አያቅርቡ።</li>
      <li>የሚታተሙ ስህተቶች ጥያቄውን፣ የሚጠበቀውን መልስና ጥሬ የሞዴል መልስን ያሳያሉ።</li>
    </ul></div>
  <div class="doc-card wide"><h3>አዲስ ጥያቄ ይጠቁሙ</h3>
    <p>ጥያቄዎች በአማርኛ አዲስ ይጻፋሉ — ከእንግሊዝኛ benchmark ፈጽሞ አይገለበጡም፣ አይተረጎሙም።
    አንድ ግልጽ ትክክለኛ መልስ፣ ከቀላል እስከ ባለሙያ ያለ እውነተኛ የችግር ደረጃና የአክብሮት
    ደረጃ፣ ተቀባይነት ያላቸው የፊደል ልዩነቶች ተዘርዝረው (ሀ/ሐ/ኀ፣ ሰ/ሠ፣ ጸ/ፀ በራስ-ሰር
    ይጣመራሉ)። በrepository ውስጥ
    <code>CONTRIBUTING.md</code>ን ይመልከቱ።</p></div>
</div>`,
    api: `
<div class="doc-grid">
  <div class="doc-card"><h3>የውጤቶች JSON</h3>
    <p>በዚህ ገጽ ላይ ያለው ሁሉ ከአንድ የማይለወጥ ፋይል ይሠራል። በቀጥታ ይውሰዱት —
    ቁልፍ የለም።</p>
    <div class="code-wrap"><button type="button" class="copy-btn" data-copy>ቅዳ</button>
<pre>GET data/results.json</pre></div>
    <div class="code-wrap"><button type="button" class="copy-btn" data-copy>ቅዳ</button>
<pre>const res = await fetch("data/results.json");
const data = await res.json();
console.log(data.version, data.results.length);</pre></div></div>
  <div class="doc-card"><h3>የrepository ውሂብ</h3>
    <ul>
      <li><code>data/dev.jsonl</code> — 20 የተለቀቁ የልምምድ ጥያቄዎች (CC BY 4.0)</li>
      <li><code>eval/run_eval.py</code> — የውጤት CLI (MIT)</li>
      <li><code>docs/methodology.md</code> — ጥያቄዎች፣ ውጤት አሰጣጥ፣ እንደገና መሥራት</li>
      <li><code>docs/limitations.md</code> — ይህ ሙከራ ሊናገረው የማይችለው</li>
    </ul>
    <p>ኮዱ MIT ነው፤ ውሂቡ CC BY 4.0 ነው። ማንኛውንም ቁጥር ሲጠቅሱ AmharicEvalን
    ይጥቀሱና የሙከራ መለያውን ይጠብቁ።</p></div>
  <div class="doc-card wide"><h3>የresults.json አወቃቀር</h3>
    <div class="table-scroll"><table class="field-table"><thead><tr>
      <th>ሜዳ</th><th>ዓይነት</th><th>ትርጉም</th></tr></thead><tbody>
      <tr><td><code>version</code></td><td>string</td><td>የbenchmark ስሪት፣ ለምሳሌ "0.1.0"</td></tr>
      <tr><td><code>status</code></td><td>string</td><td>የተደበቀ ደረጃ እስኪታተም "pilot"</td></tr>
      <tr><td><code>categories[]</code></td><td>array</td><td>ለእያንዳንዱ ምድብ {id, dev_tasks}</td></tr>
      <tr><td><code>results[]</code></td><td>array</td><td>ለእያንዳንዱ ሞዴል አንድ፣ ወይም ለሞዴል × ምድብ አንድ መስመር</td></tr>
      <tr><td><code>results[].model / provider / date</code></td><td>string</td><td>የሞዴል ስም፣ አቅራቢ፣ የሙከራ ቀን (YYYY-MM-DD)</td></tr>
      <tr><td><code>results[].overall</code></td><td>object</td><td>{mean, n, ci95:[ዝቅተኛ, ከፍተኛ]} — ውጤት 0–1</td></tr>
      <tr><td><code>results[].categories</code></td><td>object</td><td>የምድብ {mean, n, ci95}</td></tr>
      <tr><td><code>results[].errors[]</code></td><td>array</td><td>{category, task_id, prompt, expected, prediction, note}</td></tr>
    </tbody></table></div>
    <p>ጠፍጣፋ መስመሮችም ይቀበላሉ፤ {model, provider, category, score, ci95, n, date}።
    ውጤት 0–1 ወይም 0–100 ሊሆን ይችላል፤ ገጹ ሁለቱንም ያስተካክላል።</p></div>
</div>`,
  },
};
function renderDocs() {
  document.getElementById("submit-body").innerHTML = DOCS[lang].submit;
  document.getElementById("api-body").innerHTML = DOCS[lang].api;
  document.querySelectorAll("[data-copy]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const pre = btn.parentElement.querySelector("pre");
      try {
        await navigator.clipboard.writeText(pre.textContent.trim());
        btn.textContent = t("copied");
        setTimeout(() => { btn.textContent = t("copy"); }, 1600);
      } catch (e) { /* clipboard unavailable: text stays selectable */ }
    });
  });
}

/* ---------- try-it demo quiz (public dev questions only) ---------- */
const QUIZ = (typeof QUIZ_QUESTIONS !== "undefined" && Array.isArray(QUIZ_QUESTIONS))
  ? QUIZ_QUESTIONS : [];
let quizIndex = 0, quizScore = 0, quizVerdict = null, quizDone = false;
function quizFmt(key, vars) {
  return t(key).replace(/\{(\w+)\}/g, (_, k) => String(vars[k]));
}
function quizNum(n) { return Number.isInteger(n) ? String(n) : String(n); }
/* Fold Ethiopic homophone families (same vowel order) + strip punctuation. */
function quizNormalize(s) {
  const families = [
    ["ሀሁሂሃሄህሆ", "ሐሑሒሓሔሕሖ"], ["ሀሁሂሃሄህሆ", "ኀኁኂኃኄኅኆ"],
    ["ሰሱሲሳሴስሶ", "ሠሡሢሣሤሥሦ"], ["ጸጹጺጻጼጽጾ", "ፀፁፂፃፄፅፆ"],
    ["አኡኢኣኤእኦ", "ዐዑዒዓዔዕዖ"],
  ];
  let out = String(s || "").toLowerCase();
  families.forEach(([base, variant]) => {
    [...variant].forEach((ch, i) => { out = out.split(ch).join([...base][i]); });
  });
  return out.replace(/[.,!?;:'"«»()።፣፤፥፦፧፨\-–—/\\]/g, " ")
    .replace(/\s+/g, " ").trim();
}
/* Ethiopic numerals ፩–፼ → number, e.g. ፯ = 7, ፷ = 60, ፻፪ = 102. */
function ethiopicNumber(s) {
  const ones = "፩፪፫፬፭፮፯፰፱", tens = "፲፳፴፵፶፷፸፹፺";
  const chars = [...String(s || "").trim()];
  if (!chars.length || !chars.every((c) => ones.includes(c) || tens.includes(c) || c === "፻" || c === "፼")) return null;
  let total = 0, current = 0;
  chars.forEach((c) => {
    if (ones.includes(c)) current += ones.indexOf(c) + 1;
    else if (tens.includes(c)) current += (tens.indexOf(c) + 1) * 10;
    else if (c === "፻") { total += (current || 1) * 100; current = 0; }
    else { total += (total + current || 1) * 10000; current = 0; }
  });
  return total + current;
}
function quizNumberOf(s) {
  const raw = String(s || "").trim();
  const eth = ethiopicNumber(raw.replace(/\s+/g, ""));
  if (eth != null) return eth;
  const m = quizNormalize(raw).match(/-?\d+(?:\.\d+)?/);
  return m ? Number(m[0]) : null;
}
function editRatio(a, b) {
  const dp = Array.from({ length: a.length + 1 }, (_, i) => [i]);
  for (let j = 1; j <= b.length; j++) dp[0][j] = j;
  for (let i = 1; i <= a.length; i++) for (let j = 1; j <= b.length; j++) {
    dp[i][j] = Math.min(dp[i - 1][j] + 1, dp[i][j - 1] + 1,
      dp[i - 1][j - 1] + (a[i - 1] === b[j - 1] ? 0 : 1));
  }
  return 1 - dp[a.length][b.length] / Math.max(a.length, b.length, 1);
}
function quizJudge(answer, q) {
  const candidates = [q.gold].concat(q.acceptable || []);
  const norm = quizNormalize(answer);
  if (candidates.some((c) => quizNormalize(c) === norm)) return "correct";
  const goldNum = quizNumberOf(q.gold), ansNum = quizNumberOf(answer);
  if (goldNum != null && ansNum != null) {
    if (ansNum === goldNum) return "correct";
    if (goldNum !== 0 && Math.abs(ansNum - goldNum) / Math.abs(goldNum) <= 0.1) return "close";
    return "wrong";
  }
  const ansTokens = norm.split(" ").filter(Boolean);
  let best = 0;
  candidates.forEach((c) => {
    const goldTokens = quizNormalize(c).split(" ").filter(Boolean);
    const hits = goldTokens.filter((tok) => ansTokens.includes(tok)).length;
    const f1 = hits ? (2 * hits) / (ansTokens.length + goldTokens.length) : 0;
    const ratio = editRatio(norm.replace(/ /g, ""),
      quizNormalize(c).replace(/ /g, ""));
    best = Math.max(best, f1, ratio * 0.9, ratio >= 0.5 ? 0.6 : 0);
  });
  return best >= 0.6 ? "close" : "wrong";
}
function renderQuiz() {
  if (!QUIZ.length) return;
  const input = document.getElementById("quiz-input");
  const typed = input.value;
  const total = QUIZ.length;
  const shown = quizDone ? total : quizIndex + (quizVerdict ? 1 : 0);
  document.getElementById("quiz-progress-text").textContent = quizDone
    ? quizFmt("quizProgress", { n: total, total })
    : quizFmt("quizProgress", { n: quizIndex + 1, total });
  document.getElementById("quiz-score-text").textContent =
    quizFmt("quizScore", { score: quizNum(quizScore), total });
  const bar = document.getElementById("quiz-progress");
  bar.setAttribute("aria-valuemax", String(total));
  bar.setAttribute("aria-valuenow", String(shown));
  bar.setAttribute("aria-label", t("tryTitle"));
  document.getElementById("quiz-progress-fill").style.width =
    (shown / total * 100) + "%";
  document.getElementById("quiz-main").hidden = quizDone;
  document.getElementById("quiz-final").hidden = !quizDone;
  if (quizDone) {
    document.getElementById("quiz-final-score").textContent =
      quizFmt("quizFinal", { score: quizNum(quizScore), total });
    return;
  }
  const q = QUIZ[quizIndex];
  document.getElementById("quiz-category").textContent = catLabel(q.category);
  document.getElementById("quiz-difficulty").textContent =
    t("diff" + q.difficulty.charAt(0).toUpperCase() + q.difficulty.slice(1));
  document.getElementById("quiz-prompt").textContent = q.prompt;
  input.placeholder = t("quizPlaceholder");
  input.value = typed;
  input.disabled = !!quizVerdict;
  document.getElementById("quiz-check").hidden = !!quizVerdict;
  document.getElementById("quiz-next").hidden = !quizVerdict;
  const fb = document.getElementById("quiz-feedback");
  if (!quizVerdict) { fb.textContent = ""; fb.className = "quiz-feedback"; return; }
  fb.className = "quiz-feedback " + quizVerdict;
  fb.textContent = t(quizVerdict === "correct" ? "quizCorrect"
    : quizVerdict === "close" ? "quizClose" : "quizWrong") +
    " " + t("quizExpected") + " " + q.gold;
}
function quizCheck() {
  const input = document.getElementById("quiz-input");
  if (quizVerdict || quizDone || !QUIZ.length) return;
  if (!input.value.trim()) {
    const fb = document.getElementById("quiz-feedback");
    fb.className = "quiz-feedback wrong";
    fb.textContent = t("quizEmpty");
    input.focus();
    return;
  }
  quizVerdict = quizJudge(input.value, QUIZ[quizIndex]);
  quizScore += quizVerdict === "correct" ? 1 : quizVerdict === "close" ? 0.5 : 0;
  renderQuiz();
  document.getElementById("quiz-next").focus();
}
function quizNext() {
  if (!quizVerdict) return;
  quizVerdict = null;
  document.getElementById("quiz-input").value = "";
  if (quizIndex + 1 >= QUIZ.length) {
    quizDone = true;
    renderQuiz();
    document.getElementById("quiz-again").focus();
    return;
  }
  quizIndex += 1;
  renderQuiz();
  document.getElementById("quiz-input").focus();
}
function quizRestart() {
  quizIndex = 0; quizScore = 0; quizVerdict = null; quizDone = false;
  document.getElementById("quiz-input").value = "";
  renderQuiz();
  document.getElementById("quiz-input").focus();
}
document.getElementById("quiz-check").addEventListener("click", quizCheck);
document.getElementById("quiz-next").addEventListener("click", quizNext);
document.getElementById("quiz-restart").addEventListener("click", quizRestart);
document.getElementById("quiz-again").addEventListener("click", quizRestart);
document.getElementById("quiz-input").addEventListener("keydown", (event) => {
  if (event.key === "Enter") { event.preventDefault(); quizCheck(); }
});

/* ---------- language, theme, tabs ---------- */
function renderAll() {
  document.getElementById("stat-dev").textContent =
    categories.reduce((s, c) => s + (c.dev_tasks || 0), 0) || 20;
  document.getElementById("stat-categories").textContent = categories.length || 7;
  document.getElementById("stat-models").textContent = models.length;
  document.getElementById("status-badge").textContent =
    t(models.length ? "statusBadgeResults" : "statusBadge");
  renderChips();
  renderLeaderboard();
  renderCategoryChart();
  renderCategoryList();
  renderCompareOptions();
  renderCompare();
  renderErrorChips();
  renderErrors();
  renderDocs();
  renderQuiz();
  if (openModelId) openDetail(openModelId);
}
function setLanguage(next) {
  const changed = next !== lang;
  lang = next;
  try { localStorage.setItem("ae-lang", lang); } catch (e) {}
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
  updateThemeButton();
  renderAll();
}

let theme = "auto";
try {
  const saved = localStorage.getItem("ae-theme");
  if (saved === "dark" || saved === "light") theme = saved;
} catch (e) {}
function applyTheme() {
  if (theme === "auto") delete document.documentElement.dataset.theme;
  else document.documentElement.dataset.theme = theme;
  try {
    if (theme === "auto") localStorage.removeItem("ae-theme");
    else localStorage.setItem("ae-theme", theme);
  } catch (e) {}
  updateThemeButton();
}
function updateThemeButton() {
  const btn = document.getElementById("btn-theme");
  btn.textContent = theme === "dark" ? "☾" : theme === "light" ? "☀" : "◐";
  btn.setAttribute("aria-label",
    t(theme === "dark" ? "themeDark" : theme === "light" ? "themeLight" : "themeAuto"));
}
document.getElementById("btn-theme").addEventListener("click", () => {
  theme = theme === "auto" ? "dark" : theme === "dark" ? "light" : "auto";
  applyTheme();
});

/* Tabbed app shell: one panel at a time, hash routing, arrow-key support. */
const TABS = ["leaderboard", "try", "categories", "compare", "errors", "submit", "api", "about"];
function selectTab(name, focus) {
  if (!TABS.includes(name)) name = "leaderboard";
  TABS.forEach((tab) => {
    const button = document.getElementById("tab-" + tab);
    const panel = document.getElementById("panel-" + tab);
    const selected = tab === name;
    button.setAttribute("aria-selected", String(selected));
    button.tabIndex = selected ? 0 : -1;
    panel.hidden = !selected;
    if (selected) {
      button.scrollIntoView({ block: "nearest", inline: "nearest" });
      if (focus) button.focus();
    }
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
document.getElementById("compare-a").addEventListener("change", renderCompare);
document.getElementById("compare-b").addEventListener("change", renderCompare);
document.getElementById("compare-swap").addEventListener("click", () => {
  const a = document.getElementById("compare-a");
  const b = document.getElementById("compare-b");
  [a.value, b.value] = [b.value, a.value];
  renderCompare();
});
document.getElementById("btn-en").addEventListener("click", () => setLanguage("en"));
document.getElementById("btn-am").addEventListener("click", () => setLanguage("am"));

applyTheme();
renderQuiz();
selectTab(location.hash.replace("#", ""), false);
fetch("data/results.json")
  .then((res) => res.json())
  .then((data) => { normalize(data); setLanguage(lang); })
  .catch(() => setLanguage(lang));
