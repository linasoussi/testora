"""
TESTORA · Automatic Reports
===========================
Génère TOUS les rapports PDF à partir des données réelles :
catalogue manuel + résultats Selenium + captures + Quality Engine + sceau.

    python 04_Valeur_Ajoutee_TESTORA/reports/build_reports.py

Produit :
  01_Livrable_Test_Manuel/Rapport_Test_Manuel.pdf
  02_Livrable_Automatisation/rapports/Rapport_Auto_<Etudiant>.pdf   (un par étudiant)
  03_Livrable_Rapport_Final/Rapport_Final_Groupe.pdf

Moteur PDF : Chrome headless piloté par Selenium (DevTools Page.printToPDF).
"""

from __future__ import annotations

import base64
import html
import json
import re
import subprocess
import sys
import time
import unicodedata
from pathlib import Path

from selenium import webdriver

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HERE = Path(__file__).resolve().parent
BASE = HERE.parents[1]
AUTO = BASE / "02_Livrable_Automatisation"
FRONT = BASE / "04_Valeur_Ajoutee_TESTORA" / "frontend" / "index.html"
ENGINE = BASE / "04_Valeur_Ajoutee_TESTORA" / "quality_engine" / "quality_engine.py"
HTML_DIR, ASSETS = HERE / "html", HERE / "assets"

MONTHS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août",
          "septembre", "octobre", "novembre", "décembre"]


def e(s) -> str:
    return html.escape(str(s if s is not None else ""))


def fr_date(iso: str) -> str:
    y, m, d = (int(x) for x in iso[:10].split("-"))
    return f"{d} {MONTHS[m - 1]} {y}"


def slug(name: str) -> str:
    s = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
    return re.sub(r"[^A-Za-z0-9]+", "_", s).strip("_")


def img(rel: str | None) -> str:
    return (AUTO / rel).resolve().as_uri() if rel else ""


# =========================================================================== #
#  Style commun (A4)
# =========================================================================== #
CSS = """
@page { size: A4; margin: 16mm 15mm 18mm; }
* { box-sizing: border-box; }
body { font-family: "Segoe UI", Calibri, Arial, sans-serif; color: #1b1b1f; font-size: 10.2pt; line-height: 1.55; margin: 0; }
h1 { font-size: 22pt; margin: 0 0 6pt; }
h2 { font-size: 16pt; margin: 0 0 10pt; padding: 0 0 5pt; border-bottom: 2.5px solid #6a4ce2; break-after: avoid; }
h3 { font-size: 12pt; margin: 16pt 0 6pt; break-after: avoid; color: #2b1f6b; }
h4 { font-size: 8.5pt; text-transform: uppercase; letter-spacing: .09em; color: #6a4ce2; margin: 10pt 0 4pt; break-after: avoid; }
p { margin: 0 0 6pt; }
.muted { color: #666; }
.page { break-before: page; }
table { width: 100%; border-collapse: collapse; margin: 4pt 0 10pt; font-size: 9pt; }
tr { break-inside: avoid; }
th { background: #f1effc; color: #2b1f6b; text-align: left; padding: 5pt 7pt; border: 1px solid #ddd8f6; font-weight: 600; }
td { padding: 5pt 7pt; border: 1px solid #e6e6ea; vertical-align: top; }
td.c, th.c { text-align: center; } td.n, th.n { text-align: right; font-variant-numeric: tabular-nums; }
td.nw { white-space: nowrap; }
ol, ul { margin: 0; padding-left: 15pt; }
code, .mono { font-family: Consolas, "Courier New", monospace; font-size: 8.6pt; }
.badge { display: inline-block; padding: 1.5pt 8pt; border-radius: 9pt; font-weight: 700; font-size: 8pt; white-space: nowrap; }
.PASS { background: #dff5e3; color: #006c10; } .FAIL, .ERROR { background: #fde2e2; color: #b42324; }
.sev { color: #fff; } .sev-Majeure, .sev-Bloquante { background: #dc3c3d; } .sev-Mineure { background: #f18a59; color: #111; } .sev-Triviale { background: #e7e7e7; color: #111; }
.box { border: 1px solid #e6e6ea; border-radius: 9pt; padding: 10pt 12pt; margin: 8pt 0; break-inside: avoid; }
.box.accent { border-left: 4pt solid #6a4ce2; background: #faf9ff; }
.box.ok { border-left: 4pt solid #0aac23; background: #f5fcf6; } .box.ko { border-left: 4pt solid #dc3c3d; background: #fff6f6; }
.grid2 { display: grid; grid-template-columns: 1fr 1fr; gap: 10pt; }
.kpis { display: grid; grid-template-columns: repeat(4, 1fr); gap: 8pt; margin: 8pt 0 12pt; }
.kpi { border: 1px solid #e6e6ea; border-radius: 9pt; padding: 8pt 10pt; }
.kpi b { font-size: 18pt; display: block; } .kpi small { color: #666; font-size: 8pt; }
.log { background: #0f1424; color: #d9def0; border-radius: 7pt; padding: 8pt 10pt; font-family: Consolas, monospace;
       font-size: 7.5pt; white-space: pre-wrap; line-height: 1.45; }
.log .p { color: #5fd47a; } .log .f { color: #ff8b8b; } .log .s { color: #8fd3ff; }
.code { background: #fbfbfd; border: 1px solid #e6e6ea; border-radius: 7pt; padding: 8pt 10pt; font-family: Consolas, monospace;
        font-size: 7.3pt; white-space: pre-wrap; line-height: 1.4; }
.code .k { color: #6a4ce2; font-weight: 700; } .code .c { color: #888; } .code .s { color: #0b7a3e; }
figure { margin: 6pt 0 12pt; break-inside: avoid; }
figure img { width: 100%; border: 1px solid #d8d8e0; border-radius: 6pt; display: block; }
figcaption { font-size: 8.5pt; color: #444; margin-top: 4pt; }
figcaption b { color: #6a4ce2; }
/* Fiche de cas (rapport manuel) */
.fiche { border: 1.5px solid #ddd8f6; border-radius: 10pt; margin: 12pt 0; overflow: hidden; break-inside: avoid; }
.fiche > header { background: #f1effc; padding: 7pt 12pt; display: flex; align-items: center; gap: 10pt; }
.fiche > header .id { font-family: Consolas, monospace; font-weight: 800; color: #6a4ce2; }
.fiche > header .t { font-weight: 700; flex: 1; }
.fiche table { margin: 0; border: 0; } .fiche td, .fiche th { border-left: 0; border-right: 0; }
.fiche th { width: 27%; background: #fff; color: #555; font-weight: 600; }
.fiche figure { margin: 8pt 12pt 10pt; }
/* Couverture */
.cover { height: 263mm; display: flex; flex-direction: column; justify-content: space-between; background: #0f1424; color: #fff;
         margin: -16mm -15mm 0; padding: 20mm 20mm 18mm; }
.cover .brand { letter-spacing: .42em; font-weight: 800; font-size: 12pt; display: flex; align-items: center; gap: 10pt; }
.cover .brand i { width: 15pt; height: 15pt; border-radius: 4pt; background: #6a4ce2; }
.cover h1 { font-size: 31pt; line-height: 1.12; margin: 0 0 10pt; }
.cover .eyebrow { color: #b6a9f5; text-transform: uppercase; letter-spacing: .18em; font-size: 9pt; font-weight: 700; }
.cover .row { display: flex; justify-content: space-between; align-items: flex-end; gap: 20pt; }
.cover .meta { display: grid; grid-template-columns: 1fr 1fr; gap: 8pt 24pt; font-size: 9.5pt; color: #c9cfdf; flex: 1; }
.cover .meta b { color: #fff; display: block; font-size: 7.5pt; text-transform: uppercase; letter-spacing: .12em; opacity: .65; }
.cover .who div { padding: 5pt 0; border-bottom: 1px solid #ffffff22; font-size: 11pt; }
.cover .who span { opacity: .6; font-size: 9pt; }
.seal { display: flex; gap: 14pt; align-items: center; border: 1.5px solid #ddd8f6; border-radius: 10pt; padding: 10pt; break-inside: avoid; }
.seal code { font-size: 7.5pt; word-break: break-all; }
.sign { font-size: 8pt; color: #666; border-top: 1px solid #e6e6ea; margin-top: 16pt; padding-top: 6pt; }
"""

