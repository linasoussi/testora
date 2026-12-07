"""
TESTORA · Mutation Lab — « Qui teste les tests ? »
==================================================
Un test qui passe ne prouve rien s'il passerait aussi sur un site cassé.
Le Mutation Lab mesure la VRAIE efficacité de nos scripts Selenium :

  1. CONTRÔLE   On télécharge la page réelle et on en fait une copie locale.
                Nos 15 tests doivent y donner exactement les mêmes verdicts
                que sur le site en ligne.
  2. MUTANTS    On crée des copies dans lesquelles on INJECTE volontairement
                un bug réaliste (une case qui ne se décoche plus, un message
                d'alerte avec une faute…). On relance les tests de l'étudiant
                concerné : si au moins un verdict change, le mutant est TUÉ
                (le bug est détecté). Sinon il SURVIT (trou dans nos tests).
                → Score de mutation = mutants tués / mutants créés.
  3. CORRECTIFS On applique nos correctifs proposés dans les fiches d'anomalie
                et on relance les 15 tests : les cas FAIL doivent passer.
                → Nos corrections sont prouvées, pas seulement proposées.

    python 04_Valeur_Ajoutee_TESTORA/mutation_lab/mutation_lab.py

Sortie : mutation_lab/mutation_report.json (lu par le Quality Engine, le
dashboard et les rapports PDF). Durée : environ 4 à 6 minutes.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import time
import urllib.request
from datetime import datetime
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HERE = Path(__file__).resolve().parent
BASE = HERE.parents[1]
AUTO = BASE / "02_Livrable_Automatisation"
PAGES, RUNS = HERE / "pages", HERE / "runs"
URL = "https://rahulshettyacademy.com/AutomationPractice/"
SCRIPTS = {"F1": "etudiant1_lina_soussi.py", "F2": "etudiant2_yassmine_mouaddeb.py", "F3": "etudiant3_wassim_loussif.py"}

# --------------------------------------------------------------------------- #
#  Mutants : un bug réaliste injecté par fonctionnalité testée
#  (le code JavaScript est exécuté après l'initialisation de la page)
# --------------------------------------------------------------------------- #
MUTANTS = [
    {"id": "M01", "feature": "F1", "title": "Une case cochée ne se décoche plus",
     "js": "document.querySelectorAll('#checkbox-example input').forEach(cb => cb.addEventListener('click', e => { if (!cb.checked) e.preventDefault(); }));"},
    {"id": "M02", "feature": "F1", "title": "Cliquer sur Radio1 sélectionne Radio2",
     "js": "const r = document.querySelectorAll(\"input[name='radioButton']\"); r[0].addEventListener('click', e => { e.preventDefault(); setTimeout(() => { r[1].checked = true; }, 0); });"},
    {"id": "M03", "feature": "F1", "title": "Cocher Option3 décoche les autres cases",
     "js": "const c = document.querySelectorAll('#checkbox-example input'); c[2].addEventListener('change', () => { c[0].checked = false; c[1].checked = false; });"},
    {"id": "M04", "feature": "F2", "title": "L'option « Option2 » est renommée « Option 2 »",
     "js": "document.querySelector(\"#dropdown-class-example option[value='option2']\").text = 'Option 2';"},
    {"id": "M05", "feature": "F2", "title": "Les suggestions apparaissent dès la 1re lettre",
     "js": "$('#autocomplete').autocomplete('option', 'minLength', 1);"},
    {"id": "M06", "feature": "F2", "title": "« Tunisia » a disparu de la liste des pays",
     "js": "const s = $('#autocomplete').autocomplete('option', 'source'); $('#autocomplete').autocomplete('option', 'source', s.filter(x => x !== 'Tunisia'));"},
    {"id": "M07", "feature": "F3", "title": "Faute de frappe dans le message d'alerte (« Helo »)",
     "js": "window.displayAlert = function () { var v = document.getElementById('name').value; alert('Helo ' + v + ', share this practice page and share your knowledge'); document.getElementById('name').value = ''; };"},
    {"id": "M08", "feature": "F3", "title": "Le champ nom n'est plus vidé après l'alerte",
     "js": "window.displayAlert = function () { var v = document.getElementById('name').value; alert('Hello ' + v + ', share this practice page and share your knowledge'); };"},
    {"id": "M09", "feature": "F3", "title": "Après « Annuler », la page est bloquée par un calque invisible",
     "js": "window.displayConfirm = function () { var v = document.getElementById('name').value; if (!confirm('Hello ' + v + ', Are you sure you want to confirm?')) { var d = document.createElement('div'); d.style.cssText = 'position:fixed;inset:0;z-index:99999'; document.body.appendChild(d); } document.getElementById('name').value = ''; };"},
    {"id": "M10", "feature": "F3", "title": "La confirmation affiche le texte de l'alerte",
     "js": "window.displayConfirm = function () { var v = document.getElementById('name').value; confirm('Hello ' + v + ', share this practice page and share your knowledge'); document.getElementById('name').value = ''; };"},
    {"id": "M11", "feature": "F3", "title": "Couleur du bouton « Alert » modifiée (changement purement visuel)",
     "js": "document.getElementById('alertbtn').style.background = 'crimson';",
     "note": "Mutant témoin : nos tests vérifient le comportement, pas l'apparence. Sa survie est attendue."},
]

# --------------------------------------------------------------------------- #
#  Correctifs : exactement ceux proposés dans les fiches d'anomalie
# --------------------------------------------------------------------------- #
FIXES = [
    {"bug": "BUG-F1-01", "title": "Relier chaque libellé à sa case (attribut for = id de la case)",
     "js": "document.querySelectorAll('#checkbox-example label').forEach(l => { l.htmlFor = l.querySelector('input').id; });"
           "document.querySelectorAll('#radio-btn-example label').forEach((l, k) => { const i = l.querySelector('input'); i.id = 'radio' + (k + 1); l.htmlFor = i.id; });"},
    {"bug": "BUG-F2-01", "title": "Limiter réellement les suggestions à 10",
     "js": "const all = $('#autocomplete').autocomplete('option', 'source');"
           "$('#autocomplete').autocomplete('option', 'source', (req, res) => res($.ui.autocomplete.filter(all, req.term).slice(0, 10)));"},
    {"bug": "BUG-F3-01", "title": "Refuser un nom vide avant d'afficher l'alerte",
     "js": "window.displayAlert = function () { var v = document.getElementById('name').value.trim();"
           " alert(v ? 'Hello ' + v + ', share this practice page and share your knowledge' : 'Veuillez saisir votre nom.');"
           " document.getElementById('name').value = ''; };"},
]


def download_page() -> str:
    req = urllib.request.Request(URL, headers={"User-Agent": "Mozilla/5.0 (TESTORA Mutation Lab)"})
    html = urllib.request.urlopen(req, timeout=30).read().decode("utf-8")
    # <base> : la copie locale charge images, styles et scripts depuis le vrai site.
    return html.replace("<head>", f'<head>\n<base href="{URL}">', 1)


def build_page(original: str, name: str, js: str = "") -> Path:
    PAGES.mkdir(parents=True, exist_ok=True)
    inject = f"\n<script>/* TESTORA {name} */ $(function () {{ {js} }});</script>\n" if js else ""
    path = PAGES / f"{name}.html"
    path.write_text(original.replace("</body>", inject + "</body>", 1), encoding="utf-8")
    return path


def run_suite(feature: str, page: Path, label: str) -> dict:
    """Exécute le script de l'étudiant sur une page locale ; renvoie {cas: verdict}."""
    out = RUNS / label
    env = {**os.environ, "TESTORA_URL": page.resolve().as_uri(), "TESTORA_OUT": str(out), "TESTORA_FAST": "1"}
    subprocess.run([sys.executable, SCRIPTS[feature], "--headless"], cwd=AUTO, env=env,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=400)
    data = json.loads((out / "results" / f"{feature}.json").read_text(encoding="utf-8"))
    return {c["id"]: {"status": c["status"], "message": c["message"]} for c in data["cases"]}


