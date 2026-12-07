/* TESTORA · ORA, l'assistant du projet
   =====================================
   Répond en français aux questions sur la campagne de test.
   100 % local et hors-ligne : aucune IA en ligne, aucune donnée envoyée.
   Chaque réponse est CALCULÉE à partir des résultats réels (window.TESTORA_DATA,
   produit par quality_engine.py) : rien n'est écrit à l'avance.

   Fonctionnement : la question est normalisée (minuscules, sans accents), puis
   comparée à une liste d'« intentions » (bug le plus grave, taux de réussite,
   Mutation Lab…) grâce à des mots-clés pondérés. On repère aussi les « entités »
   citées : un étudiant, une fonctionnalité, un cas (TC-F2-05) ou un bug (BUG-F1-01).
   ORA se souvient du dernier sujet : « et pour Wassim ? » fonctionne. */
(() => {
  "use strict";
  const D = window.TESTORA_DATA;
  if (!D) return;
  const $ = (s, r = document) => r.querySelector(s);
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const norm = (s) => String(s).toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g, "").replace(/[’']/g, " ");
  const AUTO = "../../02_Livrable_Automatisation/";
  const K = D.kpis, F = D.features, BUGS = D.anomalies, M = D.mutation;
  const ALL = F.flatMap((f) => f.cases.map((c) => ({ ...c, member: f.member, fname: f.name })));
  const SEV = { Bloquante: 4, Majeure: 3, Mineure: 2, Triviale: 1 };
  const sec = (ms) => ((ms || 0) / 1000).toFixed(1) + " s";
  const first = (n) => n.split(" ")[0];
  const pill = (s) => `<span class="ora-pill ${s}">${s === "PASS" ? "✓" : "✕"} ${s}</span>`;
  const caseLink = (id) => `<a href="#replay" data-case="${id}" class="ora-link">${id}</a>`;
  const bugLink = (id) => `<a href="#bugs" class="ora-link">${id}</a>`;

  /* ------------------------------------------------------------ entités -- */
  // Mots qui désignent un étudiant / une fonctionnalité.
  const MEMBER_WORDS = {
    F1: ["lina", "soussi", "f1", "f 1", "radio", "case a cocher", "cases a cocher", "checkbox", "cocher"],
    F2: ["yassmine", "yasmine", "yassmin", "mouaddeb", "f2", "f 2", "liste deroulante", "listes deroulantes", "dropdown", "deroulant", "pays", "suggestion", "autocomplete"],
    F3: ["wassim", "wasim", "loussif", "f3", "f 3", "alerte", "alertes", "alert", "confirm", "popup", "pop up", "fenetre"],
  };
  const findFeature = (q) => {
    for (const [fid, words] of Object.entries(MEMBER_WORDS)) if (words.some((w) => q.includes(` ${w}`))) return F.find((f) => f.id === fid);
    return null;
  };
  const findCase = (q, f) => {
    let m = q.match(/tc\s*-?\s*f?\s*-?\s*(\d)\s*-?\s*0?\s*(\d)\b/);      // TC-F2-05, tc f2 05, tc f 2 0 5
    if (m) return ALL.find((c) => c.id === `TC-F${m[1]}-0${m[2]}`);
    m = q.match(/\b(?:cas|test)\s+(?:n\s*o\s+|numero\s+|n\s+)?(\d)\b/);  // « cas 5 de Lina », « test numéro 3 de Wassim »
    if (m && f) return ALL.find((c) => c.id === `TC-${f.id}-0${m[1]}`);
    const ord = { premier: 1, deuxieme: 2, second: 2, troisieme: 3, quatrieme: 4, cinquieme: 5, dernier: 5 };
    m = q.match(/\b(premier|deuxieme|second|troisieme|quatrieme|cinquieme|dernier)\s+(?:cas|test)\b/);
    if (m && f) return ALL.find((c) => c.id === `TC-${f.id}-0${ord[m[1]]}`);
    return null;
  };
  const findBug = (q) => { const m = q.match(/bug\s*-?\s*f?\s*-?\s*(\d)\s*-?\s*0?\s*(\d)\b/); return m ? BUGS.find((b) => b.id === `BUG-F${m[1]}-0${m[2]}`) : null; };
  const findMutant = (q) => { const m = q.match(/\b(?:mutant\s+)?m\s*0?(\d{1,2})\b/); return m && M ? M.mutants.find((x) => x.id === "M" + String(m[1]).padStart(2, "0")) : null; };

  /* ---------------------------------------------- correction des fautes -- */
  // Corrige les fautes de frappe ou de dictée (« asertion », « selecteurr »…)
  // en remplaçant un mot inconnu par le mot connu le plus proche (distance 1 ou 2).
  const VOCAB = ["assertion", "assertions", "selecteur", "selecteurs", "selenium", "webdriver", "mutation", "mutant", "mutants",
    "sceau", "anomalie", "anomalies", "reussite", "pourcentage", "resultat", "resultats", "recommandation", "production",
    "correction", "corriger", "capture", "captures", "navigateur", "environnement", "equipe", "professeur", "enseignant",
    "objectif", "risque", "risques", "resume", "synthese", "manuel", "automatique", "automatise", "comparaison", "difference",
    "concordance", "exploratoire", "regression", "priorite", "gravite", "severite", "suggestions", "alerte", "confirmation",
    "yassmine", "wassim", "lina", "testora", "lancer", "executer", "verifier", "echoue", "dangereux", "important", "grave"];
  const lev = (a, b) => {
    if (Math.abs(a.length - b.length) > 2) return 9;
    const d = Array.from({ length: a.length + 1 }, (_, i) => [i]);
    for (let j = 1; j <= b.length; j++) d[0][j] = j;
    for (let i = 1; i <= a.length; i++) for (let j = 1; j <= b.length; j++)
      d[i][j] = Math.min(d[i - 1][j] + 1, d[i][j - 1] + 1, d[i - 1][j - 1] + (a[i - 1] === b[j - 1] ? 0 : 1));
    return d[a.length][b.length];
  };
  const fix = (q) => q.split(" ").map((w) => {
    if (w.length < 5 || VOCAB.includes(w)) return w;
    let best = w, bd = w.length >= 8 ? 2 : 1;
    for (const v of VOCAB) { const x = lev(w, v); if (x <= bd && x > 0) { bd = x - 0.5; best = v; } }
    return best;
  }).join(" ");

  /* ---------------------------------------------- recherche plein texte -- */
  // Dernier recours : on cherche la fiche (bug, cas, mutant) qui partage le plus
  // de mots importants avec la question.
  const STOP = new Set("les des une un le la de du et en au aux est sont pour par sur dans avec que qui quoi quel quelle quels quelles pourquoi comment ce cet cette ces il elle ils on nous vous mon ma mes ton ta tes son sa ses leur leurs pas plus moins tres bien fait faire etre avoir ont dit donne moi explique expliquer dire peux peut quand combien test tests cas".split(" "));
  const toks = (s) => norm(s).split(/[^a-z0-9]+/).filter((w) => w.length > 2 && !STOP.has(w)).map((w) => w.replace(/(s|x)$/, ""));
  const DOCS = [
    ...BUGS.map((b) => ({ kind: "bug", ref: b, text: [b.id, b.title, b.actual, b.impact, b.fix, b.steps].join(" ") })),
    ...ALL.map((c) => ({ kind: "case", ref: c, text: [c.id, c.title, c.goal, c.expected, c.auto_message, c.data].join(" ") })),
    ...(M ? M.mutants.map((m) => ({ kind: "mutant", ref: m, text: [m.id, m.title, m.note].join(" ") })) : []),
  ].map((d) => ({ ...d, t: new Set(toks(d.text)) }));
  const DF = {}; DOCS.forEach((d) => d.t.forEach((w) => (DF[w] = (DF[w] || 0) + 1)));
  const search = (q) => {
    const qt = [...new Set(toks(q))];
    let best = null, bs = 0;
    for (const d of DOCS) {
      let s = 0;
      for (const w of qt) {
        const hit = d.t.has(w) ? w : (w.length >= 5 ? [...d.t].find((x) => x.startsWith(w.slice(0, 5))) : null);
        if (hit) s += Math.log(1 + DOCS.length / (DF[hit] || 1));
      }
      if (d.kind === "bug") s *= 1.15;                 // à score égal, on préfère la fiche du bug
      d.score = s;
      if (s > bs) { bs = s; best = d; }
    }
    if (bs < 2.2) return null;
    // fiches de même type presque aussi pertinentes (ex. 2 bugs sur les pays)
    best.also = DOCS.filter((d) => d !== best && d.kind === best.kind && d.score >= 0.75 * bs).slice(0, 2);
    return best;
  };

  /* --------------------------------------------------------- réponses -- */
  const bugCard = (b) => {
    const c = ALL.find((x) => x.id === b.case);
    const f = F.find((x) => x.id === b.feature);
    return `<div class="ora-card sev-${SEV[b.severity] || 1}">
      <div class="ora-card-h"><b>${esc(b.id)}</b><span>${esc(b.severity)} · ${esc(b.priority)}</span></div>
      <p><b>${esc(b.title)}</b></p>
      <p><span class="ora-k">Constaté</span> ${esc(b.actual)}</p>
      <p><span class="ora-k">Impact</span> ${esc(b.impact)}</p>
      <p><span class="ora-k">Correction</span> ${esc(b.fix)}</p>
      <p class="ora-muted">Trouvé par ${esc(f.member.name)} · ${c ? "cas " + caseLink(c.id) : esc(b.case)}</p>
      ${c && c.screenshot ? `<img src="${AUTO + c.screenshot}" alt="Capture ${c.id}" data-zoom="1">` : ""}</div>`;
  };

  const caseCard = (c) => `<div class="ora-card">
      <div class="ora-card-h"><b>${c.id}</b>${pill(c.auto)}</div>
      <p><b>${esc(c.title)}</b> · ${esc(c.member.name)} · priorité ${esc(c.priority)}</p>
      <p><span class="ora-k">Objectif</span> ${esc(c.goal)}</p>
      <p><span class="ora-k">Attendu</span> ${esc(c.expected)}</p>
      <p><span class="ora-k">Obtenu</span> ${esc(c.auto_message || "Conforme : toutes les vérifications sont correctes.")}</p>
      <p class="ora-muted">Manuel ${c.manual} · automatisé ${c.auto} · ${c.assertions.length} assert · ${sec(c.auto_ms)}
        ${c.anomaly ? " · " + bugLink(c.anomaly) : ""}</p>
      ${c.screenshot ? `<img src="${AUTO + c.screenshot}" alt="Capture ${c.id}" data-zoom="1">` : ""}
      <a href="#replay" data-case="${c.id}" class="ora-btn">▶ Rejouer ce test étape par étape</a></div>`;

  const memberSummary = (f) => {
    const pass = f.cases.filter((c) => c.auto === "PASS").length;
    const bugs = BUGS.filter((b) => b.feature === f.id);
    const mut = M?.score?.by_feature?.[f.id];
    return `<p><b>${esc(f.member.name)}</b> a testé <b>${f.id} · ${esc(f.name)}</b> avec le script <code>${esc(f.member.script)}</code>.</p>
      <div class="ora-stats"><div><b>${pass}/${f.total}</b><small>cas réussis</small></div>
        <div><b>${f.concordance} %</b><small>manuel = auto</small></div>
        <div><b>${bugs.length}</b><small>bug(s)</small></div>
        ${mut ? `<div><b>${mut.killed}/${mut.total}</b><small>mutants détectés</small></div>` : ""}</div>
      <p>${f.cases.map((c) => `${caseLink(c.id)} ${pill(c.auto)}`).join(" ")}</p>
      ${bugs.length ? `<p>Bug(s) : ${bugs.map((b) => `${bugLink(b.id)} (${esc(b.severity.toLowerCase())}) — ${esc(b.title)}`).join("<br>")}</p>` : ""}`;
  };

  /* ---------------------------------------------------------- lexique -- */
  // Définitions simples (« c'est quoi une assertion ? »), écrites pour ce projet.
  const GLOSSARY = [
    { k: ["assertion", "assert"], t: "Une assertion",
      d: "C'est une <b>vérification</b> dans le script : on compare le résultat obtenu au résultat attendu. Si c'est faux, Python lève <code>AssertionError</code> et le cas passe en ❌ FAIL.",
      ex: () => { const a = ALL.flatMap((c) => c.assertions).find((x) => !x.ok); return a ? `Exemple réel : <code>${esc(a.label)}</code> (ligne ${a.line}) a échoué et a révélé un bug.` : ""; } },
    { k: ["selecteur", "locator", "localisateur"], t: "Un sélecteur",
      d: "C'est l'« adresse » d'un élément de la page, que Selenium utilise pour le trouver : <code>By.ID</code>, <code>By.CSS_SELECTOR</code> ou <code>By.XPATH</code>.",
      ex: () => `Exemple réel : <code>driver.find_element(By.ID, "autocomplete")</code> trouve le champ pays.` },
    { k: ["xpath"], t: "XPath", d: "Un langage pour désigner un élément par sa position ou son texte dans la page. Nous l'utilisons seulement en XPath <b>relatif</b>, par exemple pour cibler le texte « Option2 »." },
    { k: ["css"], t: "Un sélecteur CSS", d: "Une façon de désigner un élément par ses attributs, ex. <code>input[name='radioButton']</code>. C'est rapide et lisible." },
    { k: ["webdriverwait", "attente explicite", "attente"], t: "Une attente explicite",
      d: "<code>WebDriverWait(driver, 10).until(...)</code> attend qu'une condition soit vraie (élément cliquable, alerte présente…) au maximum 10 s. Plus fiable qu'un <code>time.sleep</code>." },
    { k: ["selenium", "webdriver"], t: "Selenium WebDriver",
      d: "Un outil qui <b>pilote le navigateur tout seul</b> à partir d'un script (ici en Python) : il ouvre la page, clique, écrit, puis vérifie le résultat." },
    { k: ["test manuel", "manuel"], t: "Le test manuel",
      d: "Une personne exécute chaque cas <b>à la main</b> en suivant les étapes de la fiche, puis compare ce qu'elle voit au résultat attendu. Avantage : elle peut aussi explorer et remarquer des choses imprévues." },
    { k: ["test automatique", "test automatise", "automatisation", "automatique", "automatise"], t: "Le test automatisé",
      d: "Un <b>script</b> (Selenium) rejoue les mêmes cas sans intervention humaine, aussi souvent qu'on veut, avec captures et journal. Idéal pour revérifier après chaque modification du site." },
    { k: ["exploratoire"], t: "Le test exploratoire", d: "On explore librement la page sans script, pour trouver des problèmes imprévus. C'est ainsi que nous avons trouvé BUG-F2-02 (noms de pays erronés)." },
    { k: ["mutant", "mutation"], t: "Un mutant",
      d: "Une copie de la page dans laquelle on a <b>injecté un bug exprès</b>. Si nos tests le détectent, le mutant est « tué ». Ça mesure la qualité des tests eux-mêmes." },
    { k: ["sceau", "empreinte", "sha"], t: "Le sceau de preuve",
      d: "Une empreinte SHA-256 de toutes nos preuves. Si une capture ou un résultat est modifié, l'empreinte change et le sceau devient invalide." },
    { k: ["cas de test"], t: "Un cas de test", d: "Une fiche qui décrit <b>une</b> vérification : objectif, préconditions, étapes, données, résultat attendu, puis résultat obtenu et verdict." },
    { k: ["anomalie", "bug", "defaut"], t: "Une anomalie (bug)", d: "Un écart entre le résultat <b>attendu</b> et le résultat <b>obtenu</b>. Chaque anomalie a une fiche : étapes, impact, gravité, priorité et correction proposée." },
    { k: ["gravite", "severite"], t: "La gravité", d: "L'importance des conséquences d'un bug : bloquante, majeure, mineure ou triviale." },
    { k: ["priorite"], t: "La priorité", d: "L'urgence de correction (P1 = tout de suite … P4 = plus tard). Pour les cas de test : Haute, Moyenne ou Basse selon le risque." },
    { k: ["regression"], t: "Un test de régression", d: "On relance les tests après une modification pour vérifier que ce qui marchait marche toujours. C'est le grand avantage de l'automatisation." },
    { k: ["concordance"], t: "La concordance", d: `Le pourcentage de cas où le test manuel et le test automatisé donnent le même verdict. Ici : <b>${K.concordance} %</b>.` },
    { k: ["indice qualite", "indice"], t: "L'indice qualité", d: `Un score qui donne plus de poids aux cas importants (priorité Haute). Ici : <b>${K.quality_index} %</b>.` },
    { k: ["faux positif", "faux negatif"], t: "Faux positif / faux négatif",
      d: "Un <b>faux positif</b> : le test dit FAIL alors que le site marche (erreur du test). Un <b>faux négatif</b> : le test dit PASS alors qu'il y a un bug. Notre Mutation Lab mesure justement les faux négatifs : un mutant qui survit en est un." },
    { k: ["pass", "fail"], t: "PASS / FAIL", d: "PASS = le résultat obtenu est celui attendu. FAIL = il est différent : c'est un bug (ou une erreur du test)." },
    { k: ["testora"], t: "TESTORA", d: `Le nom de notre groupe et de notre plateforme : tests manuels et Selenium, dashboard, Quality Engine, Mutation Lab et sceau de preuve. Devise : « ${esc(D.config.tagline)} »` },
    { k: ["ora"], t: "ORA", d: "C'est moi 🙂 l'assistant du dashboard. Je réponds à partir des vrais résultats de la campagne, sans Internet." },
  ];
  const isDef = (q) => /(c est quoi|c quoi|qu est ce qu|qu est ce que|ca veut dire|veut dire|definition|definis|signifie|c est koi|explique moi ce qu|a quoi sert|sert a quoi|a quoi servent|pourquoi utiliser|pourquoi on utilise|role d)/.test(q);
  const glossaryFind = (q) => {
    let best = null, len = 0;
    for (const g of GLOSSARY) for (const k of g.k) if (q.includes(" " + k) && k.length > len) { best = g; len = k.length; }
    return best;
  };

  /* ---------------------------------------------- réponses supplémentaires -- */
  const howTo = (f) => ({ html: `<p>Pour lancer ${f ? "le script de <b>" + esc(f.member.name) + "</b>" : "les tests"} :</p>
      <p><b>Dans VS Code</b> : ouvrir le dossier TESTORA → <kbd>Ctrl</kbd>+<kbd>Shift</kbd>+<kbd>D</kbd> → choisir
      « ${f ? esc(f.id + " · " + f.member.name) : "▶ Campagne complète"} » → <kbd>F5</kbd>. Chrome s'ouvre et fait les tests tout seul.</p>
      <p><b>Dans un terminal</b> :</p><pre class="ora-pre">cd 02_Livrable_Automatisation\npython ${esc(f ? f.member.script : "run_all.py")}</pre>
      <p class="ora-muted">Ensuite « 📄 Générer les rapports PDF » met à jour les rapports.</p>`,
    chips: ["Quels outils avez-vous utilisés ?", "Comment vérifier le sceau ?"] });

  const whoMostBugs = () => {
    const rows = F.map((f) => ({ f, n: BUGS.filter((b) => b.feature === f.id).length })).sort((a, b) => b.n - a.n);
    return { html: `<p><b>${esc(rows[0].f.member.name)}</b> a trouvé le plus de bugs : <b>${rows[0].n}</b>
        (${BUGS.filter((b) => b.feature === rows[0].f.id).map((b) => bugLink(b.id)).join(", ")}).</p>
      ${rows.map((r) => `<div class="ora-bar"><span>${esc(first(r.f.member.name))}</span><i style="--p:${100 * r.n / rows[0].n}%"></i><b>${r.n}</b></div>`).join("")}`,
      chips: ["Quel est le bug le plus grave ?", "Liste de tous les bugs"] };
  };
  const whoBest = () => {
    const rows = F.slice().sort((a, b) => b.quality_index - a.quality_index);
    const same = new Set(F.map((f) => f.auto_pass_rate)).size === 1;
    return { html: `<p>${same ? `Égalité sur la réussite : chaque étudiant a <b>${F[0].cases.filter((c) => c.auto === "PASS").length}/${F[0].total}</b> cas réussis.
        En tenant compte de la priorité des cas (indice qualité), le classement est :` : "Classement par indice qualité :"}</p>
      ${rows.map((f, i) => `<div class="ora-bar"><span>${i + 1}. ${esc(first(f.member.name))}</span><i style="--p:${f.quality_index}%"></i><b>${f.quality_index}</b></div>`).join("")}
      <p class="ora-muted">Un score plus bas veut dire que le site a plus de problèmes sur cette fonctionnalité, pas que l'étudiant a moins bien travaillé.</p>`,
      chips: ["Qui a trouvé le plus de bugs ?", "C'est quoi l'indice qualité ?"] };
  };
  const captures = () => {
    const steps = ALL.reduce((n, c) => n + c.auto_steps.filter((s) => s.screenshot).length, 0);
    const finals = ALL.filter((c) => c.screenshot).length;
    return { html: `<p>La campagne a produit <b>${steps + finals} captures d'écran</b> : ${steps} captures d'étapes et ${finals} captures de verdict (une par cas).
      Les 3 cas en échec ont aussi un screenshot pris par <code>driver.save_screenshot()</code> dans le <code>except</code>.</p>
      <p>Toutes sont scellées dans le sceau ${esc(D.seal.id)} (${D.seal.files} fichiers de preuve).</p>
      <a href="#replay" class="ora-btn">▶ Voir les captures dans Test Replay</a>`, chips: ["C'est quoi le sceau ?"] };
  };
  const dateAns = () => ({ html: `<p>Les tests ont été exécutés le <b>${new Date(D.execution.date).toLocaleDateString("fr-FR", { day: "numeric", month: "long", year: "numeric" })}</b>
      (${esc(D.execution.environment)}).<br>Dernière mise à jour des résultats : ${esc(D.generated_at.replace("T", " à "))}.</p>`, chips: ["Quels outils avez-vous utilisés ?"] });
  const duration = () => {
    const s = ALL.slice().sort((a, b) => b.auto_ms - a.auto_ms);
    return { html: `<p>Les ${K.cases} cas automatisés durent <b>${sec(K.auto_total_ms)}</b> au total (${F.map((f) => `${esc(first(f.member.name))} ${sec(f.auto_duration_ms)}`).join(", ")}).</p>
      <p>Le plus long : ${caseLink(s[0].id)} (${sec(s[0].auto_ms)})${s[0].id.endsWith("-01") ? " — 1er cas du script : il inclut l'ouverture de Chrome et le premier chargement du site" : ""}.<br>
      Le plus court : ${caseLink(s.at(-1).id)} (${sec(s.at(-1).auto_ms)}).</p>${M ? `<p class="ora-muted">Le Mutation Lab (13 pages × 15 tests) a duré ${Math.round(M.duration_s / 60)} min.</p>` : ""}`,
      chips: ["Manuel ou automatique ?"] };
  };
  const teacher = () => {
    const t = D.config.teacher, filled = t && !t.startsWith("[");
    return { html: filled ? `<p>Enseignant(e) : <b>${esc(t)}</b>${D.config.class && !D.config.class.startsWith("[") ? " · classe " + esc(D.config.class) : ""}.</p>`
      : `<p>Le nom de l'enseignant n'est pas encore renseigné dans <code>testora.config.json</code> (champ <code>teacher</code>). Complétez-le puis relancez le Quality Engine.</p>`,
      chips: ["Présente l'équipe"] };
  };
  const grade = () => ({ html: `<p>Je ne peux pas deviner la note 🙂 Mais voici ce que le projet couvre par rapport à la consigne :</p>
      <ul><li>✓ Plan de test, ${K.cases} cas, résultats et ${K.anomalies} fiches d'anomalie</li>
      <li>✓ Un script Selenium par étudiant, avec assertions, sélecteurs et screenshots en cas d'échec</li>
      <li>✓ Journaux d'exécution et rapport final avec comparaison manuel / automatique</li>
      <li>➕ En plus : dashboard, Quality Engine, Mutation Lab (${M ? M.score.percent : "–"} %), sceau de preuve, et moi, ORA</li></ul>`,
    chips: ["Donne-moi un résumé du projet"] });
  const risks = (f) => {
    const list = f ? [f] : F;
    return { html: `<p>Risques identifiés dans le plan de test${f ? " de " + esc(first(f.member.name)) : ""} :</p>
      ${list.map((x) => `<p><b>${x.id} · ${esc(x.name)}</b></p><ul>${x.risks.map((r) => `<li>${esc(r.risk)} <span class="ora-muted">— ${esc(r.impact)}</span></li>`).join("")}</ul>`).join("")}`,
      chips: ["Quel est le bug le plus grave ?"] };
  };
  const objective = (f) => {
    const list = f ? [f] : F;
    return { html: list.map((x) => `<p><b>${x.id} · ${esc(x.name)}</b> (${esc(x.member.name)})<br>${esc(x.objective)}</p>
      <p class="ora-muted">Critère de réussite : ${esc(x.success_criteria)}</p>`).join(""), chips: f ? ["Résultats de " + first(f.member.name)] : ["Quel est le taux de réussite ?"] };
  };
  const summary = () => ({ html: `<p><b>TESTORA</b> a testé le site <b>${esc(D.config.site.name)}</b> : ${F.length} fonctionnalités, une par étudiant, ${K.cases} cas de test.</p>
      <ul><li>Chaque cas a été fait <b>à la main</b> puis <b>automatisé avec Selenium</b> (Python) : mêmes verdicts à ${K.concordance} %.</li>
      <li>Résultat : <b>${K.auto_pass}/${K.cases} réussis</b> et <b>${K.anomalies} bugs</b> trouvés, dont 1 majeur (${bugLink(BUGS.slice().sort((x, y) => SEV[y.severity] - SEV[x.severity])[0].id)}).</li>
      ${M ? `<li>Le <b>Mutation Lab</b> prouve que nos tests détectent ${M.score.killed}/${M.score.total} bugs injectés, et que nos corrections marchent (${M.fixes.pass}/${M.fixes.total}).</li>` : ""}
      <li>Toutes les preuves sont scellées : <b>${esc(D.seal.id)}</b>.</li></ul>
      <p>Décision : <b class="ora-verdict">${esc(D.decision.verdict)}</b></p>`,
    chips: ["Quel est le bug le plus grave ?", "C'est quoi le Mutation Lab ?", "Présente l'équipe"] });
  const browsers = () => ({ html: `<p>Les scripts ont été exécutés sur <b>${esc(D.environment.browser)}</b> (fenêtre ${esc(D.environment.viewport)}), sous ${esc(D.environment.os)}.
      Le pilote est fourni automatiquement par Selenium Manager.</p><p class="ora-muted">Les autres navigateurs (Edge, Firefox) n'ont pas été testés dans cette campagne.</p>`,
    chips: ["Quels outils avez-vous utilisés ?"] });
  const mutantCard = (m) => ({ html: `<div class="ora-card"><div class="ora-card-h"><b>${esc(m.id)}</b><span class="ora-pill ${m.killed ? "PASS" : "FAIL"}">${m.killed ? "✓ TUÉ" : "● SURVIT"}</span></div>
      <p><b>${esc(m.title)}</b> · ${esc(m.feature)}</p>
      <p>${m.killed ? "Détecté par " + m.killed_by.map((x) => `${caseLink(x.case)} (${x.before} → ${x.after})`).join(", ") + "." :
        "Aucun de nos tests ne l'a détecté. " + esc(m.note || "")}</p>
      ${!m.killed ? "<p>C'est normal : nos tests vérifient le <b>comportement</b> de la page (clics, textes, valeurs), pas les couleurs. Un test visuel (comparaison de captures) pourrait le détecter.</p>" : ""}</div>`,
    chips: ["C'est quoi le Mutation Lab ?", "La correction marche-t-elle ?"] });
  const docAnswer = (d, why) => {
    const more = (d.also || []).length;
    if (d.kind === "bug" && more) why = `${more + 1} bugs correspondent à votre question :`;
    if (d.kind === "bug") return { html: (why ? `<p>${esc(why)}</p>` : "") + bugCard(d.ref) + (d.also || []).map((x) => bugCard(x.ref)).join(""), chips: ["Que doit-on corriger en premier ?", "Quel est le bug le plus grave ?"] };
    if (d.kind === "case") return { html: (why ? `<p>${esc(why)}</p>` : "") + caseCard(d.ref), chips: [d.ref.anomaly ? "Explique " + d.ref.anomaly : "Quels tests ont échoué ?"] };
    return mutantCard(d.ref);
  };

  const I = [
    { id: "hello", t: "Bonjour", w: ["bonjour", "salut", "coucou", "bonsoir"], a: () =>
      ({ html: `<p>Bonjour 👋 Je suis <b>ORA</b>. Posez-moi une question sur la campagne de test TESTORA : bugs, résultats, étudiants, Mutation Lab, sceau…</p>`,
         chips: ["Quel est le bug le plus grave ?", "Quel est le taux de réussite ?", "Que doit-on corriger en premier ?"] }) },
    { id: "thanks", t: "Merci", w: ["merci", "super", "genial", "parfait", "top", "bravo"], a: () =>
      ({ html: "<p>Avec plaisir ! 😊 Une autre question ?</p>", chips: ["Faut-il mettre le site en production ?", "Présente l'équipe"] }) },
    { id: "help", t: "Aide", w: ["aide", "help", "que peux", "quoi demander", "tu sais", "qui es tu", "c est quoi ora", "comment marche"], a: () =>
      ({ html: `<p>Je réponds à partir des <b>vrais résultats</b> de la campagne (fichier <code>testora-data.js</code> produit par le Quality Engine), sans Internet. Je connais :</p>
        <ul><li>les <b>bugs</b> (gravité, impact, correction)</li><li>les <b>résultats</b> par étudiant, par cas, manuel vs automatisé</li>
        <li>les <b>sélecteurs</b> et <b>assertions</b> des scripts</li><li>le <b>Mutation Lab</b> et le <b>sceau de preuve</b></li><li>la <b>décision qualité</b> et les recommandations</li></ul>
        <p>Vous pouvez citer un cas (<i>TC-F2-05</i>), un bug (<i>BUG-F1-01</i>) ou un prénom.</p>`,
        chips: ["Explique TC-F2-05", "Résultats de Wassim", "C'est quoi le Mutation Lab ?"] }) },

    { id: "worst", t: "Bug le plus grave", w: ["plus grave", "grave", "critique", "pire", "important", "severe", "majeur", "dangereux", "serieux"], a: (e) => {
      const list = (e.f ? BUGS.filter((b) => b.feature === e.f.id) : BUGS).slice()
        .sort((x, y) => (SEV[y.severity] - SEV[x.severity]) || x.priority.localeCompare(y.priority));
      if (!list.length) return { html: `<p>Aucun bug n'a été trouvé sur ${esc(e.f.name)}. ✓</p>` };
      const b = list[0];
      return { html: `<p>Le bug le plus grave${e.f ? " de " + esc(first(e.f.member.name)) : ""} est <b>${esc(b.id)}</b>, classé <b>${esc(b.severity.toLowerCase())}</b> (priorité ${esc(b.priority)}).
        ${BUGS.filter((x) => x.severity === "Bloquante").length ? "" : "Bonne nouvelle : <b>aucun bug bloquant</b>."}</p>${bugCard(b)}`,
        chips: ["Liste de tous les bugs", "Que doit-on corriger en premier ?", "La correction marche-t-elle ?"] };
    } },
    { id: "bugs", t: "Bugs", w: ["bug", "bugs", "anomalie", "anomalies", "defaut", "probleme", "erreur", "erreurs"], a: (e) => {
      const list = e.f ? BUGS.filter((b) => b.feature === e.f.id) : BUGS;
      const by = K.anomalies_by_severity;
      const block = list.filter((x) => x.severity === "Bloquante").length;
      return { html: `<p><b>${list.length} anomalie(s)</b>${e.f ? " sur " + esc(e.f.name) + " (" + esc(first(e.f.member.name)) + ")" : ` : ${Object.entries(by).filter(([, n]) => n).map(([s, n]) => `${n} ${s.toLowerCase()}${n > 1 ? "s" : ""}`).join(", ")}`}.</p>
        <table class="ora-t"><tr><th>Bug</th><th>Gravité</th><th>Résumé</th></tr>${list.map((b) => `<tr><td>${bugLink(b.id)}</td><td>${esc(b.severity)}</td><td>${esc(b.title)}</td></tr>`).join("")}</table>
        <p>${block ? `⚠ ${block} bug(s) bloquant(s).` : "✓ Aucun bug <b>bloquant</b> : les fonctions principales restent utilisables."}</p>
        ${!e.f && K.manual_only_findings ? `<p class="ora-muted">Dont ${K.manual_only_findings} trouvée(s) uniquement en test exploratoire manuel.</p>` : ""}`,
        chips: ["Quel est le bug le plus grave ?", ...list.slice(0, 2).map((b) => "Explique " + b.id)] };
    } },
    { id: "rate", t: "Résultats", w: ["taux", "reussite", "resultat", "resultats", "score", "bilan", "pourcentage", "statistique", "chiffres"], a: (e) => {
      if (e.f) return { html: memberSummary(e.f), chips: ["Quel est le bug le plus grave de " + first(e.f.member.name) + " ?", "Manuel ou automatique ?"] };
      return { html: `<p>Sur <b>${K.cases} cas de test</b>, <b>${K.auto_pass} réussissent</b> (${K.auto_pass_rate} %), en manuel comme en automatique.</p>
        <div class="ora-stats"><div><b>${K.auto_pass_rate} %</b><small>réussite</small></div><div><b>${K.concordance} %</b><small>manuel = auto</small></div>
        <div><b>${K.high_priority_pass_rate} %</b><small>cas priorité Haute</small></div><div><b>${K.quality_index} %</b><small>indice qualité</small></div></div>
        ${F.map((f) => `<div class="ora-bar"><span>${f.id} · ${esc(first(f.member.name))}</span><i style="--p:${f.auto_pass_rate}%"></i><b>${f.cases.filter((c) => c.auto === "PASS").length}/${f.total}</b></div>`).join("")}
        <p class="ora-muted">Les ${K.cases - K.auto_pass} échecs sont de vrais bugs du site, pas des erreurs de script.</p>`,
        chips: ["Quels tests ont échoué ?", "Quel est le bug le plus grave ?"] };
    } },
    { id: "failed", t: "Cas en échec", w: ["echoue", "echec", "echecs", "fail", "rate", "rates", "pas passe", "ne passe pas"], a: (e) => {
      const list = ALL.filter((c) => c.auto !== "PASS" && (!e.f || c.feature === e.f.id));
      return { html: `<p><b>${list.length} cas en échec</b> — chacun révèle un bug réel du site :</p>
        <table class="ora-t"><tr><th>Cas</th><th>Pourquoi</th><th>Bug</th></tr>${list.map((c) => `<tr><td>${caseLink(c.id)}</td><td>${esc(c.auto_message)}</td><td>${c.anomaly ? bugLink(c.anomaly) : ""}</td></tr>`).join("")}</table>`,
        chips: list.slice(0, 2).map((c) => "Explique " + c.id).concat(["La correction marche-t-elle ?"]) };
    } },
    { id: "compare", t: "Manuel vs automatique", w: ["manuel", "manuelle", "automatique", "automatise", "comparaison", "compare", "concordance", "difference", "selenium vs"], a: () =>
      ({ html: `<p>Les verdicts manuels et automatisés sont <b>identiques à ${K.concordance} %</b> : Selenium retrouve exactement les mêmes 3 bugs que les tests faits à la main.</p>
        <table class="ora-t"><tr><th></th><th>Manuel</th><th>Automatisé</th><th>Accord</th></tr>${F.map((f) => `<tr><td>${f.id} · ${esc(first(f.member.name))}</td><td>${f.manual_pass_rate} %</td><td>${f.auto_pass_rate} %</td><td>${f.concordance} %</td></tr>`).join("")}</table>
        <p>✋ <b>Le manuel</b> a en plus trouvé ${K.manual_only_findings} bug par exploration (${BUGS.filter((b) => !b.case.startsWith("TC")).map((b) => bugLink(b.id)).join(", ")}).<br>
        🤖 <b>L'automatique</b> rejoue les ${K.cases} cas en ${sec(K.auto_total_ms)}, avec captures et journal, sans se fatiguer.</p>`,
        chips: ["Quel test est le plus lent ?", "Quels sélecteurs sont utilisés ?"] }) },
    { id: "slow", t: "Durée", w: ["lent", "rapide", "duree", "secondes", "vitesse", "performance"], a: () => {
      const s = ALL.slice().sort((a, b) => b.auto_ms - a.auto_ms);
      return { html: `<p>Les ${K.cases} cas s'exécutent en <b>${sec(K.auto_total_ms)}</b> au total.</p>
        <p>Le plus lent : ${caseLink(s[0].id)} (${sec(s[0].auto_ms)})${s[0].id.endsWith("-01") ? " — c'est le 1er cas du script : il inclut le démarrage de Chrome et le premier chargement du site" : ""}.<br>
        Le plus rapide : ${caseLink(s.at(-1).id)} (${sec(s.at(-1).auto_ms)}).</p>`, chips: ["Manuel ou automatique ?"] };
    } },
    { id: "fix", t: "Corrections prioritaires", w: ["corriger", "correction", "correctif", "reparer", "solution", "premier", "priorite", "que faire", "recommand", "conseil", "ameliorer"], a: () => {
      const r = D.recommendations.filter((x) => ["critical", "warning"].includes(x.level)).slice(0, 4);
      return { html: `<p>Voici ce que le <b>Quality Engine</b> recommande, par ordre d'urgence :</p>
        <ol class="ora-ol">${r.map((x) => `<li><b>${esc(x.title)}</b><br><span class="ora-muted">${esc(x.detail)}</span></li>`).join("")}</ol>
        ${M ? `<p>✓ Les corrections ont été <b>prouvées</b> : appliquées à une copie de la page, elles font passer ${M.fixes.pass}/${M.fixes.total} cas.</p>` : ""}`,
        chips: ["La correction marche-t-elle ?", "Faut-il mettre le site en production ?"] };
    } },
    { id: "proof", t: "Correctifs prouvés", w: ["correction marche", "corrections marchent", "marche", "fonctionne", "prouve", "preuve que", "corrigee", "page corrigee", "flip"], a: () => !M ? null :
      ({ html: `<p>Oui ✓. Le Mutation Lab a appliqué nos corrections à une copie de la page puis relancé les ${M.fixes.total} tests : <b>${M.fixes.pass}/${M.fixes.total} réussis</b>.</p>
        <table class="ora-t"><tr><th>Cas</th><th>Page réelle</th><th>Page corrigée</th></tr>${M.fixes.flips.map((x) => `<tr><td>${caseLink(x.case)}</td><td>${pill(x.before)}</td><td>${pill(x.after)}</td></tr>`).join("")}</table>`,
        chips: ["C'est quoi le Mutation Lab ?"] }) },
    { id: "mutation", t: "Mutation Lab", w: ["mutation", "mutant", "mutants", "lab", "qui teste les tests", "injecte", "fiable", "fiabilite"], a: () => !M ? null : {
      html: `<p>Le <b>Mutation Lab</b> répond à la question « <i>qui teste les tests ?</i> ». On a créé ${M.score.total} copies de la page avec un bug injecté exprès, puis relancé nos 15 tests sur chacune.</p>
        <div class="ora-stats"><div><b>${M.score.killed}/${M.score.total}</b><small>bugs détectés</small></div><div><b>${M.score.percent} %</b><small>score de mutation</small></div>
        <div><b>${M.fixes.pass}/${M.fixes.total}</b><small>page corrigée</small></div></div>
        <p>Le seul survivant : <b>${esc(M.mutants.filter((m) => !m.killed).map((m) => m.id + " — " + m.title).join(", "))}</b>. C'est voulu : nos tests vérifient le comportement, pas les couleurs.</p>
        <a href="#mutation" class="ora-btn">⚗ Ouvrir le Mutation Lab</a>`, chips: ["La correction marche-t-elle ?", "C'est quoi le sceau ?"] } },
    { id: "seal", t: "Sceau de preuve", w: ["sceau", "seal", "sha", "empreinte", "signature", "adn", "falsifi", "triche", "authentique", "verifier"], a: () =>
      ({ html: `<p>Le <b>sceau de preuve</b> est notre signature : une empreinte SHA-256 calculée sur <b>${D.seal.files} fichiers</b> (catalogue manuel, résultats, chaque capture).</p>
        <div class="ora-seal">${D.seal.svg}<div><small>Identifiant</small><b>${esc(D.seal.id)}</b><code>${esc(D.seal.sha256.slice(0, 32))}…</code></div></div>
        <p>Il est imprimé en bas de chaque page des PDF. Si une capture ou un verdict est modifié, <code>verifier_sceau.py</code> le déclare <b>invalide</b>.</p>`,
        chips: ["C'est quoi le Mutation Lab ?", "Présente l'équipe"] }) },
    { id: "decision", t: "Décision qualité", w: ["production", "decision", "livrer", "go", "mettre en ligne", "deployer", "pret", "valider", "verdict"], a: () =>
      ({ html: `<p>Décision qualité : <b class="ora-verdict">${esc(D.decision.verdict)}</b></p><ul>${D.decision.reasons.map((r) => `<li>${esc(r)}</li>`).join("")}</ul>
        <p>Autrement dit : les fonctions essentielles marchent, mais il faut d'abord corriger ${bugLink(BUGS.slice().sort((x, y) => SEV[y.severity] - SEV[x.severity])[0].id)}.</p>`,
        chips: ["Que doit-on corriger en premier ?", "Quel est le bug le plus grave ?"] }) },
    { id: "selectors", t: "Sélecteurs", w: ["selecteur", "selecteurs", "locator", "xpath", "css", "by.id", "by id", "localis", "find_element"], a: (e) => {
      const cases = e.f ? e.f.cases : ALL;
      const seen = new Map();
      cases.forEach((c) => c.selectors.forEach((s) => seen.set(s.by + s.value, s)));
      const by = {}; [...seen.values()].forEach((s) => (by[s.by] = (by[s.by] || 0) + 1));
      return { html: `<p><b>${seen.size} sélecteurs différents</b>${e.f ? " dans le script de " + esc(first(e.f.member.name)) : ""}, écrits comme dans le TP du cours (<code>driver.find_element(By.…)</code>) :</p>
        <p>${Object.entries(by).map(([k, n]) => `<span class="ora-tag">By.${{ id: "ID", "css selector": "CSS_SELECTOR", xpath: "XPATH" }[k] || k}</span> × ${n}`).join(" &nbsp; ")}</p>
        <table class="ora-t">${[...seen.values()].slice(0, 6).map((s) => `<tr><td>${esc(s.name)}</td><td><code>${esc(s.value)}</code></td></tr>`).join("")}</table>
        <p class="ora-muted">Priorité à l'id, puis à un attribut stable en CSS, et un XPath relatif seulement pour cibler un texte.</p>`,
        chips: ["Et les assertions ?", "Résultats de Yassmine"] };
    } },
    { id: "asserts", t: "Assertions", w: ["assert", "assertion", "assertions", "verification", "verifications"], a: (e) => {
      const list = (e.f ? e.f.cases : ALL).flatMap((c) => c.assertions);
      const by = {}; list.forEach((a) => (by[a.kind] = (by[a.kind] || 0) + 1));
      const ko = list.filter((a) => !a.ok);
      return { html: `<p><b>${list.length} assertions</b> exécutées${e.f ? " par " + esc(first(e.f.member.name)) : ""}, dont <b>${list.length - ko.length} vraies</b> ✓ et ${ko.length} fausse(s) ✕.</p>
        <p>${Object.entries(by).map(([k, n]) => `<span class="ora-tag">${esc(k)}</span> × ${n}`).join(" &nbsp; ")}</p>
        ${ko.length ? `<p>Assertions fausses (= bugs trouvés) :</p><table class="ora-t">${ko.map((a) => `<tr><td>l.${a.line}</td><td><code>${esc(a.label)}</code></td></tr>`).join("")}</table>` : ""}`,
        chips: ["Quels sélecteurs sont utilisés ?", "Quels tests ont échoué ?"] };
    } },
    { id: "team", t: "Équipe", w: ["equipe", "membres", "membre", "etudiant", "etudiants", "groupe", "qui a fait", "presente l equipe", "qui etes vous"], a: () =>
      ({ html: `<p>Le groupe <b>${esc(D.config.group_name)}</b> — <i>${esc(D.config.tagline)}</i></p>
        ${F.map((f) => `<div class="ora-member"><span>${esc(f.member.initials)}</span><div><b>${esc(f.member.name)}</b><br><small>${f.id} · ${esc(f.name)} · ${f.cases.filter((c) => c.auto === "PASS").length}/${f.total} réussis</small></div></div>`).join("")}`,
        chips: F.map((f) => "Résultats de " + first(f.member.name)) }) },
    { id: "site", t: "Site testé", w: ["site", "fonctionnalite", "fonctionnalites", "quel site", "site teste", "application testee"], a: () =>
      ({ html: `<p>Site testé : <b>${esc(D.config.site.name)}</b><br><code>${esc(D.config.site.url)}</code></p>
        <p>${F.length} fonctionnalités, 5 cas chacune, testées à la main puis avec Selenium (Python) :</p>
        <ul>${F.map((f) => `<li><b>${f.id} · ${esc(f.name)}</b> — ${esc(f.member.name)}</li>`).join("")}</ul>`,
        chips: ["Quel est le taux de réussite ?", "Quels outils avez-vous utilisés ?"] }) },
    { id: "env", t: "Outils", w: ["outil", "outils", "environnement", "python", "chrome", "version", "navigateur", "technologie", "vs code"], a: () => {
      const v = D.environment;
      return { html: `<ul><li><b>Python</b> ${esc(v.python)}</li><li><b>Selenium WebDriver</b> ${esc(v.selenium)}</li><li><b>Navigateur</b> ${esc(v.browser)} · fenêtre ${esc(v.viewport)}</li>
        <li><b>Système</b> ${esc(v.os)}</li><li><b>Éditeur</b> Visual Studio Code (lancement avec F5)</li></ul>
        <p class="ora-muted">Dashboard et assistant : HTML, CSS et JavaScript, sans bibliothèque ni Internet.</p>`, chips: ["Quels sélecteurs sont utilisés ?"] };
    } },
  ];

  /* --------------------------------------------------------- moteur -- */
  // 1) on nettoie la question et on corrige les fautes ;
  // 2) on repère les entités (étudiant, cas, bug, mutant) ;
  // 3) des RÈGLES précises (type de question : combien, qui, pourquoi, comment,
  //    c'est quoi…) sont testées dans l'ordre ;
  // 4) sinon, score par mots-clés ; 5) sinon, recherche plein texte dans les fiches.
  const H = Object.fromEntries(I.map((i) => [i.id, i.a]));
  let last = null;                                     // mémoire : « et pour Wassim ? »
  const answer = (raw) => {
    const q = " " + fix(norm(raw).replace(/[^a-z0-9]+/g, " ").trim()) + " ";
    const has = (...w) => w.some((x) => q.includes(x));
    const f = findFeature(q);
    const ctx = { f };
    const out = (topic, r, keep) => { if (keep) last = keep; return r ? { ...r, topic } : null; };
    const short = q.trim().split(" ").length <= 3;

    // Suite de conversation : « et pour Wassim ? », « et Lina ? »
    if (f && last && /^\s*(et|pour|avec|de|meme chose)\b/.test(q) && q.trim().split(" ").length <= 5)
      return out(last.topic + " · " + first(f.member.name), last.run(ctx), last);

    const b = findBug(q), c = findCase(q, f), m = findMutant(q);
    if (b) return out("Fiche " + b.id, { html: bugCard(b), chips: ["Quel est le bug le plus grave ?", "Que doit-on corriger en premier ?"] });
    if (m && has("mutant", " m")) return out("Mutant " + m.id, mutantCard(m));
    if (c) return out("Cas " + c.id, { html: (has("pourquoi") && c.auto !== "PASS" ? `<p>${caseLink(c.id)} échoue parce que : <b>${esc(c.auto_message)}</b>. C'est un vrai bug du site${c.anomaly ? " (" + bugLink(c.anomaly) + ")" : ""}, pas une erreur du script.</p>` : "") + caseCard(c),
      chips: [c.anomaly ? "Explique " + c.anomaly : "Quels tests ont échoué ?", "Résultats de " + first(c.member.name)] });

    // « c'est quoi … ? »
    if (isDef(q) && !has(" plus ", " pire ", " moins ")) {
      if (has("difference")) return out("Manuel vs automatique", H.compare(ctx));
      if (has("mutation lab", " lab ")) return out("Mutation Lab", H.mutation(ctx));
      const g = glossaryFind(q);
      if (g) return out("Définition", { html: `<p><b>${g.t}</b> — ${g.d}</p>${g.ex ? `<p class="ora-muted">${g.ex()}</p>` : ""}`,
        chips: ["C'est quoi un sélecteur ?", "C'est quoi un mutant ?", "Donne-moi un résumé du projet"].filter((x) => !norm(x).includes(g.k[0])) });
    }
    if (has("difference", "comparer", "compar", " vs ", "versus")) return out("Manuel vs automatique", H.compare(ctx));

    // politesse et aide
    if (has("comment ca va", "ca va ", "tu vas bien")) return out("Discussion", { html: "<p>Très bien, merci 😊 Je suis prête à répondre sur la campagne TESTORA. Que voulez-vous savoir ?</p>", chips: ["Donne-moi un résumé du projet", "Quel est le bug le plus grave ?"] });
    if (has("que peux", "tu peux faire", "quoi demander", "que sais tu", " aide ", " help ", "tu sers a quoi", "qui es tu")) return out("Aide", H.help(ctx));
    if ((short || /^\s*(bonjour|salut|coucou|bonsoir|hello)\b/.test(q)) && has("bonjour", "salut", "hello", "coucou", "bonsoir", " hey ")) return out("Bonjour", H.hello(ctx));
    if (short && has("merci", "super", "genial", "parfait", "bravo", " top ")) return out("Merci", H.thanks(ctx));

    // comment … ?
    if (has("comment", "facon de", "etapes pour") && has("lancer", "executer", "demarrer", "tourner", " run", "utiliser", "ouvrir", "faire marcher"))
      return out("Lancer les tests", howTo(f), { topic: "Lancer les tests", run: (x) => howTo(x.f) });
    if (has("comment") && has("verifier", "controler") && has("sceau", "preuve")) return out("Sceau", H.seal(ctx));

    // ce qui ne marche pas, corrections, captures, langage
    if (has("ne marche pas", "marche pas", "ne fonctionne pas", "fonctionne pas", "ne va pas", "qui cloche", "defaillant"))
      return out("Ce qui ne marche pas", H.bugs(ctx), { topic: "Bugs", run: H.bugs });
    if (has("correction", "corriger", "correctif", "solution", "reparer") && f) {
      const list = BUGS.filter((x) => x.feature === f.id);
      return out("Correction · " + first(f.member.name), { html: `<p>Correction proposée pour ${list.length > 1 ? "les bugs" : "le bug"} de <b>${esc(f.name)}</b> :</p>` + list.map(bugCard).join(""),
        chips: ["La correction marche-t-elle ?", "Que doit-on corriger en premier ?"] }, { topic: "Correction", run: (x) => ({ html: BUGS.filter((y) => y.feature === x.f.id).map(bugCard).join("") }) });
    }
    if (has("developpeur", "que faire", "quoi faire", "prochaine etape", "a faire")) return out("Corrections prioritaires", H.fix(ctx));
    if (has("capture", "screenshot", "image", "photo")) return out("Captures", captures());
    if (has("langage", "python", "programmation", "technologie", "framework", "librairie", "bibliotheque")) return out("Outils", H.env(ctx));
    if (has(" cas ", " test ") && has("plus important", "prioritaire", "priorite haute", "critique")) {
      const hi = ALL.filter((x) => x.priority === "Haute");
      return out("Cas prioritaires", { html: `<p>Les cas les plus importants sont les <b>${hi.length} cas de priorité Haute</b> : ${hi.filter((x) => x.auto === "PASS").length}/${hi.length} réussissent ✓.</p>
        <p>${hi.map((x) => `${caseLink(x.id)} ${esc(x.title)}`).join("<br>")}</p>`, chips: ["Quels tests ont échoué ?"] });
    }

    // qui … ?
    if (has(" qui ") && has("plus de bug", "plus de bugs", "plus d anomalie", "le plus de")) return out("Qui a trouvé le plus de bugs", whoMostBugs());
    if (has(" qui ") && has("meilleur", "mieux", "premier", "gagne", "plus fort")) return out("Classement", whoBest());
    if (has("professeur", "prof ", "enseignant", "encadrant", "classe ")) return out("Enseignant", teacher());
    if (has(" qui ") && has("trouve", "decouvert") && !has("plus")) {
      const d = search(q); if (d && d.kind === "bug") return out("Fiche " + d.ref.id, docAnswer(d));
    }

    // combien … ?
    if (has("combien", "nombre", "total de", "how many")) {
      if (has("bug", "anomalie", "defaut", "probleme", "erreur")) return out("Nombre de bugs", H.bugs(ctx), { topic: "Bugs", run: H.bugs });
      if (has("capture", "screenshot", "image", "photo")) return out("Captures", captures());
      if (has("temps", "duree", "seconde", "minute")) return out("Durée", duration());
      if (has("assert", "verification")) return out("Assertions", H.asserts(ctx), { topic: "Assertions", run: H.asserts });
      if (has("selecteur", "locator")) return out("Sélecteurs", H.selectors(ctx), { topic: "Sélecteurs", run: H.selectors });
      if (has("mutant")) return out("Mutation Lab", H.mutation(ctx));
      if (has("echou", "fail", "rate")) return out("Cas en échec", H.failed(ctx), { topic: "Cas en échec", run: H.failed });
      if (has("etudiant", "membre", "personne")) return out("Équipe", H.team(ctx));
      return out("Résultats", H.rate(ctx), { topic: "Résultats", run: H.rate });
    }
    if (has("combien de temps", "duree", "plus long", "plus lent", "plus rapide", "temps d execution", "a dure")) return out("Durée", duration());
    if (has(" date", " quand", " jour ", "quel jour")) return out("Date", dateAns());

    // pourquoi … ? (mutant survivant, puis recherche dans les fiches)
    if (has("surviv", "survecu", "pas detecte", "pas ete detecte")) {
      const s = M && M.mutants.find((x) => !x.killed); if (s) return out("Mutant " + s.id, mutantCard(s));
    }
    if (has("pourquoi", "explique", "probleme", "souci", "bug des", "bug du", "bug de la", "bug sur")) {
      const d = search(q);
      if (d) return out(d.kind === "bug" ? "Fiche " + d.ref.id : d.kind === "case" ? "Cas " + d.ref.id : "Mutant " + d.ref.id, docAnswer(d));
    }

    // autres sujets précis
    if (has("note", "merite", "noter", "evaluation")) return out("Évaluation", grade());
    if (has("risque")) return out("Risques", risks(f), { topic: "Risques", run: (x) => risks(x.f) });
    if (has("objectif", " but ", "a quoi sert", "sert a quoi", "que fait", "que verifie", "teste quoi")) return out("Objectif", objective(f), { topic: "Objectif", run: (x) => objective(x.f) });
    if (has("resume", "synthese", "en bref", "en resume", "presente le projet", "presentation du projet", "parle moi du projet", "le projet")) return out("Résumé du projet", summary());
    if (has("navigateur", "chrome", "firefox", "edge")) return out("Navigateur", browsers());

    // score par mots-clés (intentions générales)
    let best = null, score = 0;
    for (const it of I) {
      const s = it.w.reduce((n, w) => n + (q.includes(w.length <= 3 ? ` ${w} ` : w) ? w.length : 0), 0);
      if (s > score) { score = s; best = it; }
    }
    if (best) return out(best.t, best.a(ctx), { topic: best.t, run: best.a });
    if (f) return out(f.member.name, { html: memberSummary(f), chips: ["Quel est le bug le plus grave de " + first(f.member.name) + " ?", "Quel est l'objectif du test de " + first(f.member.name) + " ?"] },
      { topic: "Résultats", run: H.rate });

    // recherche plein texte
    const d = search(q);
    if (d) return out("Fiche la plus proche", docAnswer(d, "Voici ce qui correspond le mieux à votre question :"));
    return out("Non compris", { html: `<p>Je n'ai pas compris 🤔 Je réponds sur la campagne TESTORA : bugs, résultats, cas de test, étudiants, Mutation Lab, sceau, outils, définitions…</p>
      <p class="ora-muted">Astuce : citez un prénom, un cas (TC-F2-05) ou un bug (BUG-F1-01).</p>`,
      chips: ["Donne-moi un résumé du projet", "Quel est le bug le plus grave ?", "Qu'est-ce que tu peux faire ?"] });
  };

  /* -------------------------------------------------------- interface -- */
  document.body.insertAdjacentHTML("beforeend", `
    <button id="ora-fab" type="button" aria-label="Ouvrir l'assistant ORA"><span class="ora-orb"></span><b>Demander à ORA</b></button>
    <section id="ora" aria-label="Assistant ORA" hidden>
      <header><span class="ora-orb"></span><div><b>ORA</b><small>Assistant TESTORA · répond avec les vrais résultats</small></div>
        <button type="button" id="ora-close" aria-label="Fermer">✕</button></header>
      <div id="ora-log" aria-live="polite"></div>
      <div id="ora-chips"></div>
      <form id="ora-form"><input id="ora-in" autocomplete="off" placeholder="Posez une question… ex. quel est le bug le plus grave ?">
        <button type="submit" aria-label="Envoyer">➤</button></form>
      <footer>100 % local · aucune donnée envoyée · <kbd>Ctrl</kbd>+<kbd>K</kbd></footer>
    </section>`);
  const box = $("#ora"), log = $("#ora-log"), input = $("#ora-in");
  const chipsEl = $("#ora-chips");
  const setChips = (list) => { chipsEl.innerHTML = (list || []).map((t) => `<button type="button">${esc(t)}</button>`).join(""); };
  const scroll = () => { log.scrollTop = log.scrollHeight; };

  const speak = (el) => {
    if (!("speechSynthesis" in window)) return;
    speechSynthesis.cancel();
    const u = new SpeechSynthesisUtterance(el.innerText.replace(/[✓✕➤▶⚗]/g, ""));
    u.lang = "fr-FR"; u.rate = 1.05;
    const v = speechSynthesis.getVoices().find((x) => x.lang.startsWith("fr")); if (v) u.voice = v;
    speechSynthesis.speak(u);
  };

  const ask = (text, silent = false) => {
    text = text.trim(); if (!text) return;
    if (!silent) log.insertAdjacentHTML("beforeend", `<div class="ora-msg me">${esc(text)}</div>`);
    input.value = ""; setChips([]);
    const typing = document.createElement("div");
    typing.className = "ora-msg bot typing"; typing.innerHTML = "<i></i><i></i><i></i>";
    log.appendChild(typing); scroll();
    const r = answer(text);
    setTimeout(() => {
      typing.remove();
      const msg = document.createElement("div");
      msg.className = "ora-msg bot";
      msg.innerHTML = (r.topic && !silent ? `<span class="ora-topic">Compris : ${esc(r.topic)}</span>` : "") + r.html + ("speechSynthesis" in window ? `<button type="button" class="ora-say" title="Écouter la réponse">🔊</button>` : "");
      log.appendChild(msg);
      [...msg.children].forEach((el, i) => { el.style.animationDelay = i * 70 + "ms"; });   // apparition progressive
      msg.querySelector(".ora-say")?.addEventListener("click", () => speak(msg));
      setChips(r.chips); log.scrollTop = msg.offsetTop - 10;   // on lit la réponse depuis son début
    }, 450 + Math.min(700, r.html.length / 6));
  };

  const open = () => {
    box.hidden = false; $("#ora-fab").classList.add("off");
    if (!log.children.length) ask("Bonjour", true);
    setTimeout(() => input.focus(), 50);
  };
  const close = () => { box.hidden = true; $("#ora-fab").classList.remove("off"); speechSynthesis?.cancel(); };
  $("#ora-fab").onclick = open;
  $("#ora-close").onclick = close;
  $("#ora-form").onsubmit = (e) => { e.preventDefault(); ask(input.value); };
  chipsEl.onclick = (e) => { const bt = e.target.closest("button"); if (bt) ask(bt.textContent); };
  log.addEventListener("click", (e) => { if (e.target.closest("a[href^='#']") && innerWidth < 900) close(); });
  addEventListener("keydown", (e) => {
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") { e.preventDefault(); box.hidden ? open() : close(); }
    if (e.key === "Escape" && !box.hidden) close();
  });

  window.TESTORA_ASK = (q) => answer(q);               // utile pour vérifier les réponses
})();