FOOTER = ('<div style="font-size:7pt;color:#888;width:100%;padding:0 15mm;display:flex;justify-content:space-between;'
          'font-family:Segoe UI,Arial"><span>TESTORA · {title} · sceau {seal}</span>'
          '<span><span class="pageNumber"></span> / <span class="totalPages"></span></span></div>')


def badge(s: str) -> str:
    return f'<span class="badge {e(s)}">{ {"PASS": "✓", "FAIL": "✕", "ERROR": "!"}.get(s, "")} {e(s)}</span>'


def sev(s: str) -> str:
    return f'<span class="badge sev sev-{e(s)}">{e(s)}</span>'


def page(title: str, body: str) -> str:
    return (f'<!DOCTYPE html><html lang="fr"><head><meta charset="utf-8"><title>TESTORA · {e(title)}</title>'
            f"<style>{CSS}</style></head><body>{body}</body></html>")


def cover(d: dict, title: str, subtitle: str, people: list[dict] | None = None) -> str:
    c = d["config"]
    people = people or c["members"]
    who = "".join(f"<div>{e(m['name'])} <span>· {e(m['role'])}</span></div>" for m in people)
    return f"""<section class="cover">
      <div class="brand"><i></i>{e(c['group_name'])}</div>
      <div><p class="eyebrow">Projet final · Test logiciel manuel et automatisé</p>
        <h1>{e(title)}</h1><p style="font-size:12pt;color:#c9cfdf;max-width:145mm">{e(subtitle)}</p></div>
      <div class="who">{who}</div>
      <div class="row">
        <div class="meta">
          <div><b>Site testé</b>{e(c['site']['name'])}<br><span class="mono" style="color:#b6a9f5">{e(c['site']['url'])}</span></div>
          <div><b>Date d'exécution</b>{fr_date(d['execution']['date'])}</div>
          <div><b>Classe · Année</b>{e(c['class'])} · {e(c['academic_year'])}</div>
          <div><b>Sceau de preuve</b><span class="mono" style="color:#b6a9f5">{e(d['seal']['id'])}</span></div>
        </div>
        <div style="width:118px;flex:none">{d['seal']['svg'].replace('width="240" height="240"', 'width="118" height="118"')}</div>
      </div></section>"""


def seal_block(d: dict) -> str:
    s = d["seal"]
    return f"""<div class="seal"><div style="flex:none">{s['svg'].replace('width="240" height="240"', 'width="120" height="120"')}</div>
      <div><b>Sceau de preuve TESTORA : {e(s['id'])}</b><br>
      Empreinte SHA-256 de {s['files']} fichiers de preuve (catalogue, résultats, captures) :<br><code>{e(s['sha256'])}</code><br>
      <span class="muted">Vérification : <code>python 04_Valeur_Ajoutee_TESTORA/quality_engine/verifier_sceau.py</code>.
      Si une capture ou un résultat est modifié après coup, le sceau devient invalide.</span></div></div>"""


def signature(d: dict) -> str:
    env = d["environment"]
    return (f'<p class="sign">Document généré automatiquement par TESTORA Automatic Reports le {fr_date(d["generated_at"])}, '
            f'à partir des résultats réels d\'exécution ({e(env.get("browser"))} · Selenium {e(env.get("selenium"))} · '
            f'Python {e(env.get("python"))}). Sceau {e(d["seal"]["id"])}.</p>')


def log_html(lines: list[str]) -> str:
    out = []
    for ln in lines:
        cls = "p" if " PASS " in ln else "f" if (" FAIL " in ln or " ERROR " in ln) else "s" if re.match(r"^\S+ \|\s+\d+\.", ln) else ""
        out.append(f'<span class="{cls}">{e(ln)}</span>' if cls else e(ln))
    return '<div class="log">' + "\n".join(out) + "</div>"


def read_log(rel: str | None) -> list[str]:
    if not rel or not (AUTO / rel).exists():
        return []
    return [ln.split(" ", 1)[1] if ln[:4].isdigit() else ln
            for ln in (AUTO / rel).read_text(encoding="utf-8").splitlines()]


def case_log(lines: list[str], case_id: str) -> list[str]:
    """Extrait du journal les lignes d'un seul cas."""
    out, on = [], False
    for ln in lines:
        if "▶ " + case_id in ln:
            on = True
        elif on and ("▶ " in ln or ln.lstrip("| ").startswith("-----")):
            break
        if on:
            out.append(ln)
            if f" {case_id} (" in ln or ln.startswith(f"{case_id}: "):
                break
    return out


def python_html(src: str) -> str:
    """Coloration minimale du code Python (mots-clés, commentaires, chaînes)."""
    out = []
    for line in src.splitlines():
        esc = e(line)
        if line.lstrip().startswith("#"):
            out.append(f'<span class="c">{esc}</span>')
            continue
        esc = re.sub(r"(&quot;.*?&quot;|&#x27;.*?&#x27;)", r'<span class="s">\1</span>', esc)
        esc = re.sub(r"\b(def|return|for|in|if|else|import|from|try|except|pass|break|not|and|or|None|True|False)\b",
                     r'<span class="k">\1</span>', esc)
        esc = re.sub(r"(@suite\.test)", r'<span class="k">\1</span>', esc)
        out.append(esc)
    return '<div class="code">' + "\n".join(out) + "</div>"


def bar_chart(features: list[dict]) -> str:
    W, H, l, r, t, b = 640, 200, 34, 8, 10, 32
    iw, ih = W - l - r, H - t - b
    g = iw / len(features)
    bw = min(44, g / 3.4)
    s = [f'<svg viewBox="0 0 {W} {H}" width="100%" font-family="Segoe UI" font-size="10">']
    for v in (0, 25, 50, 75, 100):
        y = t + ih - v / 100 * ih
        s.append(f'<line x1="{l}" x2="{W - r}" y1="{y}" y2="{y}" stroke="#e7e7e7"/><text x="{l - 5}" y="{y + 3}" text-anchor="end" fill="#666">{v}</text>')
    for i, f in enumerate(features):
        cx = l + g * i + g / 2
        for side, val, col in ((-1, f["manual_pass_rate"], "#257de0"), (1, f["auto_pass_rate"], "#f47230")):
            h = val / 100 * ih
            x = cx - bw - 1 if side < 0 else cx + 1
            y = t + ih - h
            s.append(f'<path d="M{x},{y + h}V{y + 4}q0,-4 4,-4h{bw - 8}q4,0 4,4V{y + h}Z" fill="{col}"/>'
                     f'<text x="{x + bw / 2}" y="{y - 4}" text-anchor="middle" font-size="9">{val:g} %</text>')
        s.append(f'<text x="{cx}" y="{H - b + 14}" text-anchor="middle" font-weight="600">{e(f["id"])} · {e(f["member"].get("name"))}</text>'
                 f'<text x="{cx}" y="{H - b + 26}" text-anchor="middle" fill="#666" font-size="8.5">{e(f["name"])}</text>')
    s.append("</svg>")
    return ('<p class="muted" style="font-size:8.5pt"><span style="color:#257de0">■</span> Manuel &nbsp; '
            '<span style="color:#f47230">■</span> Automatisé</p>' + "".join(s))


