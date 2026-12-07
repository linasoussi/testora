/* TESTORA · Quality Intelligence — rendu 100 % local, sans bibliothèque ni CDN
   (fonctionne hors-ligne pendant la soutenance). Données : window.TESTORA_DATA. */
(() => {
  "use strict";
  const D = window.TESTORA_DATA;
  const $ = (s, r = document) => r.querySelector(s);
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const AUTO = "../../02_Livrable_Automatisation/";
  const ICON = { PASS: "✓", FAIL: "✕", ERROR: "!", NOT_RUN: "–" };
  const badge = (s) => `<span class="badge ${s}">${ICON[s] || ""} ${s}</span>`;
  const slug = (s) => s.normalize("NFD").replace(/[̀-ͯ]/g, "").replace(/[^A-Za-z0-9]+/g, "_").replace(/^_|_$/g, "");
  const sec = (ms) => ((ms || 0) / 1000).toFixed(1) + " s";
  const BY = { "id": "ID", "css selector": "CSS", "xpath": "XPATH", "name": "NAME" };
  const atable = (list) => !list || !list.length ? "<p class='hint'>—</p>" : `<table class="atable"><tr><th>Ligne</th><th>Assertion</th><th>Attendu</th><th>Obtenu</th><th></th></tr>${
    list.map((a) => `<tr><td>l.${a.line}</td><td><code>${esc(a.kind)}</code><br>${esc(a.label)}</td><td class="sel">${esc(a.expected)}</td><td class="sel">${esc(a.actual)}</td>
      <td class="${a.ok ? "ok" : "ko"}">${a.ok ? "✓" : "✕"}</td></tr>`).join("")}</table>`;
  const stable = (list) => !list || !list.length ? "<p class='hint'>—</p>" : `<table class="atable"><tr><th>Élément</th><th>By</th><th>Sélecteur</th><th>Ligne</th></tr>${
    list.map((x) => `<tr><td>${esc(x.name)}</td><td><span class="by-tag">${BY[x.by] || esc(x.by)}</span></td><td class="sel">${esc(x.value)}</td><td>l.${x.line}</td></tr>`).join("")}</table>`;

  if (!D) {
    $("main").innerHTML = "<h2>Aucune donnée</h2><p>Lancez <code>python run_all.py</code> dans 02_Livrable_Automatisation.</p>";
    return;
  }
  const K = D.kpis, C = D.config, F = D.features;
  const ALL = F.flatMap((f) => f.cases.map((c) => ({ ...c, member: f.member })));

  /* ---------- Navigation ---------- */
  const show = () => {
    const id = (location.hash || "#overview").slice(1);
    const el = document.getElementById(id);
    const target = el && el.classList.contains("view") ? id : "overview";
    const view = document.getElementById(target);
    document.querySelectorAll(".view").forEach((v) => v.classList.toggle("on", v.id === target));
    document.querySelectorAll("#nav a").forEach((a) => a.classList.toggle("on", a.hash === "#" + target));
    $("#crumb-group").textContent = view.dataset.group || "";
    $("#crumb-title").textContent = view.dataset.title || "";
    document.title = `${view.dataset.title} · TESTORA`;
    document.body.classList.remove("menu-open");
    window.scrollTo({ top: 0, behavior: "instant" }); requestAnimationFrame(() => window.scrollTo({ top: 0, behavior: "instant" }));
    animate(view);
    dispatchEvent(new CustomEvent("testora:view", { detail: target }));
  };
  addEventListener("hashchange", show);

  /* ---------- Animations : compteurs et barres ---------- */
  const reduce = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const fmt = (v, dec) => v.toLocaleString("fr-FR", { minimumFractionDigits: dec, maximumFractionDigits: dec });
  const animate = (scope) => {
    scope.querySelectorAll("[data-count]").forEach((el) => {
      const to = +el.dataset.count, dec = +(el.dataset.dec || 0), suf = el.dataset.suffix || "", t0 = performance.now(), dur = 1100;
      if (reduce) { el.textContent = fmt(to, dec) + suf; return; }
      const tick = (t) => { const p = Math.min(1, (t - t0) / dur), e = 1 - Math.pow(1 - p, 3);
        el.textContent = fmt(to * e, dec) + suf; if (p < 1) requestAnimationFrame(tick); };
      requestAnimationFrame(tick);
    });
    scope.querySelectorAll("[data-w]").forEach((el) => { el.style.width = "0"; requestAnimationFrame(() => requestAnimationFrame(() => { el.style.width = el.dataset.w + "%"; })); });
    scope.querySelectorAll("[data-dash]").forEach((el) => { const L = +el.dataset.len; el.style.strokeDashoffset = L;
      requestAnimationFrame(() => requestAnimationFrame(() => { el.style.strokeDashoffset = L * (1 - el.dataset.dash / 100); })); });
  };
  const num = (v, suffix = "", dec = 0) => `<span data-count="${v}" data-dec="${dec}" data-suffix="${suffix}">${fmt(+v, dec)}${suffix}</span>`;

  /* ---------- Thème ---------- */
  const root = document.documentElement;
  const setTheme = (t) => { root.dataset.theme = t; $("#theme use").setAttribute("href", t === "dark" ? "#i-sun" : "#i-moon"); };
  setTheme(root.dataset.theme || "light");
  $("#theme").onclick = () => { const t = root.dataset.theme === "dark" ? "light" : "dark"; setTheme(t); localStorage.setItem("testora-theme", t); };
  $("#burger").onclick = () => document.body.classList.toggle("menu-open");
  $("#scrim").onclick = () => document.body.classList.remove("menu-open");
  $("#print-btn").onclick = () => print();
  const toast = (msg) => { const t = $("#toast"); t.textContent = msg; t.classList.add("on"); clearTimeout(toast.t); toast.t = setTimeout(() => t.classList.remove("on"), 2200); };

  /* ---------- Infobulle + zoom ---------- */
  const tip = $("#tip");
  addEventListener("mousemove", (e) => {
    const t = e.target.closest("[data-tip]");
    if (!t) { tip.style.opacity = 0; return; }
    tip.innerHTML = t.dataset.tip; tip.style.opacity = 1;
    tip.style.left = Math.min(e.clientX + 14, innerWidth - tip.offsetWidth - 8) + "px";
    tip.style.top = e.clientY + 16 + "px";
  });
  addEventListener("click", (e) => {
    const im = e.target.closest("img[data-zoom]");
    if (im) { $("#zoom img").src = im.src; $("#zoom").showModal(); }
  });

  /* ---------- Sceau (barre latérale, hero, page dédiée) ---------- */
  const S = D.seal;
  $("#tagline").textContent = C.tagline;
  $("#side-seal").outerHTML = `<a class="side-seal" href="#seal">${S.svg}<span>Sceau de preuve<b style="display:block">${esc(S.id)}</b><small>${S.files} preuves scellées</small></span></a>`;
  $("#hero-dna").innerHTML = S.svg;
  $("#seal-svg").innerHTML = S.svg;
  $("#seal-id").textContent = S.id;
  $("#seal-sha").textContent = S.sha256;
  $("#seal-files").textContent = S.files;
  $("#seal-chip").innerHTML = `<svg class="ic sm"><use href="#i-seal"/></svg>Sceau <code>${esc(S.id)}</code>`;
  $("#copy-sha").onclick = () => navigator.clipboard?.writeText(S.sha256).then(() => toast("Empreinte SHA-256 copiée"), () => toast("Copie impossible"));
  const dateFr = D.execution.date.split("-").reverse().join("/");
  $("#hero-eyebrow").textContent = `${C.group_name} · ${C.site.name} · ${dateFr}`;
  const E = D.environment || {};
  $("#hero-meta").innerHTML = [
    ["i-globe", esc(C.site.url.replace(/^https?:\/\//, "").replace(/\/$/, ""))],
    ["i-clock", `${sec(K.auto_total_ms)} d'exécution Selenium`],
    ["i-chip", `Selenium ${esc(E.selenium || "")} · Python ${esc(E.python || "")}`],
    ["i-team", `${C.members.length} testeurs · ${esc(C.academic_year || "")}`],
  ].map(([i, t]) => `<span><svg class="ic"><use href="#${i}"/></svg>${t}</span>`).join("");
  $("#nav-cases").textContent = K.cases;
  $("#nav-bugs").textContent = K.anomalies;
  $("#foot").innerHTML = `<span>© ${esc(C.group_name)} · ${esc(C.academic_year || "")}</span><span>Données générées le ${esc(String(D.generated_at || "").replace("T", " à ").slice(0, 21))}</span>
    <span>Sceau <code>${esc(S.id)}</code></span><span style="margin-left:auto">100 % local · aucune donnée envoyée</span>`;

  /* ---------- KPI ---------- */
  const kpi = (l, v, f, pct) => `<div class="kpi"><small>${l}</small><b>${v}</b><span>${f}</span>${pct != null ? `<div class="bar"><i data-w="${pct}"></i></div>` : ""}</div>`;
  $("#kpis").innerHTML = [
    kpi("Cas de test", num(K.cases), `${K.features} fonctionnalités · ${C.members.length} étudiants`),
    kpi("Réussite automatisée", num(K.auto_pass_rate, " %"), `${K.auto_pass}/${K.cases} · manuel ${K.manual_pass_rate} %`, K.auto_pass_rate),
    kpi("Verdicts identiques", num(K.concordance, " %"), "manuel = automatisé", K.concordance),
    kpi("Priorité Haute", num(K.high_priority_pass_rate, " %"), "des cas critiques réussis", K.high_priority_pass_rate),
    kpi("Anomalies", num(K.anomalies), `${K.anomalies_by_severity.Majeure} majeure · ${K.manual_only_findings} en exploration`),
  ].join("");

  const dec = D.decision, GL = 2 * Math.PI * 50;
  $("#decision").className = "decision " + dec.level;
  $("#decision").innerHTML = `<div class="gauge"><svg viewBox="0 0 120 120"><defs><linearGradient id="gauge-grad"><stop offset="0" stop-color="#6d4aff"/><stop offset="1" stop-color="#06b6d4"/></linearGradient></defs>
      <circle class="track" cx="60" cy="60" r="50"/><circle class="val" cx="60" cy="60" r="50" stroke-dasharray="${GL}" stroke-dashoffset="${GL}" data-dash="${K.quality_index}" data-len="${GL}"/></svg>
      <div><b>${num(K.quality_index, "", 1)}</b><small>indice qualité</small></div></div>
    <div><div class="v"><i>${{ good: "✓", warning: "!", critical: "✕" }[dec.level]}</i>${esc(dec.verdict)}</div><ul>${dec.reasons.map((r) => `<li>${esc(r)}</li>`).join("")}</ul></div>`;

  /* ---------- Parcours de la campagne ---------- */
  const MU = D.mutation;
  $("#journey").innerHTML = [
    ["#plan", "i-plan", "Plan de test", `${F.reduce((n, f) => n + (f.risks || []).length, 0)} risques analysés`, `${K.features} fonctionnalités`],
    ["#cases", "i-cases", "Test manuel", `${K.manual_pass}/${K.cases} réussis`, `${K.cases} cas`],
    ["#console", "i-console", "Automatisation", `${sec(K.auto_total_ms)} · Selenium`, `${K.auto_pass_rate} %`],
    ["#bugs", "i-bug", "Anomalies", `${K.anomalies_by_severity.Majeure} majeure, ${K.anomalies_by_severity.Mineure} mineures`, `${K.anomalies} bugs`],
    ["#mutation", "i-mutation", "Mutation Lab", MU ? `${MU.score.killed}/${MU.score.total} mutants tués` : "—", MU ? `${Math.round(MU.score.percent)} %` : "—"],
    ["#seal", "i-seal", "Sceau de preuve", `${S.files} fichiers scellés`, S.id.slice(4, 8)],
  ].map(([h, i, t, s, v]) => `<a class="jstep" href="${h}"><span class="dot"><svg class="ic"><use href="#${i}"/></svg></span><b>${t}</b><strong>${v}</strong><small>${s}</small></a>`).join("");

  $("#heat").innerHTML = `<div class="heat">${F.map((f) =>
    `<div class="lbl"><b>${esc(f.id)} · ${esc(f.member.name)}</b>${esc(f.name)}</div>` +
    f.cases.map((c) => `<a class="cell" href="#replay" data-case="${c.id}" data-tip="<b>${esc(c.id)}</b> — ${esc(c.title)}<br>Manuel ${c.manual} · Automatisé ${c.auto}">
      <span class="${c.manual}">M ${ICON[c.manual]}</span><span class="${c.auto}">A ${ICON[c.auto]}</span></a>`).join("")).join("")}</div>`;

  const memberCard = (m) => {
    const f = F.find((x) => x.id === m.feature) || { cases: [] };
    const ok = f.cases.filter((c) => c.auto === "PASS").length, ko = f.cases.length - ok;
    return `<article class="card member"><div class="avatar" data-f="${esc(m.feature)}">${esc(m.initials || m.name.slice(0, 2))}</div><div>
      <h3>${esc(m.name)}</h3><p>${esc(m.role)}</p>
      <div class="stats"><span class="pill">${esc(f.id)}</span><span class="pill">✓ ${ok}/${f.total}</span>
      <span class="pill">✱ ${f.bug_count} anomalie(s)</span><span class="pill">⏱ ${sec(f.auto_duration_ms)}</span></div>
      <div class="mbar" title="${ok} réussis · ${ko} échoués"><i style="width:${100 * ok / (f.cases.length || 1)}%"></i><i style="width:${100 * ko / (f.cases.length || 1)}%"></i></div>
      <p style="margin-top:8px"><code>${esc(m.script)}</code></p>
      <p><a href="${AUTO}rapports/Rapport_Auto_${f.id}_${slug(m.name)}.pdf" target="_blank">Rapport d'automatisation (PDF) →</a></p></div></article>`;
  };
  $("#members").innerHTML = C.members.map(memberCard).join("");
  $("#team-grid").innerHTML = C.members.map(memberCard).join("");

  /* ---------- Test Replay ---------- */
  let cur = null, idx = 0, timer = null;
  const frames = (c) => [...c.auto_steps.filter((s) => s.screenshot).map((s) => ({ ...s, final: false })),
    { n: "✓", text: c.auto === "PASS" ? "Résultat : toutes les vérifications sont correctes" : "Résultat : " + c.auto_message, screenshot: c.screenshot, final: true }];
  $("#rp-list").innerHTML = F.map((f) => `<h4>${esc(f.id)} · ${esc(f.member.name)}</h4>` + f.cases.map((c) =>
    `<button class="rp-item" type="button" data-id="${c.id}"><span><code>${esc(c.id)}</code><small>${esc(c.title)}</small></span>${badge(c.auto)}</button>`).join("")).join("");
  const stop = () => { clearInterval(timer); timer = null; $("#rp-play").textContent = "▶ Lecture"; };
  const draw = () => {
    const fr = frames(cur), s = fr[idx];
    $("#rp-img").src = AUTO + s.screenshot; $("#rp-img").dataset.zoom = "1";
    $("#rp-cap").innerHTML = s.final ? `<b>${cur.auto === "PASS" ? "✓ PASS" : "✕ " + cur.auto}</b>${esc(s.text)}` : `<b>Étape ${s.n}/${fr.length - 1}</b>${esc(s.text)}${s.dialog ? " <i>(reconstitution)</i>" : ""}`;
    $("#rp-progress").style.width = (100 * (idx + 1) / fr.length) + "%";
    $("#rp-dots").innerHTML = fr.map((x, i) => `<button type="button" data-i="${i}" class="${i === idx ? "on" : ""} ${x.final ? "final " + cur.auto : ""}">${x.final ? ICON[cur.auto] : x.n}</button>`).join("");
  };
  const select = (id) => {
    stop(); cur = ALL.find((c) => c.id === id) || ALL[0]; idx = 0;
    document.querySelectorAll(".rp-item").forEach((b) => b.classList.toggle("on", b.dataset.id === cur.id));
    $("#rp-id").textContent = cur.id; $("#rp-title").textContent = cur.title;
    $("#rp-url").textContent = `🔒 ${C.site.url.replace(/^https?:\/\//, "")}  ·  ${cur.member.script || ""}`;
    $("#rp-badge").innerHTML = `<span class="badge soft">${esc(cur.member.name)}</span> ${badge(cur.auto)} <span class="badge soft">⏱ ${sec(cur.auto_ms)}</span>`;
    $("#rp-meta").innerHTML = `<div><h4>Ce que l'on vérifie</h4><p>${esc(cur.goal)}</p><h4 style="margin-top:10px">Résultat attendu</h4><p>${esc(cur.expected)}</p></div>
      <div><h4>Assertions</h4>${atable(cur.assertions)}<h4 style="margin-top:10px">Sélecteurs</h4>${stable(cur.selectors)}
      ${cur.anomaly ? `<p style="margin-top:8px"><a href="#bugs">→ Anomalie ${esc(cur.anomaly)}</a></p>` : ""}</div>`;
    draw();
  };
  $("#rp-list").addEventListener("click", (e) => { const b = e.target.closest(".rp-item"); if (b) select(b.dataset.id); });
  $("#rp-dots").addEventListener("click", (e) => { const b = e.target.closest("button"); if (b) { stop(); idx = +b.dataset.i; draw(); } });
  const step = (d) => { const n = frames(cur).length; idx = (idx + d + n) % n; draw(); };
  $("#rp-prev").onclick = () => { stop(); step(-1); };
  $("#rp-next").onclick = () => { stop(); step(1); };
  $("#rp-play").onclick = () => {
    if (timer) return stop();
    $("#rp-play").textContent = "❚❚ Pause";
    timer = setInterval(() => { if (idx === frames(cur).length - 1) return stop(); step(1); }, 1800);
  };
  addEventListener("keydown", (e) => {
    if (!$("#replay").classList.contains("on")) return;
    if (e.key === "ArrowRight") { stop(); step(1); } else if (e.key === "ArrowLeft") { stop(); step(-1); }
  });
  document.addEventListener("click", (e) => { const a = e.target.closest("[data-case]"); if (a) select(a.dataset.case); });
  select((ALL.find((c) => c.auto !== "PASS") || ALL[0]).id);

  /* ---------- Cas de test ---------- */
  F.forEach((f) => $("#f-feature").insertAdjacentHTML("beforeend", `<option value="${f.id}">${f.id} · ${esc(f.member.name)}</option>`));
  const renderCases = () => {
    const q = $("#q").value.toLowerCase(), ff = $("#f-feature").value, fs = $("#f-status").value;
    const list = ALL.filter((c) => (!ff || c.feature === ff) && (!fs || c.auto === fs) && (!q || JSON.stringify(c).toLowerCase().includes(q)));
    $("#case-list").innerHTML = list.map((c) => `
      <details class="case"><summary><code>${esc(c.id)}</code><span>${esc(c.title)} <span class="hint">· ${esc(c.member.name)}</span></span>
        <span class="badge soft">${esc(c.priority)}</span><span>M ${badge(c.manual)}</span><span>A ${badge(c.auto)}</span></summary>
        <div class="case-body">
          <div><h4>Ce que l'on vérifie</h4><p>${esc(c.goal)}</p>
            <h4>Avant de commencer</h4><p>${esc(c.preconditions)}</p>
            <h4>Étapes</h4><ol>${c.steps.map((s) => `<li>${esc(s)}</li>`).join("")}</ol>
            <h4>Données</h4><p>${esc(c.data)}</p>
            <h4>Résultat attendu</h4><p>${esc(c.expected)}</p>
            <h4>Résultat obtenu (manuel)</h4><p><b>${esc(c.actual)}</b></p></div>
          <div><h4>Exécution Selenium · ${sec(c.auto_ms)}</h4>
            <h4>Assertions</h4>${atable(c.assertions)}<h4>Sélecteurs</h4>${stable(c.selectors)}
            ${c.screenshot ? `<img loading="lazy" data-zoom="1" src="${AUTO + c.screenshot}" alt="Capture finale ${esc(c.id)}">` : ""}
            <p style="margin-top:8px"><a href="#replay" data-case="${c.id}">▶ Rejouer les ${c.auto_steps.length} étapes</a></p></div>
        </div></details>`).join("") || "<p class='hint'>Aucun cas ne correspond.</p>";
    $("#case-count").textContent = `${list.length} / ${ALL.length} cas`;
  };
  ["#q", "#f-feature", "#f-status"].forEach((s) => $(s).addEventListener("input", renderCases));
  renderCases();

  /* ---------- Analytics : barres groupées ---------- */
  (() => {
    const W = 520, H = 250, m = { l: 34, r: 8, t: 14, b: 42 }, iw = W - m.l - m.r, ih = H - m.t - m.b;
    const g = iw / F.length, bw = Math.min(44, g / 3.4);
    let s = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Réussite manuelle et automatisée">`;
    [0, 25, 50, 75, 100].forEach((v) => { const y = m.t + ih - v / 100 * ih;
      s += `<line class="grid" x1="${m.l}" x2="${W - m.r}" y1="${y}" y2="${y}"/><text x="${m.l - 6}" y="${y + 4}" text-anchor="end">${v}</text>`; });
    F.forEach((f, i) => {
      const cx = m.l + g * i + g / 2;
      [["Manuel", f.manual_pass_rate, "var(--s1)", -1], ["Automatisé", f.auto_pass_rate, "var(--s2)", 1]].forEach(([lab, v, col, sd]) => {
        const h = v / 100 * ih, x = sd < 0 ? cx - bw - 1 : cx + 1, y = m.t + ih - h;
        s += `<path d="M${x},${y + h}V${y + 4}q0,-4 4,-4h${bw - 8}q4,0 4,4V${y + h}Z" fill="${col}" data-tip="<b>${esc(f.id)} · ${lab}</b><br>${v} %"/>`;
      });
      s += `<text x="${cx}" y="${H - m.b + 16}" text-anchor="middle" style="fill:var(--ink);font-weight:600">${esc(f.id)} · ${esc(f.member.name)}</text>
            <text x="${cx}" y="${H - m.b + 31}" text-anchor="middle">${f.manual_pass_rate} % / ${f.auto_pass_rate} %</text>`;
    });
    $("#chart-rates").innerHTML = s + "</svg>";
  })();

  /* ---------- Analytics : durées ---------- */
  (() => {
    const W = 520, row = 20, m = { l: 74, r: 46, t: 6, b: 24 }, H = m.t + m.b + row * ALL.length, iw = W - m.l - m.r;
    const max = Math.max(15000, ...ALL.map((c) => c.auto_ms || 0)), X = (v) => m.l + v / max * iw;
    let s = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Durée de chaque cas">`;
    for (let v = 0; v <= max; v += 5000) s += `<line class="grid" x1="${X(v)}" x2="${X(v)}" y1="${m.t}" y2="${H - m.b}"/><text x="${X(v)}" y="${H - 8}" text-anchor="middle">${v / 1000} s</text>`;
    ALL.forEach((c, i) => {
      const y = m.t + i * row + 4;
      s += `<text x="${m.l - 6}" y="${y + 10}" text-anchor="end">${esc(c.id)}</text>
        <rect x="${m.l}" y="${y}" width="${Math.max(X(c.auto_ms || 0) - m.l, 2)}" height="${row - 8}" rx="3" fill="var(--s2)"
          data-tip="<b>${esc(c.id)}</b> — ${esc(c.title)}<br>${sec(c.auto_ms)} · ${c.auto}"/>`;
      if ((c.auto_ms || 0) > 10000) s += `<text x="${X(c.auto_ms) + 4}" y="${y + 10}" style="fill:var(--ink)">${sec(c.auto_ms)}</text>`;
    });
    s += `<line x1="${X(10000)}" x2="${X(10000)}" y1="${m.t}" y2="${H - m.b}" stroke="var(--ink2)" stroke-dasharray="4 3"/>`;
    $("#chart-durations").innerHTML = s + "</svg>";
  })();

  /* ---------- Analytics : anneaux de répartition ---------- */
  const donut = (sel, key, colors, title) => {
    const groups = {}; ALL.forEach((c) => { const k = c[key] || "—"; (groups[k] = groups[k] || []).push(c); });
    const entries = Object.entries(groups).sort((a, b) => b[1].length - a[1].length);
    const R = 62, L = 2 * Math.PI * R; let off = 0;
    let s = `<svg viewBox="0 0 170 170" role="img" aria-label="${esc(title)}">`;
    entries.forEach(([k, list], i) => {
      const seg = L * list.length / ALL.length, col = colors[k] || colors._[i % colors._.length];
      const pass = list.filter((c) => c.auto === "PASS").length;
      s += `<circle cx="85" cy="85" r="${R}" fill="none" stroke="${col}" stroke-width="20" stroke-dasharray="${Math.max(seg - 3, 1)} ${L}" stroke-dashoffset="${-off}"
        transform="rotate(-90 85 85)" data-tip="<b>${esc(k)}</b><br>${list.length} cas · ${pass} réussis"/>`;
      off += seg; entries[i].col = col; entries[i].pass = pass;
    });
    s += `<text x="85" y="84" text-anchor="middle" style="font:750 28px Segoe UI;fill:var(--ink)">${ALL.length}</text><text x="85" y="104" text-anchor="middle">cas</text></svg>`;
    $(sel).innerHTML = s + `<ul>${entries.map((e) => `<li><i style="background:${e.col}"></i><span>${esc(e[0])} <span class="hint">· ${e.pass}/${e[1].length} réussis</span></span><b>${Math.round(100 * e[1].length / ALL.length)} %</b></li>`).join("")}</ul>`;
  };
  const PAL = ["#6d4aff", "#0ea5c6", "#f47230", "#12a150", "#f5b014", "#e0484a", "#8b90a6"];
  donut("#chart-priority", "priority", { Haute: "#e0484a", Moyenne: "#f5b014", Basse: "#8b90a6", _: PAL }, "Répartition par priorité");
  donut("#chart-type", "type", { _: PAL }, "Répartition par type");

  $("#compare-table").innerHTML =`<table><thead><tr><th>Fonctionnalité</th><th>Responsable</th><th class="num">Cas</th><th class="num">Manuel</th>
    <th class="num">Automatisé</th><th class="num">Identiques</th><th class="num">Durée auto</th><th class="num">Anomalies</th></tr></thead><tbody>
    ${F.map((f) => `<tr><td><b>${esc(f.id)}</b> ${esc(f.name)}</td><td>${esc(f.member.name)}</td><td class="num">${f.total}</td>
      <td class="num">${f.manual_pass_rate} %</td><td class="num">${f.auto_pass_rate} %</td><td class="num">${f.concordance} %</td>
      <td class="num">${sec(f.auto_duration_ms)}</td><td class="num">${f.bug_count}</td></tr>`).join("")}</tbody></table>`;

  /* ---------- Bugs ---------- */
  const sv = K.anomalies_by_severity;
  $("#bug-stats").innerHTML = `
    <div class="card stat"><small>Anomalies ouvertes</small><b>${K.anomalies}</b><span class="hint">${F.map((f) => `${f.id} : ${f.bug_count}`).join(" · ")}</span></div>
    <div class="card stat"><small>Par sévérité</small><b>${sv.Majeure} <small>majeure</small></b><span class="hint">${sv.Mineure} mineure(s) · ${sv.Triviale} triviale(s) · ${sv.Bloquante} bloquante</span></div>
    <div class="card stat"><small>Origine</small><b>${K.anomalies - K.manual_only_findings} <small>par les cas</small></b><span class="hint">${K.manual_only_findings} par exploration libre</span></div>`;
  $("#bug-list").innerHTML = D.anomalies.map((b) => `
    <article class="bug sev-${esc(b.severity)}"><header><code>${esc(b.id)}</code><span class="badge sev-${esc(b.severity)}">${esc(b.severity)}</span>
      <span class="badge soft">${esc(b.priority)}</span><span class="badge soft">${esc(b.case)}</span><b>${esc(b.title)}</b></header>
      <p><b>Reproduire</b>${esc(b.steps)}</p><p><b>Conséquence</b>${esc(b.impact)}</p>
      <p><b>Attendu</b>${esc(b.expected)}</p><p><b>Obtenu</b>${esc(b.actual)}</p>
      <p class="fix"><b>Correction proposée</b>${esc(b.fix)}</p></article>`).join("");

  $("#reco").innerHTML = D.recommendations.map((r) => `<div class="reco ${r.level}"><div class="ic">${{ critical: "!", warning: "⚠", good: "✓", info: "i" }[r.level]}</div>
    <div><small>${esc(r.area)}</small><br><b>${esc(r.title)}</b><p>${esc(r.detail)}</p></div></div>`).join("");

  /* ---------- Mutation Lab ---------- */
  const M = D.mutation;
  if (M) {
    const sc = M.score, fx = M.fixes;
    $("#mut-kpis").innerHTML = [
      kpi("Score de mutation", sc.percent + " %", `${sc.killed}/${sc.total} bugs injectés détectés`, sc.percent),
      ...Object.entries(sc.by_feature).map(([f, v]) => kpi(`${f} · ${esc((F.find((x) => x.id === f) || { member: {} }).member.name)}`, `${v.killed}/${v.total}`, "mutants tués", 100 * v.killed / v.total)),
      kpi("Page corrigée", `${fx.pass}/${fx.total}`, "cas réussis après correctifs", 100 * fx.pass / fx.total),
    ].join("");
    const R = 80, L = 2 * Math.PI * R, n = M.mutants.length;
    let ring = `<svg viewBox="0 0 200 200" role="img" aria-label="Score de mutation">`;
    M.mutants.forEach((m, i) => {
      const seg = L / n, gap = 4;
      ring += `<circle cx="100" cy="100" r="${R}" fill="none" stroke="${m.killed ? "var(--good)" : "var(--warn)"}" stroke-width="22"
        stroke-dasharray="${seg - gap} ${L - seg + gap}" stroke-dashoffset="${-i * seg}" transform="rotate(-90 100 100)"
        data-tip="<b>${m.id}</b> — ${esc(m.title)}<br>${m.killed ? "✓ tué" : "● survit"}"/>`;
    });
    ring += `<text x="100" y="98" text-anchor="middle" style="font:800 34px Segoe UI;fill:var(--ink)">${Math.round(sc.percent)}%</text>
      <text x="100" y="122" text-anchor="middle" style="font:12px Segoe UI;fill:var(--ink2)">${sc.killed} tués / ${sc.total}</text></svg>`;
    $("#mut-ring").innerHTML = ring + `<ul><li><b>Contrôle :</b> copie locale ${M.control.identical_to_online ? "identique" : "différente"} du site en ligne (mêmes verdicts).</li>
      <li><b>Tué</b> = au moins un test a changé de verdict : le bug est détecté.</li><li><b>Survit</b> = aucun test ne l'a vu.</li></ul>`;
    $("#mut-fixes").innerHTML = `<table class="atable"><tr><th>Anomalie</th><th>Correction appliquée</th></tr>${fx.applied.map((x) => `<tr><td><code>${esc(x.bug)}</code></td><td>${esc(x.title)}</td></tr>`).join("")}</table>
      <table class="atable" style="margin-top:10px"><tr><th>Cas</th><th>Page réelle</th><th>Page corrigée</th></tr>${fx.flips.map((x) => `<tr><td><code>${esc(x.case)}</code></td><td>${badge(x.before)}</td><td>${badge(x.after)}</td></tr>`).join("")}</table>`;
    $("#mut-list").innerHTML = M.mutants.map((m) => `<div class="mutant"><code class="id">${esc(m.id)}</code>
      <div><b>${esc(m.title)}</b> <span class="badge soft">${esc(m.feature)}</span>
        <div class="by">${m.killed ? "Détecté par " + m.killed_by.map((x) => `${esc(x.case)} (${x.before} → ${x.after})`).join(", ") : esc(m.note || "Aucun test n'a détecté ce changement.")}</div></div>
      <span class="badge ${m.killed ? "killed" : "survived"}">${m.killed ? "✓ TUÉ" : "● SURVIT"}</span>
      <details><summary>Voir le bug injecté (JavaScript)</summary><pre>${esc(m.js)}</pre></details></div>`).join("");
  }

  /* ---------- Rapports ---------- */
  const doc = (href, tag, title, sub) => `<a class="doc" href="${href}" target="_blank"><b>${tag}</b><span>${title}</span><small>${sub}</small></a>`;
  $("#docs").innerHTML = [
    doc("../../01_Livrable_Test_Manuel/Rapport_Test_Manuel.pdf", "LIVRABLE 1", "Rapport de test manuel", "Plans, fiches de cas, anomalies, synthèse"),
    ...F.map((f) => doc(`${AUTO}rapports/Rapport_Auto_${f.id}_${slug(f.member.name)}.pdf`, "LIVRABLE 2 · " + f.id, "Automatisation · " + esc(f.member.name), "Chaque cas, étape par étape, avec captures")),
    doc("../../03_Livrable_Rapport_Final/Rapport_Final_Groupe.pdf", "LIVRABLE 3", "Rapport final de groupe", "Comparaison, captures, journaux, sceau"),
    doc("../reports/quality_report.json", "DONNÉES", "quality_report.json", "Sortie du Quality Engine"),
  ].join("");

  /* ---------- API partagée avec experience.js ---------- */
  window.TESTORA_UI = { D, F, ALL, C, K, esc, badge, sec, ICON, AUTO, select, animate, toast, num };

  show();
})();