def main():
    t0 = time.perf_counter()
    shutil.rmtree(RUNS, ignore_errors=True)
    original = download_page()
    online = {f: {c["id"]: c["status"] for c in json.loads((AUTO / "results" / f"{f}.json").read_text(encoding="utf-8"))["cases"]}
              for f in SCRIPTS}

    print("1/3 · Contrôle : copie locale de la page réelle")
    control_page = build_page(original, "controle")
    control = {f: run_suite(f, control_page, f"controle_{f}") for f in SCRIPTS}
    identical = all(control[f][c]["status"] == online[f][c] for f in SCRIPTS for c in online[f])
    print(f"    verdicts identiques au site en ligne : {identical}")

    print("2/3 · Mutants")
    mutants = []
    for m in MUTANTS:
        res = run_suite(m["feature"], build_page(original, m["id"], m["js"]), m["id"])
        changed = [{"case": c, "before": control[m["feature"]][c]["status"], "after": v["status"], "message": v["message"]}
                   for c, v in res.items() if v["status"] != control[m["feature"]][c]["status"]]
        killed = bool(changed)
        mutants.append({**{k: m[k] for k in ("id", "feature", "title")}, "note": m.get("note", ""),
                        "killed": killed, "killed_by": changed, "js": m["js"]})
        print(f"    {m['id']} {'TUÉ    ' if killed else 'SURVIT '} {m['title']}"
              + (f"  ← {', '.join(x['case'] for x in changed)}" if changed else ""))

    print("3/3 · Correctifs")
    fixed_page = build_page(original, "corrige", " ".join(f["js"] for f in FIXES))
    fixed = {f: run_suite(f, fixed_page, f"corrige_{f}") for f in SCRIPTS}
    flips = [{"case": c, "before": control[f][c]["status"], "after": fixed[f][c]["status"]}
             for f in SCRIPTS for c in fixed[f] if fixed[f][c]["status"] != control[f][c]["status"]]
    fixed_pass = sum(v["status"] == "PASS" for f in SCRIPTS for v in fixed[f].values())
    total = sum(len(fixed[f]) for f in SCRIPTS)
    for x in flips:
        print(f"    {x['case']} : {x['before']} → {x['after']}")

    killed = sum(m["killed"] for m in mutants)
    report = {
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "duration_s": round(time.perf_counter() - t0),
        "control": {"identical_to_online": identical,
                    "verdicts": {f: {c: v["status"] for c, v in control[f].items()} for f in SCRIPTS}},
        "mutants": mutants,
        "score": {"killed": killed, "total": len(mutants), "percent": round(100 * killed / len(mutants), 1),
                  "by_feature": {f: {"killed": sum(m["killed"] for m in mutants if m["feature"] == f),
                                     "total": sum(m["feature"] == f for m in mutants)} for f in SCRIPTS}},
        "fixes": {"applied": [{k: x[k] for k in ("bug", "title", "js")} for x in FIXES],
                  "pass": fixed_pass, "total": total, "flips": flips,
                  "verdicts": {f: {c: v["status"] for c, v in fixed[f].items()} for f in SCRIPTS}},
    }
    (HERE / "mutation_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nScore de mutation : {killed}/{len(mutants)} ({report['score']['percent']} %) · "
          f"correctifs : {fixed_pass}/{total} PASS · {report['duration_s']} s")


if __name__ == "__main__":
    main()