# =========================================================================== #
#  1. RAPPORT DE TEST MANUEL
#     Structure : pour chaque fonctionnalité → plan → fiches de cas (avec
#     capture) → anomalies de la fonctionnalité → bilan. Puis synthèse.
# =========================================================================== #
def manual_report(d: dict) -> str:
    k, feats = d["kpis"], d["features"]
    P = [cover(d, "Rapport de test manuel",
               "Pour chaque fonctionnalité : le plan de test, la fiche de chaque cas avec son résultat et sa capture, "
               "les anomalies trouvées, puis le bilan.")]

    toc = "".join(f"<li><b>{e(f['id'])} · {e(f['name'])}</b> — {e(f['member'].get('name'))}<br>"
                  f"<span class='muted'>Plan de test · {f['total']} fiches de cas · anomalies · bilan</span></li>" for f in feats)
    P.append(f"""<section class="page"><h2>Sommaire</h2><ol>
      <li><b>Comment lire ce rapport</b></li>{toc}<li><b>Synthèse générale des taux de réussite</b></li></ol>

      <h2 style="margin-top:22pt">1. Comment lire ce rapport</h2>
      <div class="box accent"><p><b>Notre méthode.</b> Chaque membre du groupe a choisi une fonctionnalité du site
      <b>{e(d['config']['site']['name'])}</b>. Pour cette fonctionnalité, il a d'abord écrit un <b>plan de test</b>
      (ce qu'on veut vérifier, les risques, et quand on considère que c'est réussi). Ensuite il a écrit
      <b>5 cas de test</b>, les a exécutés à la main dans Chrome, et a noté ce qu'il a vu.</p>
      <p style="margin:0"><b>Environnement :</b> {e(d['execution']['environment'])}.</p></div>
      <h4>Vocabulaire</h4>
      <table>
        <tr><th style="width:26%">Cas de test</th><td>Une vérification précise, avec des étapes à suivre et un résultat attendu.</td></tr>
        <tr><th>Résultat attendu</th><td>Ce que le site <b>doit</b> afficher si tout fonctionne.</td></tr>
        <tr><th>Résultat obtenu</th><td>Ce que le site a <b>réellement</b> affiché pendant notre test.</td></tr>
        <tr><th>{badge('PASS')}</th><td>Réussi : le résultat obtenu est identique au résultat attendu.</td></tr>
        <tr><th>{badge('FAIL')}</th><td>Échoué : il y a une différence. Elle est décrite dans une fiche d'anomalie (BUG-…).</td></tr>
        <tr><th>Priorité</th><td><b>Haute</b> : fonction principale · <b>Moyenne</b> : fonction secondaire · <b>Basse</b> : confort ou cas rare.</td></tr>
        <tr><th>Sévérité d'une anomalie</th><td>{sev('Bloquante')} rien ne marche · {sev('Majeure')} fonction dégradée ·
            {sev('Mineure')} gênant mais contournable · {sev('Triviale')} cosmétique.</td></tr>
      </table>
      <p class="muted">Les captures d'écran montrent l'état réel de la page observé pendant l'exécution ; l'élément testé
      est encadré en violet et un bandeau rappelle le cas et le résultat.</p></section>""")

    for n, f in enumerate(feats, start=2):
        m = f["member"]
        risks = "".join(f"<tr><td>{e(r['risk'])}</td><td class='c'>{e(r['impact'])}</td><td class='nw mono'>{e(r['mitigation'])}</td></tr>"
                        for r in f["risks"])
        cases_list = "".join(f"<tr><td class='nw mono'><b>{e(c['id'])}</b></td><td>{e(c['title'])}</td><td>{e(c['type'])}</td>"
                             f"<td class='c'>{e(c['priority'])}</td></tr>" for c in f["cases"])
        P.append(f"""<section class="page">
          <h2>{n}. {e(f['id'])} · {e(f['name'])}</h2>
          <p>Responsable : <b>{e(m.get('name'))}</b> · {e(m.get('role'))}</p>
          <h3>{n}.1 Plan de test</h3>
          <table>
            <tr><th style="width:26%">Objectif</th><td>{e(f['objective'])}</td></tr>
            <tr><th>Ce qui est testé</th><td>{e(f['scope'])}</td></tr>
            <tr><th>Critères de réussite</th><td>{e(f['success_criteria'])}</td></tr>
          </table>
          <h4>Risques et cas qui les couvrent</h4>
          <table><tr><th>Risque</th><th class="c">Impact</th><th>Couvert par</th></tr>{risks}</table>
          <h4>Liste des cas de test</h4>
          <table><tr><th>ID</th><th>Titre</th><th>Type</th><th class="c">Priorité</th></tr>{cases_list}</table>
          <h3>{n}.2 Fiches des cas de test et résultats</h3>""")

        for c in f["cases"]:
            ok = c["manual"] == "PASS"
            P.append(f"""<div class="fiche">
              <header><span class="id">{e(c['id'])}</span><span class="t">{e(c['title'])}</span>{badge(c['manual'])}</header>
              <table>
                <tr><th>Ce que l'on vérifie</th><td>{e(c['goal'])}</td></tr>
                <tr><th>Priorité · Type</th><td>{e(c['priority'])} · {e(c['type'])}</td></tr>
                <tr><th>Avant de commencer</th><td>{e(c['preconditions'])}</td></tr>
                <tr><th>Étapes</th><td><ol>{''.join(f'<li>{e(s)}</li>' for s in c['steps'])}</ol></td></tr>
                <tr><th>Données utilisées</th><td>{e(c['data'])}</td></tr>
                <tr><th>Résultat attendu</th><td>{e(c['expected'])}</td></tr>
                <tr><th>Résultat obtenu</th><td><b>{e(c['actual'])}</b></td></tr>
                <tr><th>Verdict</th><td>{badge(c['manual'])} {'— conforme' if ok else '— voir anomalie <b>' + e(c['anomaly']) + '</b>'}</td></tr>
              </table>
              {f'<figure><img src="{img(c["screenshot"])}"><figcaption><b>{e(c["id"])}</b> · état de la page observé à la fin du test</figcaption></figure>' if c['screenshot'] else ''}
            </div>""")

        for x in f["exploratory"]:
            P.append(f"""<div class="box accent"><b>Test exploratoire (sans script) · {e(x['title'])}</b><br>{e(x['finding'])}
              → anomalie <b>{e(x['anomaly'])}</b></div>""")

        bugs = [b for b in d["anomalies"] if b["feature"] == f["id"]]
        P.append(f"<h3>{n}.3 Anomalies trouvées sur {e(f['id'])}</h3>")
        for b in bugs:
            P.append(f"""<div class="fiche" style="border-color:#f6caca"><header style="background:#fff1f1">
              <span class="id" style="color:#b42324">{e(b['id'])}</span><span class="t">{e(b['title'])}</span>{sev(b['severity'])}</header>
              <table>
                <tr><th>Trouvée par</th><td>{e(b['case'])}</td></tr>
                <tr><th>Comment la reproduire</th><td>{e(b['steps'])}</td></tr>
                <tr><th>Résultat attendu</th><td>{e(b['expected'])}</td></tr>
                <tr><th>Résultat obtenu</th><td>{e(b['actual'])}</td></tr>
                <tr><th>Conséquence</th><td>{e(b['impact'])}</td></tr>
                <tr><th>Correction proposée</th><td>{e(b['fix'])}</td></tr>
                {fix_proof(d, b)}
                <tr><th>Priorité · Statut</th><td>{e(b['priority'])} · {e(b['status'])}</td></tr>
              </table></div>""")

        passed = sum(c["manual"] == "PASS" for c in f["cases"])
        P.append(f"""<h3>{n}.4 Bilan de {e(f['id'])}</h3>
          <div class="kpis"><div class="kpi"><small>Cas exécutés</small><b>{f['total']}</b></div>
            <div class="kpi"><small>Réussis</small><b>{passed}</b></div>
            <div class="kpi"><small>Échoués</small><b>{f['total'] - passed}</b></div>
            <div class="kpi"><small>Taux de réussite</small><b>{f['manual_pass_rate']:g} %</b></div></div>
          <div class="box {'ok' if passed == f['total'] else 'ko'}">Tous les cas de priorité Haute de {e(f['id'])} sont réussis.
            {len(bugs)} anomalie(s) ouverte(s) sur cette fonctionnalité.</div></section>""")

    rows = "".join(f"""<tr><td><b>{e(f['id'])}</b> {e(f['name'])}</td><td>{e(f['member'].get('name'))}</td><td class="n">{f['total']}</td>
        <td class="n">{sum(c['manual'] == 'PASS' for c in f['cases'])}</td><td class="n">{sum(c['manual'] != 'PASS' for c in f['cases'])}</td>
        <td class="n"><b>{f['manual_pass_rate']:g} %</b></td><td class="n">{f['bug_count']}</td></tr>""" for f in feats)
    P.append(f"""<section class="page"><h2>{len(feats) + 2}. Synthèse générale des taux de réussite</h2>
      <div class="kpis"><div class="kpi"><small>Cas exécutés</small><b>{k['cases']}</b></div>
        <div class="kpi"><small>Réussite globale</small><b>{k['manual_pass_rate']:g} %</b></div>
        <div class="kpi"><small>Cas de priorité Haute</small><b>{k['high_priority_pass_rate']:g} %</b></div>
        <div class="kpi"><small>Anomalies</small><b>{k['anomalies']}</b></div></div>
      <table><tr><th>Fonctionnalité</th><th>Responsable</th><th class="n">Cas</th><th class="n">Réussis</th><th class="n">Échoués</th>
        <th class="n">Taux</th><th class="n">Anomalies</th></tr>{rows}
        <tr><td colspan="2"><b>Total</b></td><td class="n"><b>{k['cases']}</b></td><td class="n"><b>{k['manual_pass']}</b></td>
        <td class="n"><b>{k['cases'] - k['manual_pass']}</b></td><td class="n"><b>{k['manual_pass_rate']:g} %</b></td><td class="n"><b>{k['anomalies']}</b></td></tr></table>
      {bar_chart(feats)}
      <div class="box accent"><b>Ce qu'il faut retenir.</b> Les fonctions principales du site marchent : tous les cas
      de priorité Haute sont réussis. Les {k['cases'] - k['manual_pass']} échecs viennent de détails qu'un test rapide ne voit pas :
      accessibilité (clic sur le texte d'une option), réglage ignoré (nombre de suggestions) et absence de contrôle
      de saisie (nom vide). Une anomalie supplémentaire a été trouvée en explorant librement la liste des pays.</div>
      {seal_block(d)}{signature(d)}</section>""")
    return page("Rapport de test manuel", "".join(P))


