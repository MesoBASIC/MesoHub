"use strict";
const $ = selector => document.querySelector(selector);
const base = document.body.dataset.base;
const toggle = $("#toggle");
const nav = $("#nav");
const small = matchMedia("(max-width: 820px)");
function menu(open) {
  toggle.hidden = !small.matches;
  toggle.setAttribute("aria-expanded", String(open));
  nav.hidden = small.matches && !open;
}
menu(false);
small.addEventListener("change", () => menu(false));
toggle.addEventListener("click", () => menu(nav.hidden));
document.addEventListener("keydown", e => {
  if (e.key === "Escape" && small.matches && !nav.hidden) {
    menu(false);
    toggle.focus();
  }
});

document.querySelectorAll(".copy").forEach(button => {
  button.hidden = false;
  button.addEventListener("click", async () => {
    const code = button.closest(".sample").querySelector("code");
    const feedback = $("#feedback");
    try {
      await navigator.clipboard.writeText(code.textContent);
      button.textContent = "Copied";
      feedback.textContent = "Copied to clipboard";
    } catch {
      const range = document.createRange();
      range.selectNodeContents(code);
      getSelection().removeAllRanges();
      getSelection().addRange(range);
      feedback.textContent = "Text selected. Use your device’s Copy command.";
    }
    setTimeout(() => {
      button.textContent = "Copy";
      feedback.textContent = "";
    }, 2500);
  });
});

// A stable compiler input is compared against the registry's SemVer intersections.
function compatible(rule, version) {
  if (!version || rule === "*") return true;
  const actual = version.split(".").map(BigInt);
  return rule.split(",").every(clause => {
    const [, op, core, pre, build] = clause.trim().match(/^(<=|>=|==|<|>)?\s*(\d+\.\d+\.\d+)(-[^+]+)?(\+.*)?$/);
    const target = core.split(".").map(BigInt);
    const i = actual.findIndex((v, n) => v !== target[n]);
    const diff = i === -1 ? Number(Boolean(pre)) : Math.sign(Number(actual[i] - target[i]));
    return {"<":diff < 0, ">":diff > 0, "<=":diff <= 0, ">=":diff >= 0, "==":diff === 0 && !build}[op || "=="];
  });
}

async function catalog() {
  const response = await fetch(base + "search.json");
  if (!response.ok) throw Error("Index unavailable");
  const rows = (await response.json()).packages;
  const cards = $(".cards");
  if (!rows.length) return;
  const nodes = [...cards.children];
  if (nodes.length !== rows.length || rows.some((r,i) => nodes[i].querySelector("h3 a").pathname !== r.url))
    throw Error("Snapshot mismatch");
  const filters = $("#filters");
  const select = new Map();
  const labels = {type:"Type", category:"Category", classification:"Publisher class",
                  platform:"Platform", reu:"REU", status:"Status"};
  for (const [key,label] of Object.entries(labels)) {
    const values = [...new Set(rows.flatMap(r => r[key]))].sort();
    if (values.length < 2) continue;
    const field = document.createElement("label");
    field.textContent = label;
    const choice = document.createElement("select");
    choice.id = key;
    choice.add(new Option("All", ""));
    for (const value of values) choice.add(new Option(value, value));
    field.append(choice);
    filters.insertBefore(field, $("#reset"));
    select.set(key, choice);
  }
  const q = $("#q"), order = $("#order"), compiler = $("#compiler"), count = $("#count");
  const controls = [q, order, compiler, ...select.values()];
  const more = document.createElement("button");
  more.id = "more";
  more.textContent = "Show more packages";
  cards.after(more);
  function filter(limit = 36) {
    const terms = q.value.toLowerCase().trim().split(/\s+/).filter(Boolean);
    const version = compiler.value.trim();
    const invalid = version && !/^(0|[1-9]\d*)(\.(0|[1-9]\d*)){2}$/.test(version);
    compiler.setAttribute("aria-invalid", String(Boolean(invalid)));
    const found = [];
    const active = terms.length || version || [...select.values()].some(el => el.value);
    rows.forEach((r, i) => {
      if (!active && !r.primary) return;
      if (invalid || !compatible(r.meso, version)) return;
      for (const [key, field] of select) {
        if (field.value && ![r[key]].flat().includes(field.value)) return;
      }
      let score = 0;
      for (const t of terms) {
        if (r.name === t) score += 12;
        else if (r.name.includes(t)) score += 6;
        else if (r.symbols.includes(t)) score += 4;
        else if (r.text.includes(t)) score++;
        else return;
      }
      found.push({r, i, score});
    });
    found.sort((a,b) => {
      const key = order.value;
      const delta = key === "score" ? b.score - a.score :
        key === "name" ? 0 : b.r[key].localeCompare(a.r[key]);
      return delta || a.r.name.localeCompare(b.r.name) || Number(b.r.primary) - Number(a.r.primary);
    });
    const fragment = document.createDocumentFragment();
    for (const item of found.slice(0, limit)) {
      nodes[item.i].hidden = false;
      fragment.append(nodes[item.i]);
    }
    cards.replaceChildren(fragment);
    more.hidden = found.length <= limit;
    more.onclick = () => {
      filter(limit + 36);
      cards.children[limit].querySelector("h3 a").focus();
    };
    const noun = active ? "release" : "package";
    count.textContent = invalid ? "Enter a compiler version like 0.12.0" : found.length ?
      found.length + " " + noun + (found.length === 1 ? "" : "s") :
      "No matches. Try fewer filters or another term.";
    performance.mark("mesohub-results");
  }
  function update() {
    const params = new URLSearchParams();
    for (const el of controls) {
      if (el.value && (el !== order || el.value !== "score")) params.set(el.id, el.value);
    }
    history.replaceState(null, "", location.pathname + (params.size ? "#" + params : ""));
    filter();
  }
  function restore() {
    const params = new URLSearchParams(location.hash.slice(1));
    for (const el of controls) {
      const value = params.get(el.id) || "";
      if (el.tagName === "SELECT") {
        el.value = value;
        if (el.selectedIndex < 0) el.selectedIndex = 0;
      } else el.value = value.slice(0, el.maxLength);
    }
    filter();
  }
  window.addEventListener("hashchange", restore);
  $("#reset").onclick = () => {
    HTMLFormElement.prototype.reset.call(filters);
    q.value = "";
    update();
    q.focus();
  };
  $(".search").onsubmit = filters.onsubmit = e => { e.preventDefault(); update(); };
  for (const el of controls) el.addEventListener("input", update);
  restore();
  filters.hidden = $(".search").hidden = false;
}

if ($("#filters")) {
  performance.mark("mesohub-start");
  catalog().catch(() => {
    $("#count").textContent = "Search unavailable. Browse the package index below.";
  });
} else if ($(".search")) {
  $(".search").hidden = false;
  $(".search").onsubmit = e => {
    e.preventDefault();
    location.assign(base + "packages/#" + new URLSearchParams({q: $("#q").value}));
  };
}
