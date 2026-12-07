/* TESTORA · expérience
   - Plan de test & matrice de traçabilité (risque → cas → verdicts → anomalie → mutants)
   - Console live : rejoue l'exécution Selenium à partir des données réelles
   - Palette de commandes ( / ) : aller à une page, un cas, un bug, un mutant
   - Mode soutenance : déroulé guidé des 20 minutes avec minuteur et notes
   100 % local, sans bibliothèque. Dépend de window.TESTORA_UI (testora.js). */
(() => {
  "use strict";
  const UI = window.TESTORA_UI;
  if (!UI) return;
  const { D, F, ALL, C, K, esc, badge, sec, toast } = UI;
  const $ = (s, r = document) => r.querySelector(s);
  const norm = (s) => String(s ?? "").normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase();
  const byId = Object.fromEntries(ALL.map((c) => [c.id, c]));
  const memberOf = (fid) => (F.find((f) => f.id === fid) || {}).member || {};

  /* Mutants détectés par chaque cas */
  const killedBy = {};
  (D.mutation?.mutants || []).forEach((m) => (m.killed_by || []).forEach((k) => (killedBy[k.case] = killedBy[k.case] || []).push(m.id)));
  /* Risques couverts par chaque cas */
  const riskOf = {};
  F.forEach((f) => (f.risks || []).forEach((r) => (String(r.mitigation).match(/TC-F\d+-\d+/g) || []).forEach((id) => (riskOf[id] = riskOf[id] || []).push(r))));
  const caseLink = (id) => `<a href="#replay" data-case="${esc(id)}">${esc(id)}</a>`;

  /* =============================================== PLAN DE TEST === */
  let planF = F[0]?.id;
  const renderPlan = () => {
    $("#plan-tabs").innerHTML = F.map((f) => `<button type="button" role="tab" aria-selected="${f.id === planF}" class="${f.id === planF ? "on" : ""}" data-f="${f.id}">
      <span class="avatar" data-f="${f.id}">${esc(f.member.initials || "")}</span>${esc(f.id)} · ${esc(f.name)}</button>`).join("");
    const f = F.find((x) => x.id === planF);
    const risks = f.risks || [];
    const covered = risks.filter((r) => (String(r.mitigation).match(/TC-F\d+-\d+/g) || []).length).length;
    const high = f.cases.filter((c) => c.priority === "Haute");
    $("#plan-body").innerHTML = `<div class="plan-grid">
      <article class="card">
        <div class="card-h"><h3>${esc(f.id)} · ${esc(f.name)}</h3><span class="badge soft">${esc(f.member.name)}</span></div>
        <div class="plan-block"><h4>Objectif</h4><p>${esc(f.objective)}</p></div>
        <div class="plan-block"><h4>Périmètre</h4><p>${esc(f.scope)}</p></div>
        <div class="plan-block"><h4>Critère de réussite</h4><div class="criteria"><i>✓</i><p>${esc(f.success_criteria)}</p></div></div>
        <div class="plan-block"><h4>Couverture</h4><div class="coverage">
          <div><b>${covered}/${risks.length}</b><small>risques couverts par un cas</small></div>
          <div><b>${high.filter((c) => c.auto === "PASS").length}/${high.length}</b><small>cas priorité Haute réussis</small></div>
          <div><b>${f.concordance} %</b><small>verdicts manuel = auto</small></div></div></div>
      </article>
      <article class="card"><div class="card-h"><h3>Analyse des risques</h3><span class="hint">${risks.length} risques</span></div>
        ${risks.map((r) => { const ids = String(r.mitigation).match(/TC-F\d+-\d+/g) || [];
          return `<div class="risk"><b>${esc(r.risk)}</b><span class="badge imp-${esc(r.impact)}">Impact ${esc(r.impact)}</span>
            <div class="mit">Couvert par ${ids.map((id) => `${caseLink(id)} ${byId[id] ? badge(byId[id].auto) : ""}`).join(" ") || esc(r.mitigation)}</div></div>`; }).join("")}
      </article></div>
      <article class="card"><div class="card-h"><h3>Cas de test conçus</h3><span class="hint">${f.cases.length} cas · priorité et type</span></div>
        <div class="table-wrap"><table><thead><tr><th>Cas</th><th>Titre</th><th>Type</th><th>Priorité</th><th>Manuel</th><th>Automatisé</th></tr></thead><tbody>
        ${f.cases.map((c) => `<tr><td>${caseLink(c.id)}</td><td>${esc(c.title)}</td><td>${esc(c.type)}</td><td><i class="prio ${esc(c.priority)}"></i>${esc(c.priority)}</td><td>${badge(c.manual)}</td><td>${badge(c.auto)}</td></tr>`).join("")}
        </tbody></table></div></article>`;
  };
  $("#plan-tabs").addEventListener("click", (e) => { const b = e.target.closest("button[data-f]"); if (b) { planF = b.dataset.f; renderPlan(); } });
  renderPlan();

  $("#trace").innerHTML = `<table class="trace"><thead><tr><th>Cas</th><th>Risque couvert</th><th>Priorité</th><th>Manuel</th><th>Auto</th><th>Anomalie</th><th>Mutants détectés</th></tr></thead><tbody>
    ${ALL.map((c) => `<tr><td>${caseLink(c.id)}<br><span class="hint">${esc(c.member.name)}</span></td>
      <td>${(riskOf[c.id] || []).map((r) => esc(r.risk)).join("<br>") || "<span class='muted'>Exigence fonctionnelle</span>"}</td>
      <td><i class="prio ${esc(c.priority)}"></i>${esc(c.priority)}</td><td>${badge(c.manual)}</td><td>${badge(c.auto)}</td>
      <td>${c.anomaly ? `<a href="#bugs">${esc(c.anomaly)}</a>` : "<span class='muted'>—</span>"}</td>
      <td>${(killedBy[c.id] || []).map((m) => `<a href="#mutation">${esc(m)}</a>`).join(", ") || "<span class='muted'>—</span>"}</td></tr>`).join("")}
    </tbody></table>`;

  /* =============================================== CONSOLE LIVE === */
  const out = $("#term-out");
  F.forEach((f) => $("#term-feature").insertAdjacentHTML("beforeend", `<option value="${f.id}">${f.id} · ${esc(f.member.name)}</option>`));
  const E = D.environment || {};
  $("#live-env").innerHTML = `<small>Environnement</small><ul class="env-list">
    <li><span>Navigateur</span><b>${esc(E.browser || "")}</b></li><li><span>Selenium</span><b>${esc(E.selenium || "")}</b></li>
    <li><span>Python</span><b>${esc(E.python || "")}</b></li><li><span>Système</span><b>${esc(E.os || "")}</b></li><li><span>Écran</span><b>${esc(E.viewport || "")}</b></li></ul>`;

  const script = (fid) => {
    const L = []; const add = (html, ms = 60, ev) => L.push({ html, ms, ev });
    const feats = F.filter((f) => !fid || f.id === fid);
    add(`<span class="t-cy">PS&gt;</span> python ${fid ? esc(feats[0].member.script) : "run_all.py"}`, 500);
    add(`<span class="t-dim">DevTools listening · Chrome ${esc((E.browser || "").replace(/^chrome /i, ""))} · fenêtre ${esc(E.viewport || "")}</span>`, 700);
    feats.forEach((f) => {
      const bar = "═".repeat(66);
      add(`<span class="t-dim">${bar}</span>`, 30);
      add(`<span class="t-acc">TESTORA · ${esc(f.id)} · ${esc(f.name)}</span>`, 30);
      add(`Étudiant(e) : <b>${esc(f.member.name)}</b> · script : ${esc(f.member.script)}`, 30);
      add(`<span class="t-dim">${bar}</span>`, 200);
      f.cases.forEach((c) => {
        const lines = 2 + c.auto_steps.length + c.assertions.length, per = (c.auto_ms || 1000) / lines;
        add(`<span class="t-acc">▶ ${esc(c.id)}</span> — ${esc(c.title)}`, per, { start: c });
        c.auto_steps.forEach((s) => add(`    <span class="t-step">${esc(s.n)}. ${esc(s.text)}</span>`, per));
        c.assertions.forEach((a) => add(`      <span class="${a.ok ? "t-ok" : "t-ko"}">${a.ok ? "✓" : "✕"} l.${esc(a.line)}</span> assert ${esc(a.code || a.label)}${a.ok ? "" : `\n        <span class="t-ko">AssertionError: ${esc(a.actual)}</span>`}`, per, { assert: 1 }));
        const pass = c.auto === "PASS";
        add(`${esc(c.id)}: ${pass ? `<span class="t-pass">✅ PASS</span>` : `<span class="t-fail">❌ ${esc(c.auto)}</span>`} <span class="t-dim">(${c.auto_ms} ms)</span>${pass ? "" : `\n    <span class="t-warn">📸 capture d'erreur : ${esc(c.screenshot || "")}</span>`}`, per, { end: c });
      });
      const ok = f.cases.filter((c) => c.auto === "PASS").length;
      add(`<span class="t-dim">──</span> Bilan ${esc(f.id)} : <b>${ok}/${f.total}</b> réussis · ${sec(f.auto_duration_ms)} · journal ${esc(f.log_file || "")}`, 500);
      add("", 80);
    });
    if (!fid) {
      add(`<span class="t-cy">◆ Quality Engine</span> : indice qualité <b>${K.quality_index}</b> · réussite ${K.auto_pass_rate} % · concordance ${K.concordance} %`, 500);
      add(`<span class="t-cy">⬢ Sceau</span> ${esc(D.seal.id)} · SHA-256 ${esc(D.seal.sha256.slice(0, 24))}… · ${D.seal.files} preuves`, 400);
      add(`<span class="t-ok">✔ Campagne terminée</span> — décision : <b>${esc(D.decision.verdict)}</b>`, 200);
    }
    return L;
  };

  let run = 0;
  const live = { pass: 0, fail: 0, assert: 0, ms: 0, done: 0, total: 0 };
  const paint = () => {
    const pct = live.total ? Math.round(100 * live.done / live.total) : 0;
    $("#live-pct").textContent = pct + " %"; $("#live-bar").style.width = pct + "%";
    $("#live-pass").textContent = live.pass; $("#live-fail").textContent = live.fail; $("#live-assert").textContent = live.assert;
    $("#live-time").textContent = (live.ms / 1000).toLocaleString("fr-FR", { minimumFractionDigits: 1, maximumFractionDigits: 1 }) + " s";
  };
  const reset = (fid) => {
    Object.assign(live, { pass: 0, fail: 0, assert: 0, ms: 0, done: 0, total: ALL.filter((c) => !fid || c.feature === fid).length });
    out.innerHTML = `<span class="t-dim"># Console TESTORA — choisissez une fonctionnalité puis « Exécuter ».\n# Les lignes, assertions et durées proviennent des résultats réels du ${esc(D.execution.date.split("-").reverse().join("/"))}.</span>\n<span class="cursor"></span>`;
    $("#live-case").textContent = "En attente…"; paint();
  };
  const execute = async () => {
    const me = ++run, fid = $("#term-feature").value;
    reset(fid); out.innerHTML = "";
    $("#term-title").textContent = fid ? `python ${memberOf(fid).script || ""}` : "python run_all.py";
    $("#term-run span").textContent = "Relancer";
    const cursor = document.createElement("span"); cursor.className = "cursor";
    for (const line of script(fid)) {
      const speed = +$("#term-speed").value;
      await new Promise((r) => setTimeout(r, Math.max(16, Math.min(1400, line.ms / speed))));
      if (me !== run) return;
      if (line.ev?.start) $("#live-case").textContent = `${line.ev.start.id} — ${line.ev.start.title}`;
      if (line.ev?.assert) live.assert++;
      if (line.ev?.end) { live.done++; live.ms += line.ev.end.auto_ms || 0; line.ev.end.auto === "PASS" ? live.pass++ : live.fail++; }
      cursor.remove(); out.insertAdjacentHTML("beforeend", line.html + "\n"); out.appendChild(cursor);
      out.scrollTop = out.scrollHeight; paint();
    }
    $("#live-case").textContent = `Terminé · ${live.pass}/${live.total} réussis`;
  };
  $("#term-run").onclick = execute;
  $("#term-feature").onchange = () => { run++; reset($("#term-feature").value); $("#term-run span").textContent = "Exécuter"; };
  reset("");
  addEventListener("testora:view", (e) => { if (e.detail !== "console") run++; });

  /* ============================================ PALETTE ( / ) === */
  const pal = $("#palette"), pq = $("#pal-q"), pl = $("#pal-list");
  const goto = (h) => { location.hash = h; };
  const sections = [...document.querySelectorAll("#nav a")].map((a) => ({ g: "Pages", i: "→", t: a.textContent.replace(/Nouveau|\d+$/g, "").trim(), s: "Ouvrir la page", run: () => goto(a.hash) }));
  const actions = [
    { g: "Actions", i: "◐", t: "Changer de thème", s: "Clair / sombre", run: () => $("#theme").click() },
    { g: "Actions", i: "▶", t: "Démarrer le mode soutenance", s: "Déroulé guidé de 20 minutes", run: () => startPres() },
    { g: "Actions", i: "⌨", t: "Lancer la console live", s: "Rejouer toute la campagne", run: () => { goto("#console"); setTimeout(execute, 300); } },
    { g: "Actions", i: "✦", t: "Demander à ORA", s: "Assistant local · Ctrl+K", run: () => $("#ora-fab")?.click() },
    { g: "Actions", i: "⎙", t: "Imprimer / exporter en PDF", s: "Page courante", run: () => print() },
  ];
  const items = [
    ...sections, ...actions,
    ...ALL.map((c) => ({ g: "Cas de test", i: c.auto === "PASS" ? "✓" : "✕", t: `${c.id} — ${c.title}`, s: `${c.member.name} · ${c.priority} · ${c.auto}`, k: c.goal + c.expected, run: () => { goto("#replay"); UI.select(c.id); } })),
    ...D.anomalies.map((b) => ({ g: "Anomalies", i: "✱", t: `${b.id} — ${b.title}`, s: `${b.severity} · ${b.case}`, k: b.actual, run: () => goto("#bugs") })),
    ...(D.mutation?.mutants || []).map((m) => ({ g: "Mutants", i: "⚗", t: `${m.id} — ${m.title}`, s: m.killed ? "Tué" : "Survit", run: () => goto("#mutation") })),
    ...C.members.map((m) => ({ g: "Équipe", i: m.initials, t: m.name, s: m.role, run: () => goto("#team") })),
  ];
  let found = [], sel = 0;
  const renderPal = () => {
    const q = norm(pq.value).trim().split(/\s+/).filter(Boolean);
    found = items.filter((it) => { const h = norm(it.t + " " + it.s + " " + (it.k || "")); return q.every((w) => h.includes(w)); }).slice(0, 40);
    if (!q.length) found = items.filter((it) => it.g === "Pages" || it.g === "Actions");
    sel = Math.min(sel, Math.max(0, found.length - 1));
    let g = "", h = "";
    found.forEach((it, i) => { if (it.g !== g) { g = it.g; h += `<h5>${esc(g)}</h5>`; }
      h += `<button type="button" role="option" class="pal-item ${i === sel ? "on" : ""}" data-i="${i}"><span class="pi">${esc(it.i)}</span><span>${esc(it.t)}<small>${esc(it.s)}</small></span></button>`; });
    pl.innerHTML = h || `<div class="pal-empty">Aucun résultat pour « ${esc(pq.value)} »</div>`;
    pl.querySelector(".on")?.scrollIntoView({ block: "nearest" });
  };
  const openPal = () => { if (pal.open) return; pq.value = ""; sel = 0; renderPal(); pal.showModal(); pq.focus(); };
  const choose = (i) => { const it = found[i]; if (!it) return; pal.close(); it.run(); };
  $("#open-palette").onclick = openPal;
  pq.addEventListener("input", () => { sel = 0; renderPal(); });
  pq.addEventListener("keydown", (e) => {
    if (e.key === "ArrowDown") { e.preventDefault(); sel = (sel + 1) % (found.length || 1); renderPal(); }
    else if (e.key === "ArrowUp") { e.preventDefault(); sel = (sel - 1 + found.length) % (found.length || 1); renderPal(); }
    else if (e.key === "Enter") { e.preventDefault(); choose(sel); }
  });
  pl.addEventListener("click", (e) => { const b = e.target.closest(".pal-item"); if (b) choose(+b.dataset.i); });
  pal.addEventListener("click", (e) => { if (e.target === pal) pal.close(); });
  addEventListener("keydown", (e) => {
    const typing = /INPUT|TEXTAREA|SELECT/.test(document.activeElement?.tagName);
    if (e.key === "/" && !typing) { e.preventDefault(); openPal(); }
  });

  /* ======================================= MODE SOUTENANCE (20 min) === */
  const mut = D.mutation;
  const worst = D.anomalies.find((b) => b.severity === "Majeure") || D.anomalies[0] || {};
  const STEPS = [
    { h: "#overview", min: 2, t: "Introduction · groupe & site", n: `${C.group_name} — ${C.members.map((m) => m.name).join(", ")}. Site testé : ${C.site.name}. ${K.cases} cas sur ${K.features} fonctionnalités, ${K.auto_pass_rate} % de réussite, ${K.concordance} % de verdicts identiques manuel / automatisé.` },
    { h: "#plan", min: 3, t: "Plan de test & risques", n: `Pour chaque fonctionnalité : objectif, périmètre, risques (impact) et critère de réussite. Montrer la matrice de traçabilité : chaque risque est couvert par au moins un cas.` },
    { h: "#cases", min: 2, t: "Cas de test manuels", n: `3 à 5 cas par étudiant : préconditions, étapes, données, résultat attendu / obtenu. Ouvrir un cas en échec pour montrer la fiche complète.` },
    { h: "#console", min: 3, t: "Exécution automatisée (Selenium)", n: `Lancer la console : chaque étape, chaque assertion avec sa ligne de code, le verdict et la durée réelle. Capture d'écran automatique en cas d'échec.` },
    { h: "#replay", min: 2, t: "Test Replay · preuves visuelles", n: `Rejouer un cas étape par étape avec les vraies captures. Commenter les sélecteurs (ID, CSS, XPath) et les attentes explicites (WebDriverWait).` },
    { h: "#analytics", min: 2, t: "Manuel vs automatisé", n: `Comparer les taux de réussite par fonctionnalité et les durées : ${sec(K.auto_total_ms)} d'exécution automatisée au total.` },
    { h: "#bugs", min: 2, t: "Anomalies détectées", n: `${K.anomalies} anomalies (${K.anomalies_by_severity.Majeure} majeure). La plus grave : ${worst.id || ""} — ${worst.title || ""}. Pour chacune : reproduction, impact, correction proposée.` },
    { h: "#mutation", min: 2, t: "Mutation Lab · qui teste les tests ?", n: mut ? `${mut.score.killed}/${mut.score.total} bugs injectés détectés (${mut.score.percent} %). Les correctifs appliqués font passer ${mut.fixes.pass}/${mut.fixes.total} cas.` : "Mutation Lab." },
    { h: "#seal", min: 1, t: "Sceau de preuve", n: `Empreinte SHA-256 de ${D.seal.files} fichiers : ${D.seal.id}. Toute capture retouchée invalide le sceau (verifier_sceau.py).` },
    { h: "#team", min: 1, t: "Conclusion & questions", n: `Problèmes rencontrés et solutions (attentes explicites, alertes JavaScript, captures). Ouvrir ORA (Ctrl+K) pour répondre aux questions avec les vrais chiffres.` },
  ];
  const TOTAL = STEPS.reduce((n, s) => n + s.min, 0) * 60;
  let pi = 0, t0 = 0, tick = null;
  const mmss = (s) => `${s < 0 ? "-" : ""}${String(Math.floor(Math.abs(s) / 60)).padStart(2, "0")}:${String(Math.abs(s) % 60).padStart(2, "0")}`;
  const drawPres = () => {
    const s = STEPS[pi];
    $("#pres-step").textContent = `Étape ${pi + 1}/${STEPS.length} · ${s.min} min`;
    $("#pres-title").textContent = s.t; $("#pres-notes").textContent = s.n;
    $("#pres-dots").innerHTML = STEPS.map((x, i) => `<button type="button" data-i="${i}" title="${esc(x.t)}" class="${i === pi ? "on" : i < pi ? "done" : ""}"></button>`).join("");
    if (location.hash !== s.h) location.hash = s.h;
  };
  const clock = () => {
    const left = TOTAL - Math.round((Date.now() - t0) / 1000), el = $("#pres-timer");
    el.textContent = mmss(left); el.classList.toggle("late", left <= 180 && left > 0); el.classList.toggle("over", left <= 0);
  };
  const startPres = () => {
    pi = 0; t0 = Date.now(); $("#pres").hidden = false; document.body.classList.add("presenting");
    drawPres(); clock(); clearInterval(tick); tick = setInterval(clock, 1000);
    document.documentElement.requestFullscreen?.().catch(() => {});
    toast("Mode soutenance · PageSuiv / PagePréc pour avancer");
  };
  const stopPres = () => { clearInterval(tick); $("#pres").hidden = true; document.body.classList.remove("presenting"); if (document.fullscreenElement) document.exitFullscreen?.(); };
  const move = (d) => { pi = Math.max(0, Math.min(STEPS.length - 1, pi + d)); drawPres(); };
  $("#present-btn").onclick = () => ($("#pres").hidden ? startPres() : stopPres());
  $("#pres-prev").onclick = () => move(-1);
  $("#pres-next").onclick = () => move(1);
  $("#pres-exit").onclick = stopPres;
  $("#pres-dots").addEventListener("click", (e) => { const b = e.target.closest("button"); if (b) { pi = +b.dataset.i; drawPres(); } });
  addEventListener("keydown", (e) => {
    if ($("#pres").hidden) return;
    if (e.key === "PageDown") { e.preventDefault(); move(1); }
    if (e.key === "PageUp") { e.preventDefault(); move(-1); }
  });
})();