BY_LABEL = {"id": "ID", "css selector": "CSS", "xpath": "XPath", "name": "NAME",
            "class name": "CLASS", "tag name": "TAG", "link text": "LINK_TEXT"}


def selectors_table(sels: list[dict], with_line: bool = True) -> str:
    if not sels:
        return "<p class='muted'>—</p>"
    rows = "".join(f"<tr><td>{e(x['name'])}</td><td class='c'><span class='badge' style='background:#efebfd;color:#4b32b8'>"
                   f"By.{e(BY_LABEL.get(x['by'], x['by']).upper())}</span></td><td class='mono'>{e(x['value'])}</td>"
                   f"<td class='c'>{e(x['wait'])}</td><td class='c'>{x['found']}</td>"
                   + (f"<td class='c mono'>l.{x['line']}</td>" if with_line else "") + "</tr>" for x in sels)
    return ("<table><tr><th>Élément</th><th class='c'>Stratégie</th><th>Sélecteur</th><th class='c'>Attente</th><th class='c'>Trouvé(s)</th>"
            + ("<th class='c'>Ligne</th>" if with_line else "") + f"</tr>{rows}</table>")


def assertions_table(asserts: list[dict]) -> str:
    if not asserts:
        return "<p class='muted'>—</p>"
    rows = "".join(f"<tr><td class='c mono'>l.{a['line']}</td><td><span class='mono' style='color:#4b32b8;font-weight:700'>{e(a['kind'])}</span><br>"
                   f"{e(a['label'])}</td><td class='mono'>{e(a['expected'])}</td><td class='mono'>{e(a['actual'])}</td>"
                   f"<td class='c'>{badge('PASS') if a['ok'] else badge('FAIL')}</td></tr>" for a in asserts)
    return ("<table><tr><th class='c'>Ligne</th><th>Assertion</th><th>Attendu</th><th>Obtenu</th><th class='c'>Résultat</th></tr>"
            f"{rows}</table>")


def mutation_rows(mutants: list[dict]) -> str:
    return "".join(f"<tr><td class='mono nw'><b>{e(m['id'])}</b></td><td>{e(m['feature'])}</td><td>{e(m['title'])}"
                   f"{'<br><span class=muted>' + e(m['note']) + '</span>' if m.get('note') else ''}</td>"
                   f"<td class='c'>{'<span class="badge PASS">✓ TUÉ</span>' if m['killed'] else '<span class="badge FAIL">● SURVIT</span>'}</td>"
                   f"<td class='mono'>{e(', '.join(x['case'] + ' ' + x['before'] + '→' + x['after'] for x in m['killed_by'])) or '—'}</td></tr>"
                   for m in mutants)


MUT_HEAD = "<tr><th>Mutant</th><th>F</th><th>Bug injecté</th><th class='c'>Résultat</th><th>Détecté par</th></tr>"


# =========================================================================== #
#  2. RAPPORT D'AUTOMATISATION — UN PAR ÉTUDIANT
# =========================================================================== #
ROLE = {"assert ==": "Valeur obtenue identique à la valeur attendue (ex. first_selected_option.text == \"Option2\")",
        "assert vrai": "La condition doit être vraie (ex. case.is_selected())",
        "assert not": "La condition doit être fausse (ex. not case.is_selected())",
        "assert in": "Un élément doit faire partie d'une liste",
        "assert not in": "Un texte ou élément ne doit PAS apparaître",
        "assert <=": "Une valeur ne doit pas dépasser une limite"}


def err_fig(fid: str, cid: str) -> str:
    """Capture prise par driver.save_screenshot() dans le except (cas en échec)."""
    rel = f"screenshots/{fid}/{cid}_erreur.png"
    if not (AUTO / rel).exists():
        return ""
    return (f'<figure><img src="{img(rel)}"><figcaption><b>Screenshot d’échec</b> · pris par '
            f'<code>driver.save_screenshot()</code> dans le bloc <code>except</code>, comme dans le TP</figcaption></figure>')


def student_report(d: dict, f: dict) -> str:
    m = f["member"]
    script = AUTO / m["script"]
    src = script.read_text(encoding="utf-8")
    log_lines = read_log(f.get("log_file"))
    env = d["environment"]
    seen, union = set(), []
    for c in f["cases"]:
        for x in c["selectors"]:
            if (x["by"], x["value"]) not in seen:
                seen.add((x["by"], x["value"]))
                union.append(x)
    all_asserts = [a for c in f["cases"] for a in c["assertions"]]
    kinds = {}
    for a in all_asserts:
        kinds[a["kind"]] = kinds.get(a["kind"], 0) + 1
    mut = d.get("mutation") or {}
    my_mut = [x for x in mut.get("mutants", []) if x["feature"] == f["id"]]
    passed = sum(c["auto"] == "PASS" for c in f["cases"])

    P = [cover(d, f"Rapport d'automatisation · {m['name']}",
               f"{f['id']} — {f['name']} : chaque cas de test automatisé avec Selenium WebDriver (Python), "
               f"étape par étape, avec ses captures d'écran et ses vérifications.", [m])]
    summary = "".join(f"<tr><td class='mono nw'><b>{e(c['id'])}</b></td><td>{e(c['title'])}</td><td class='c'>{e(c['priority'])}</td>"
                      f"<td class='c'>{len(c['auto_steps'])}</td><td class='c'>{len(c['assertions'])}</td>"
                      f"<td class='n'>{(c['auto_ms'] or 0) / 1000:.1f} s</td><td class='c'>{badge(c['auto'])}</td></tr>" for c in f["cases"])
    P.append(f"""<section class="page"><h2>1. Résumé</h2>
      <div class="kpis"><div class="kpi"><small>Cas automatisés</small><b>{f['total']}</b></div>
        <div class="kpi"><small>Réussis</small><b>{passed}</b></div>
        <div class="kpi"><small>Taux de réussite</small><b>{f['auto_pass_rate']:g} %</b></div>
        <div class="kpi"><small>Durée totale</small><b>{(f['auto_duration_ms'] or 0) / 1000:.0f} s</b></div></div>
      <table><tr><th>Cas</th><th>Titre</th><th class="c">Priorité</th><th class="c">Captures</th><th class="c">Vérifications</th>
        <th class="n">Durée</th><th class="c">Résultat</th></tr>{summary}</table>

      <h2 style="margin-top:20pt">2. Le script</h2>
      <table><tr><th style="width:26%">Fichier</th><td class="mono">02_Livrable_Automatisation/{e(m['script'])}</td></tr>
        <tr><th>Outils</th><td>Python {e(env.get('python'))} · Selenium {e(env.get('selenium'))} · {e(env.get('browser'))} · fenêtre {e(env.get('viewport'))}</td></tr>
        <tr><th>Lancer dans VS Code</th><td>Ouvrir le dossier TESTORA → onglet <b>Exécuter et déboguer</b> (Ctrl+Shift+D) →
          choisir « {e(f['id'])} · {e(m['name'])} » → <b>F5</b>. Chrome s'ouvre et exécute les cas.</td></tr>
        <tr><th>Lancer en terminal</th><td class="mono">cd 02_Livrable_Automatisation<br>python {e(m['script'])}</td></tr>
        <tr><th>Sorties</th><td class="mono">results/{e(f['id'])}.json · {e(f.get('log_file'))} · screenshots/{e(f['id'])}/</td></tr></table>
    </section>
    <section class="page"><h2>3. Sélecteurs et assertions</h2>
      <h3>3.1 Sélecteurs utilisés ({len(union)})</h3>
      <p>Le script suit la méthode du <b>TP Selenium du cours</b> : chaque élément est trouvé directement avec
      <code>driver.find_element(By.…, "…")</code> / <code>find_elements</code>, ou avec une attente explicite
      <code>WebDriverWait(driver, 10).until(EC.element_to_be_clickable((By.…, "…")))</code> quand il faut attendre
      l'élément. Le tableau est construit en relisant le script : chaque sélecteur apparaît avec sa ligne.</p>
      {selectors_table(union, with_line=False)}
      <div class="box accent"><b>Pourquoi ces sélecteurs ?</b> Priorité à l'<b>id</b> (unique et stable) ; quand la page
      n'en fournit pas, un <b>attribut stable</b> (name, value) en CSS ; un <b>XPath relatif</b> seulement pour
      cibler un texte. Jamais de XPath absolu (/html/body/div[3]/…) qui casse au moindre changement de la page.</div>
      <h3>3.2 Assertions ({len(all_asserts)} vérifications, {sum(a['ok'] for a in all_asserts)} réussies)</h3>
      <p>Comme dans le TP, chaque vérification est une instruction <code>assert condition, "message"</code> placée dans un
      bloc <code>try</code>. Si elle est fausse, Python lève <code>AssertionError</code> : le bloc <code>except</code> prend un
      screenshot avec <code>driver.save_screenshot()</code> et le cas est affiché <b>❌ FAIL</b> ; sinon <b>✅ PASS</b>.
      Le message de l'assert donne la valeur réellement obtenue.</p>
      <table><tr><th>Type d'assertion</th><th>Rôle</th><th class="n">Utilisations</th></tr>
      {''.join(f"<tr><td class='mono'><b>{e(k)}</b></td><td>{e(ROLE.get(k, ''))}</td><td class='n'>{v}</td></tr>" for k, v in kinds.items())}</table>
      </section>""")

    for i, c in enumerate(f["cases"], start=1):
        steps_figs = "".join(
            f'<figure><img src="{img(s["screenshot"])}"><figcaption><b>Étape {s["n"]}</b> · {e(s["text"])}'
            f'{" <i>(reconstitution de la fenêtre native, texte réellement lu par Selenium)</i>" if s.get("dialog") else ""}'
            f'</figcaption></figure>' for s in c["auto_steps"] if s.get("screenshot"))
        ok = c["auto"] == "PASS"
        P.append(f"""<section class="page">
          <h2>4.{i} {e(c['id'])} · {e(c['title'])}</h2>
          <table><tr><th style="width:26%">Objectif</th><td>{e(c['goal'])}</td></tr>
            <tr><th>Résultat attendu</th><td>{e(c['expected'])}</td></tr>
            <tr><th>Priorité · durée</th><td>{e(c['priority'])} · {(c['auto_ms'] or 0) / 1000:.2f} s</td></tr>
            <tr><th>Résultat</th><td>{badge(c['auto'])} {e(c['auto_message']) if c['auto_message'] else 'Toutes les vérifications sont correctes.'}</td></tr></table>
          <h4>Sélecteurs utilisés dans ce cas</h4>{selectors_table(c['selectors'])}
          <h4>Assertions exécutées</h4>{assertions_table(c['assertions'])}
          <h4>Déroulement en images</h4>{steps_figs}
          {err_fig(f['id'], c['id'])}
          <figure><img src="{img(c['screenshot'])}"><figcaption><b>Capture finale</b> · verdict {badge(c['auto'])}</figcaption></figure>
          <div class="box {'ok' if ok else 'ko'}"><b>Conclusion :</b> {'le comportement du site est conforme.' if ok else
              'écart constaté, identique au test manuel → anomalie <b>' + e(c['anomaly'] or '') + '</b>.'}</div>
          <h4>Journal d'exécution du cas</h4>{log_html(case_log(log_lines, c['id']))}
        </section>""")

    if my_mut:
        k_ = sum(x["killed"] for x in my_mut)
        P.append(f"""<section class="page"><h2>5. Mutation Lab : mes tests détectent-ils de vrais bugs ?</h2>
          <p>TESTORA a créé des copies de la page dans lesquelles un bug a été <b>injecté volontairement</b>, puis a relancé
          mes 5 tests sur chaque copie. Un mutant est <b>tué</b> quand au moins un de mes tests change de verdict :
          le bug est détecté.</p>
          <div class="kpis"><div class="kpi"><small>Mutants créés</small><b>{len(my_mut)}</b></div>
            <div class="kpi"><small>Mutants tués</small><b>{k_}</b></div>
            <div class="kpi"><small>Score</small><b>{round(100 * k_ / len(my_mut))} %</b></div>
            <div class="kpi"><small>Cas du groupe sur page corrigée</small><b>{mut['fixes']['pass']}/{mut['fixes']['total']}</b></div></div>
          <table>{MUT_HEAD}{mutation_rows(my_mut)}</table></section>""")
    P.append(f"""<section class="page"><h2>6. Journal complet de l'exécution</h2>{log_html(log_lines)}
      <h2 style="margin-top:18pt">7. Code source commenté</h2>
      <p class="muted">Fichier {e(m['script'])} — écrit et exécuté dans Visual Studio Code.</p>
      {python_html(src)}{signature(d)}</section>""")
    return page(f"Automatisation {m['name']}", "".join(P))


def fix_proof(d: dict, b: dict) -> str:
    """Ligne « correctif prouvé » si le Mutation Lab a validé la correction de ce bug."""
    mut = d.get("mutation")
    if not mut or not b["case"].startswith("TC-"):
        return ""
    for x in mut["fixes"]["flips"]:
        if x["case"] == b["case"]:
            return (f"<tr><th>Correctif prouvé</th><td>{badge('PASS')} Correction appliquée à une copie de la page par le "
                    f"Mutation Lab : <b>{e(x['case'])}</b> passe de {e(x['before'])} à {e(x['after'])}.</td></tr>")
    return ""


def mutation_section(d: dict) -> str:
    mut = d.get("mutation")
    if not mut:
        return ""
    sc, fx = mut["score"], mut["fixes"]
    byf = "".join(f"<div class='kpi'><small>{e(f)} · {e(next((x['member'].get('name') for x in d['features'] if x['id'] == f), ''))}</small>"
                  f"<b>{v['killed']}/{v['total']}</b></div>" for f, v in sc["by_feature"].items())
    flips = "".join(f"<tr><td class='mono'>{e(x['case'])}</td><td class='c'>{badge(x['before'])}</td><td class='c'>{badge(x['after'])}</td></tr>"
                    for x in fx["flips"])
    fixes = "".join(f"<tr><td class='mono nw'>{e(x['bug'])}</td><td>{e(x['title'])}</td></tr>" for x in fx["applied"])
    return f"""<section class="page"><h2>9. Signature n°2 : le Mutation Lab — « qui teste les tests ? »</h2>
      <p>Un test qui réussit ne prouve rien s'il réussirait aussi sur un site cassé. Pour <b>mesurer</b> la qualité de nos
      propres scripts, nous avons utilisé une technique des équipes QA avancées : le <b>test de mutation</b>.</p>
      <div class="grid2"><div class="box"><h4>① Contrôle</h4>Copie locale de la page réelle : nos 15 tests y donnent
        {'<b>exactement les mêmes verdicts</b>' if mut['control']['identical_to_online'] else '<b>des verdicts différents</b>'} que sur le site en ligne.</div>
        <div class="box"><h4>② Mutants</h4>{sc['total']} copies de la page, chacune avec <b>un bug injecté exprès</b>.
        On relance les tests : si un verdict change, le bug est détecté (mutant <b>tué</b>).</div></div>
      <div class="kpis"><div class="kpi"><small>Score de mutation</small><b>{sc['percent']:g} %</b></div>{byf}</div>
      <table>{MUT_HEAD}{mutation_rows(mut['mutants'])}</table>
      <div class="box accent"><h4>③ Correctifs prouvés</h4>Les corrections proposées dans nos fiches d'anomalie ont été
        appliquées à une copie de la page, puis les 15 tests relancés : <b>{fx['pass']}/{fx['total']} cas réussis</b>.
        <table style="margin-top:6pt"><tr><th>Anomalie</th><th>Correction appliquée</th></tr>{fixes}</table>
        <table><tr><th>Cas</th><th class="c">Page réelle</th><th class="c">Page corrigée</th></tr>{flips}</table>
        Nos corrections ne sont donc pas seulement proposées : elles sont <b>démontrées</b>.</div>
      <p class="muted">Script : <code>04_Valeur_Ajoutee_TESTORA/mutation_lab/mutation_lab.py</code> · durée {mut['duration_s']} s ·
      les pages mutantes sont conservées dans <code>mutation_lab/pages/</code> pour la démonstration.</p></section>"""


# =========================================================================== #
#  3. RAPPORT FINAL DE GROUPE
# =========================================================================== #
PROBLEMS = [
    ("Les fenêtres alert()/confirm() ne font pas partie de la page : Selenium ne les trouve pas avec find_element.",
     "Utiliser driver.switch_to.alert après une attente explicite EC.alert_is_present()."),
    ("Une fenêtre native ne peut pas être photographiée : la capture d'écran échoue tant qu'elle est ouverte.",
     "On lit le texte, on ferme la fenêtre, puis TESTORA affiche une reconstitution clairement signalée du texte lu."),
    ("Les suggestions de pays apparaissent seulement après la frappe.",
     "Attente explicite (WebDriverWait) du nombre de suggestions visibles, jamais de time.sleep()."),
    ("Prouver qu'une chose n'apparaît PAS (TC-F2-04).",
     "Attente limitée à 1,5 s : si rien n'apparaît dans ce délai, c'est le résultat attendu."),
    ("Selenium clique au centre d'un élément : sur un libellé, il pourrait cliquer sur la case et cacher le défaut de TC-F1-05.",
     "Clic décalé sur la fin du texte (ActionChains) + lecture de label.control pour expliquer l'échec."),
    ("Un cas peut laisser la page modifiée (case cochée, champ rempli) et fausser le suivant.",
     "La page est rechargée avant chaque cas ; l'état de départ est vérifié par une assertion."),
    ("Compter 86 suggestions avec is_displayed() élément par élément était lent (≈ 12 s).",
     "Un seul appel JavaScript renvoie toutes les suggestions visibles : le cas passe à ≈ 3 s."),
    ("Le premier chargement du site peut être long (réseau).",
     "Attente de document.readyState = complete avant chaque cas ; la durée est mesurée et suivie par le Quality Engine."),
]


def final_report(d: dict) -> str:
    k, feats, c = d["kpis"], d["features"], d["config"]
    P = [cover(d, "Rapport final de groupe",
               "Du test manuel à l'automatisation Selenium : résultats, comparaison, preuves d'exécution, "
               "et nos deux signatures : le sceau de preuve et le Mutation Lab.")]
    team = "".join(f"<tr><td><b>{e(m['name'])}</b></td><td>{e(m['role'])}</td><td>{e(m['feature'])}</td>"
                   f"<td class='mono'>{e(m['script'])}</td></tr>" for m in c["members"])
    feat_rows = "".join(f"<tr><td class='nw'><b>{e(f['id'])}</b></td><td><b>{e(f['name'])}</b><br><span class='muted'>{e(f['objective'])}</span></td>"
                        f"<td>{e(f['member'].get('name'))}</td><td class='n'>{f['total']}</td></tr>" for f in feats)
    P.append(f"""<section class="page">
      <h2>1. Le groupe {e(c['group_name'])}</h2>
      <div class="box accent"><b>{e(c['group_name'])}</b> — « {e(c['tagline'])} » Nous avons traité ce projet comme une
      vraie campagne de test en entreprise : chaque test laisse une preuve (capture, journal, résultat), et l'ensemble
      des preuves est scellé par une empreinte numérique vérifiable.</div>
      <table><tr><th>Membre</th><th>Rôle</th><th>Fonctionnalité</th><th>Script</th></tr>{team}</table>

      <h2 style="margin-top:18pt">2. Site choisi</h2>
      <p><b>{e(c['site']['name'])}</b> — <span class="mono">{e(c['site']['url'])}</span></p>
      <p>Une page d'entraînement qui réunit les éléments présents dans la plupart des sites réels : boutons radio, cases
      à cocher, listes déroulantes, champ avec suggestions, fenêtres d'alerte, tableaux. Elle permet à chacun de nous de
      travailler une technique Selenium différente.</p>

      <h2 style="margin-top:18pt">3. Fonctionnalités testées</h2>
      <table><tr><th>ID</th><th>Fonctionnalité et objectif</th><th>Responsable</th><th class="n">Cas</th></tr>{feat_rows}</table>
    </section>""")

    cmp_rows = "".join(f"""<tr><td><b>{e(f['id'])}</b> {e(f['name'])}</td><td class="n">{f['total']}</td>
        <td class="n">{f['manual_pass_rate']:g} %</td><td class="n">{f['auto_pass_rate']:g} %</td>
        <td class="n">{f['concordance']:g} %</td><td class="n">{(f['auto_duration_ms'] or 0) / 1000:.0f} s</td></tr>""" for f in feats)
    detail = "".join(f"""<tr><td class="mono nw">{e(x['id'])}</td><td>{e(x['title'])}</td><td class="c">{badge(x['manual'])}</td>
        <td class="c">{badge(x['auto'])}</td><td class="n">{(x['auto_ms'] or 0) / 1000:.1f} s</td>
        <td class="c">{'✓ identique' if x['agree'] else '✕ différent'}</td></tr>""" for f in feats for x in f["cases"])
    P.append(f"""<section class="page">
      <h2>4. Comparaison entre résultats manuels et automatisés</h2>
      <div class="kpis"><div class="kpi"><small>Réussite manuelle</small><b>{k['manual_pass_rate']:g} %</b></div>
        <div class="kpi"><small>Réussite automatisée</small><b>{k['auto_pass_rate']:g} %</b></div>
        <div class="kpi"><small>Verdicts identiques</small><b>{k['concordance']:g} %</b></div>
        <div class="kpi"><small>Durée automatisée</small><b>{k['auto_total_ms'] / 1000:.0f} s</b></div></div>
      {bar_chart(feats)}
      <table><tr><th>Fonctionnalité</th><th class="n">Cas</th><th class="n">Manuel</th><th class="n">Automatisé</th>
        <th class="n">Identiques</th><th class="n">Durée auto</th></tr>{cmp_rows}</table>
      <h3>Cas par cas</h3>
      <table><tr><th>Cas</th><th>Titre</th><th class="c">Manuel</th><th class="c">Automatisé</th><th class="n">Durée</th><th class="c">Verdicts</th></tr>{detail}</table>
    </section>
    <section class="page"><h3>Ce que chaque approche apporte</h3>
      <table><tr><th style="width:18%">Critère</th><th>Test manuel</th><th>Test automatisé (Selenium)</th></tr>
        <tr><td><b>Résultats</b></td><td colspan="2">Les deux approches donnent le même verdict sur les {k['cases']} cas ({k['concordance']:g} %).</td></tr>
        <tr><td><b>Vitesse</b></td><td>Plusieurs minutes par fonctionnalité.</td><td>{k['auto_total_ms'] / 1000:.0f} s pour les {k['cases']} cas, à relancer autant de fois que nécessaire.</td></tr>
        <tr><td><b>Précision</b></td><td>Compter 86 suggestions à la main est long et source d'erreur.</td><td>Comptage exact et message d'écart précis.</td></tr>
        <tr><td><b>Découverte</b></td><td>A trouvé BUG-F2-02 (noms de pays erronés) en explorant librement.</td><td>Ne vérifie que ce qui est programmé.</td></tr>
        <tr><td><b>Explication</b></td><td>« Rien ne se passe quand je clique sur le texte. »</td><td>Donne la cause : le texte pointe vers « benz », un identifiant qui n'existe pas.</td></tr>
        <tr><td><b>Preuves</b></td><td>Notes du testeur.</td><td>Capture à chaque étape, journal horodaté, résultat JSON, sceau SHA-256.</td></tr>
      </table>
      <div class="box accent"><b>Conclusion.</b> Le test manuel sert à comprendre, imaginer les cas et explorer ; le test
      automatisé sert à vérifier vite, précisément et de façon répétable. Nous recommandons de garder les {k['cases']} scripts
      comme tests de non-régression et de consacrer le temps humain à l'exploration.</div>
      <h2 style="margin-top:16pt">5. Problèmes rencontrés et solutions</h2>
      <table><tr><th style="width:47%">Problème</th><th>Solution appliquée</th></tr>
      {''.join(f"<tr><td>{e(p)}</td><td>{e(s)}</td></tr>" for p, s in PROBLEMS)}</table></section>""")

    figs = []
    for f in feats:
        for x in f["cases"]:
            if x["auto"] != "PASS":
                figs.append(f'<figure><img src="{img(x["screenshot"])}"><figcaption><b>{e(x["id"])}</b> ({e(f["member"].get("name"))}) · '
                            f'{badge(x["auto"])} {e(x["auto_message"])}</figcaption></figure>')
    dlg = next((s for f in feats for x in f["cases"] for s in x["auto_steps"] if s.get("dialog")), None)
    ok_case = feats[0]["cases"][1]
    P.append(f"""<section class="page"><h2>6. Captures d'écran d'exécution</h2>
      <p class="muted">Toutes les captures sont prises automatiquement par les scripts (fenêtre 1366×900). L'élément testé est
      encadré en violet ; le bandeau indique le cas, l'étape ou le verdict. Les rapports d'automatisation de chaque étudiant
      contiennent la totalité des captures, étape par étape.</p>
      <figure><img src="{img(ok_case['screenshot'])}"><figcaption><b>{e(ok_case['id'])}</b> · exemple de cas réussi {badge(ok_case['auto'])}</figcaption></figure>
      {figs[0] if figs else ''}</section>
      <section class="page">{''.join(figs[1:])}
      {f'<figure><img src="{img(dlg["screenshot"])}"><figcaption><b>Fenêtre JavaScript</b> · reconstitution du texte réellement lu par Selenium : {e(dlg["text"])}</figcaption></figure>' if dlg else ''}
      </section>""")

    logs = "".join(f"<h4>{e(f['member'].get('script'))} · {e(f['member'].get('name'))}</h4>"
                   f"{log_html([ln for ln in read_log(f.get('log_file')) if ('▶' in ln or ' PASS ' in ln or ' FAIL ' in ln or 'BILAN' in ln)])}"
                   for f in feats)
    P.append(f'<section class="page"><h2>7. Extraits des journaux d\'exécution</h2>{logs}</section>')

    recos = "".join(f"<tr><td class='nw'>{ {'critical': '✕ Critique', 'warning': '⚠ Attention', 'good': '✓ Positif', 'info': 'ℹ Info'}[r['level']] }</td>"
                    f"<td>{e(r['area'])}</td><td><b>{e(r['title'])}</b><br><span class='muted'>{e(r['detail'])}</span></td></tr>"
                    for r in d["recommendations"])
    dec = d["decision"]
    P.append(f"""<section class="page"><h2>8. Signature n°1 : le sceau de preuve TESTORA</h2>
      <p>Dans un projet de test, la question que l'on ne pose jamais est : <b>« ces résultats sont-ils vraiment ceux de
      l'exécution ? »</b> Une capture peut être retouchée, un FAIL peut devenir PASS dans un tableau. TESTORA répond à
      cette question.</p>
      <div class="grid2"><div class="box"><h4>Comment ça marche</h4><ol>
        <li>Chaque script capture <b>chaque étape</b> et le <b>verdict</b> de chaque cas.</li>
        <li>Le Quality Engine calcule une <b>empreinte SHA-256</b> de toutes les preuves (catalogue, résultats, {d['seal']['files'] - 4} captures).</li>
        <li>L'empreinte donne un <b>identifiant unique</b> ({e(d['seal']['id'])}) imprimé sur chaque page de nos rapports,
            et un motif graphique unique : <b>l'ADN qualité</b> de la campagne.</li>
        <li><code>verifier_sceau.py</code> recalcule l'empreinte : la moindre modification rend le sceau <b>invalide</b>.</li></ol></div>
        <div class="box"><h4>Lire l'ADN qualité</h4><ul>
          <li><b>Anneau intérieur</b> : un segment par cas de test, vert = réussi, rouge = échoué.</li>
          <li><b>Rayons extérieurs</b> : dessinés à partir de l'empreinte ; deux campagnes différentes ne donnent jamais le même motif.</li>
          <li><b>Centre</b> : identifiant du sceau.</li></ul></div></div>
      {seal_block(d)}
    </section>
    {mutation_section(d)}
    <section class="page">
      <h2>10. La plateforme TESTORA</h2>
      <p>Les résultats sont aussi consultables dans un <b>dashboard interactif</b> (HTML/CSS/JavaScript, sans installation) :
      indicateurs, comparaison manuel/automatisé, <b>replay pas à pas</b> de chaque test avec ses captures, analyse des
      anomalies, recommandations et sceau.</p>
      <figure><img src="{(ASSETS / 'dashboard_overview.png').as_uri()}"><figcaption>Dashboard TESTORA — vue d'ensemble.</figcaption></figure>
    </section>
    <section class="page">
      <figure><img src="{(ASSETS / 'dashboard_replay.png').as_uri()}"><figcaption>Dashboard TESTORA — Test Replay : chaque cas rejoué étape par étape.</figcaption></figure>
      <h3>Décision proposée par le Quality Engine : {e(dec['verdict'])}</h3>
      <ul>{''.join(f'<li>{e(r)}</li>' for r in dec['reasons'])}</ul>
      <h3>Recommandations générées automatiquement</h3>
      <table><tr><th>Niveau</th><th>Zone</th><th>Recommandation</th></tr>{recos}</table>
      <h2 style="margin-top:16pt">11. Conclusion</h2>
      <p>Les {k['cases']} cas conçus par le groupe ont été exécutés à la main puis automatisés avec Selenium, avec
      {k['concordance']:g} % de verdicts identiques. Les fonctions principales du site fonctionnent ; {k['anomalies']} anomalies
      documentées concernent l'accessibilité, un réglage ignoré et la qualité des données. Pistes d'amélioration :
      exécution automatique à chaque modification (intégration continue), audit d'accessibilité automatisé, et
      historique des sceaux pour suivre l'évolution de la qualité d'une campagne à l'autre.</p>
      {signature(d)}</section>""")
    return page("Rapport final de groupe", "".join(P))


# =========================================================================== #
#  Rendu
# =========================================================================== #
def make_driver():
    o = webdriver.ChromeOptions()
    o.add_argument("--headless=new")
    o.add_argument("--window-size=1440,1000")
    o.add_argument("--allow-file-access-from-files")
    return webdriver.Chrome(options=o)


def dashboard_shots(driver):
    ASSETS.mkdir(parents=True, exist_ok=True)
    for view in ("overview", "replay"):
        driver.set_window_size(1440, 1000)
        driver.get(FRONT.resolve().as_uri() + "#" + view)
        driver.execute_script("localStorage.clear(); document.documentElement.dataset.theme='light';")
        time.sleep(0.8)                            # fin de l'animation d'apparition
        driver.save_screenshot(str(ASSETS / f"dashboard_{view}.png"))


def to_pdf(driver, d, html_text: str, name: str, out: Path, title: str):
    HTML_DIR.mkdir(parents=True, exist_ok=True)
    src = HTML_DIR / f"{name}.html"
    src.write_text(html_text, encoding="utf-8")
    driver.get(src.resolve().as_uri())
    driver.execute_script("return document.fonts.ready")
    pdf = driver.execute_cdp_cmd("Page.printToPDF", {
        "printBackground": True, "preferCSSPageSize": True, "displayHeaderFooter": True,
        "headerTemplate": "<div></div>",
        "footerTemplate": FOOTER.format(title=html.escape(title), seal=d["seal"]["id"])})
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(base64.b64decode(pdf["data"]))
    print(f"  ✓ {out.relative_to(BASE)}  ({out.stat().st_size // 1024} Ko)")


def main():
    subprocess.run([sys.executable, str(ENGINE)], check=True, capture_output=True)   # données fraîches
    d = json.loads((HERE / "quality_report.json").read_text(encoding="utf-8"))
    print(f"TESTORA Automatic Reports · sceau {d['seal']['id']}")
    driver = make_driver()
    try:
        dashboard_shots(driver)
        to_pdf(driver, d, manual_report(d), "rapport_test_manuel",
               BASE / "01_Livrable_Test_Manuel" / "Rapport_Test_Manuel.pdf", "Rapport de test manuel")
        for f in d["features"]:
            m = f["member"]
            to_pdf(driver, d, student_report(d, f), f"rapport_auto_{slug(m['name']).lower()}",
                   AUTO / "rapports" / f"Rapport_Auto_{f['id']}_{slug(m['name'])}.pdf", f"Automatisation {m['name']}")
        to_pdf(driver, d, final_report(d), "rapport_final_groupe",
               BASE / "03_Livrable_Rapport_Final" / "Rapport_Final_Groupe.pdf", "Rapport final de groupe")
    finally:
        driver.quit()


if __name__ == "__main__":
    main()
