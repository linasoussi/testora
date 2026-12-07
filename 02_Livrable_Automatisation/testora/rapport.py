"""
TESTORA · rapport.py — le « carnet de bord » des scripts
========================================================
Les scripts des étudiants sont écrits comme dans le TP Selenium du cours :
    driver = webdriver.Chrome()
    driver.find_element(By.ID, "...")
    assert ... , "message"
    print("TC-01: ✅ PASS")   /   driver.save_screenshot(...) dans le except
    time.sleep(2) ; driver.quit()

Ce module ne fait AUCUN test et ne trouve AUCUN élément. Il garde seulement
une trace de ce que le script fait, pour produire les rapports :

  rapport.debut(id, titre, priorité)  → début d'un cas (chrono + journal)
  rapport.capture(texte, element)     → capture d'écran annotée d'une étape
  rapport.alerte(type, texte, choix)  → preuve visuelle d'une boîte alert/confirm
  rapport.reussi()                    → affiche « ✅ PASS »
  rapport.echoue(erreur)              → affiche « ❌ FAIL » + raison
  rapport.synthese()                  → tableau de synthèse + results/Fx.json

Pour le rapport, il relit le script lui-même (module ast) : chaque `assert`
et chaque sélecteur `By.…` écrit entre debut() et reussi() est listé avec
son numéro de ligne, et marqué ✓ / ✕ selon ce qui s'est réellement exécuté.
"""

from __future__ import annotations

import ast
import html
import json
import os
import platform
import re
import sys
import time
from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path

import selenium

if hasattr(sys.stdout, "reconfigure"):          # ✅ ❌ et accents dans la console Windows
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent.parent   # 02_Livrable_Automatisation/
# TESTORA_OUT  : dossier de sortie (Mutation Lab : ne pas écraser les résultats officiels)
# TESTORA_FAST : 1 = pas de captures d'étape (exécutions massives du Mutation Lab)
OUT = Path(os.environ.get("TESTORA_OUT", ROOT))
FAST = os.environ.get("TESTORA_FAST") == "1"

BY_FIELDS = {"ID": "id", "CSS_SELECTOR": "css selector", "XPATH": "xpath", "NAME": "name",
             "CLASS_NAME": "class name", "TAG_NAME": "tag name", "LINK_TEXT": "link text",
             "PARTIAL_LINK_TEXT": "partial link text"}
FINDERS = {"find_element", "find_elements", "element_to_be_clickable", "presence_of_element_located",
           "visibility_of_element_located", "presence_of_all_elements_located",
           "visibility_of_all_elements_located", "text_to_be_present_in_element"}


@dataclass
class CaseResult:
    id: str
    title: str
    priority: str
    status: str = "NOT_RUN"                      # PASS | FAIL | ERROR
    duration_ms: int = 0
    message: str = ""
    steps: list[dict] = field(default_factory=list)
    assertions: list[dict] = field(default_factory=list)
    selectors: list[dict] = field(default_factory=list)
    final_screenshot: str | None = None


# --------------------------------------------------------------------------- #
#  Annotation des captures (cadre violet + carte de légende)
# --------------------------------------------------------------------------- #
_JS_ANNOTATE = r"""
const [el, tag, text, color] = arguments;
if (!document.getElementById('testora-style')) {
  const s = document.createElement('style'); s.id = 'testora-style';
  s.textContent = `.testora-hl{outline:3px solid #6a4ce2!important;outline-offset:4px!important;border-radius:4px}
  #testora-card{position:fixed;right:18px;bottom:18px;z-index:2147483647;max-width:460px;font:14px/1.45 Segoe UI,Arial,sans-serif;
  background:#0f1424;color:#fff;border-radius:12px;padding:12px 16px;box-shadow:0 10px 30px #0006;border-left:6px solid var(--c)}
  #testora-card b{display:block;font-size:11px;letter-spacing:.12em;color:#b6a9f5;margin-bottom:2px}`;
  document.head.appendChild(s);
}
document.querySelectorAll('.testora-hl').forEach(e => e.classList.remove('testora-hl'));
if (el) { el.scrollIntoView({block:'center'}); el.classList.add('testora-hl'); }
let card = document.getElementById('testora-card');
if (!card) { card = document.createElement('div'); card.id = 'testora-card'; document.body.appendChild(card); }
card.style.setProperty('--c', color);
card.innerHTML = '<b>' + tag + '</b>' + text;
"""

_JS_DIALOG = r"""
const [kind, text, choice] = arguments;
const old = document.getElementById('testora-dialog'); if (old) old.remove();
const d = document.createElement('div'); d.id = 'testora-dialog';
d.innerHTML = `<div style="position:fixed;inset:0;background:#0007;z-index:2147483646;display:grid;place-items:center;font-family:Segoe UI,Arial">
 <div style="background:#fff;color:#111;width:470px;border-radius:10px;box-shadow:0 20px 50px #0008;overflow:hidden">
  <div style="background:#6a4ce2;color:#fff;font-size:11px;letter-spacing:.1em;padding:6px 14px">
   RECONSTITUTION TESTORA · texte lu par Selenium dans la fenêtre ${kind}()</div>
  <div style="padding:18px 20px 6px;font-size:13px;color:#555">rahulshettyacademy.com indique</div>
  <div style="padding:0 20px 18px;font-size:15px">${text}</div>
  <div style="display:flex;justify-content:flex-end;gap:8px;padding:0 20px 18px">
   ${kind === 'confirm' ? '<span style="padding:6px 16px;border-radius:6px;border:1px solid #ccc;' + (choice==='Annuler'?'outline:3px solid #6a4ce2':'') + '">Annuler</span>' : ''}
   <span style="padding:6px 22px;border-radius:6px;background:#0b57d0;color:#fff;${choice==='OK'?'outline:3px solid #6a4ce2;outline-offset:2px':''}">OK</span>
  </div></div></div>`;
document.body.appendChild(d);
"""


# --------------------------------------------------------------------------- #
#  Lecture du script (ast) : assertions et sélecteurs d'un bloc de lignes
# --------------------------------------------------------------------------- #
def _src(node, source):
    return ast.get_source_segment(source, node) or ""


def _expected(test, source):
    """Résultat attendu, déduit du texte de l'assert."""
    if isinstance(test, ast.Compare) and len(test.ops) == 1:
        op, right = test.ops[0], _src(test.comparators[0], source)
        left = _src(test.left, source)
        return {ast.Eq: ("==", right), ast.NotEq: ("!=", f"différent de {right}"),
                ast.In: ("in", f"{left} présent"), ast.NotIn: ("not in", f"{left} absent"),
                ast.LtE: ("<=", f"≤ {right}"), ast.Lt: ("<", f"< {right}"),
                ast.GtE: (">=", f"≥ {right}"), ast.Gt: (">", f"> {right}")}.get(type(op), ("?", right))
    if isinstance(test, ast.UnaryOp) and isinstance(test.op, ast.Not):
        return "not", "False"
    return "vrai", "True"


class _Block:
    """Assertions et sélecteurs écrits entre deux lignes du script."""

    def __init__(self, source: str, tree: ast.AST, start: int, end: int, _depth: int = 0):
        self.asserts, self.selectors = [], []
        defs = {n.name: n for n in tree.body if isinstance(n, ast.FunctionDef)} if _depth == 0 else {}
        lines = source.splitlines()
        parents = {}
        for n in ast.walk(tree):
            for ch in ast.iter_child_nodes(n):
                parents[ch] = n
        for n in ast.walk(tree):
            ln = getattr(n, "lineno", 0)
            if not (start <= ln <= end):
                continue
            if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in defs:
                fd = defs.pop(n.func.id)          # fonction du script appelée dans le cas
                sub = _Block(source, tree, fd.lineno, fd.end_lineno, _depth + 1)
                for s in sub.selectors:
                    s["run_line"] = ln            # « exécuté » = l'appel a été exécuté
                self.selectors += sub.selectors
            elif isinstance(n, ast.Assert):
                op, exp = _expected(n.test, source)
                self.asserts.append({"line": ln, "code": _src(n.test, source), "op": op, "expected": exp,
                                     "msg": _src(n.msg, source) if n.msg else ""})
            elif isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name) and n.value.id == "By" \
                    and n.attr in BY_FIELDS:
                holder = parents.get(n)
                args = holder.elts if isinstance(holder, ast.Tuple) else getattr(holder, "args", [])
                if n not in args or args.index(n) + 1 >= len(args):
                    continue
                value_node = args[args.index(n) + 1]
                value = value_node.value if isinstance(value_node, ast.Constant) else _src(value_node, source)
                call = holder if isinstance(holder, ast.Call) else parents.get(holder)
                func = call.func.attr if isinstance(call, ast.Call) and isinstance(call.func, ast.Attribute) else ""
                if func not in FINDERS:
                    continue
                text = lines[ln - 1]
                m = re.search(r"\s{2,}#\s*(.+)$", text)          # commentaire en fin de ligne
                name = m.group(1).strip() if m else ""
                if not name:
                    target = parents.get(call)
                    while target is not None and not isinstance(target, ast.Assign):
                        target = parents.get(target)
                    name = _src(target.targets[0], source) if target is not None else ""
                self.selectors.append({"name": name, "by": BY_FIELDS[n.attr], "value": value,
                                       "wait": "EC." + func if func not in ("find_element", "find_elements") else func,
                                       "line": ln})
        self.asserts.sort(key=lambda a: a["line"])
        self.selectors.sort(key=lambda s: s["line"])


# --------------------------------------------------------------------------- #
#  Le carnet de bord
# --------------------------------------------------------------------------- #
class Rapport:
    def __init__(self, driver, feature_id: str, feature_name: str, student: str, script: str, url: str):
        self.driver, self.feature_id, self.feature_name = driver, feature_id, feature_name
        self.student, self.url = student, url
        self.script_path = Path(script).resolve()
        self.script = self.script_path.name
        self.source = self.script_path.read_text(encoding="utf-8")
        self.tree = ast.parse(self.source)
        self.results: list[CaseResult] = []
        self.case: CaseResult | None = None
        self.shots = OUT / "screenshots" / feature_id
        self.shots.mkdir(parents=True, exist_ok=True)
        for old in self.shots.glob("*.png"):
            old.unlink()                           # on repart de captures propres
        (OUT / "results").mkdir(parents=True, exist_ok=True)
        (OUT / "logs").mkdir(parents=True, exist_ok=True)
        self.stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.log_rel = f"logs/{self.script_path.stem}_{self.stamp}.log"
        self._log_file = open(OUT / self.log_rel, "w", encoding="utf-8")
        self._t_start = time.perf_counter()
        self._last_element = None
        self.log("=" * 70)
        self.log(f"TESTORA · {feature_id} · {feature_name}")
        self.log(f"Étudiant(e) : {student} · script : {self.script}")
        self.log("=" * 70)

    # ---------------------------------------------------------------- journal --
    def log(self, text: str) -> None:
        """Affiche une ligne dans la console ET l'écrit dans logs/*.log."""
        print(text, flush=True)
        self._log_file.write(f"{datetime.now():%Y-%m-%d %H:%M:%S} | {text}\n")
        self._log_file.flush()

    # ------------------------------------------------------------ cas de test --
    def debut(self, case_id: str, title: str, priority: str = "Moyenne") -> None:
        """Début d'un cas : chrono, journal, et suivi des lignes exécutées."""
        self.case = CaseResult(case_id, title, priority)
        self._last_element = None
        self._t0 = time.perf_counter()
        self.log(f"▶ {case_id} — {title}")
        frame = sys._getframe(1)
        self._start = frame.f_lineno
        self._frame = frame
        self._lines_run: set[int] = set()

        def tracer(fr, event, arg):            # note chaque ligne du script exécutée
            if event == "line":
                self._lines_run.add(fr.f_lineno)
            return tracer
        sys.settrace(lambda *a: None)
        frame.f_trace = tracer
        frame.f_trace_lines = True

    def capture(self, text: str, element=None) -> None:
        """Note l'étape et prend une capture : `element` est encadré en violet."""
        n = len(self.case.steps) + 1
        self.log(f"    {n}. {text}")
        if element is not None:
            self._last_element = element
        shot = None if FAST else self._annotated(f"{self.case.id} · ÉTAPE {n}", text, "#6a4ce2",
                                                  element, f"{self.case.id}_{n:02d}.png")
        self.case.steps.append({"n": n, "text": text, "screenshot": shot})

    def alerte(self, kind: str, text: str, choice: str) -> None:
        """Preuve d'une fenêtre alert()/confirm() déjà fermée (Selenium ne peut
        pas photographier une fenêtre native : on affiche une reconstitution
        clairement signalée, avec le texte réellement lu)."""
        n = len(self.case.steps) + 1
        label = f"Fenêtre {kind}() : « {text} » → clic sur {choice}"
        self.log(f"    {n}. {label}")
        shot = None
        if not FAST:
            self.driver.execute_script(_JS_ANNOTATE, None, html.escape(f"{self.case.id} · ÉTAPE {n}"),
                                       html.escape(f"Fenêtre {kind}() lue puis fermée avec « {choice} »"), "#6a4ce2")
            self.driver.execute_script(_JS_DIALOG, kind, html.escape(text), choice)
            shot = self._save(f"{self.case.id}_{n:02d}.png")
            self.driver.execute_script("const d=document.getElementById('testora-dialog'); if(d) d.remove();")
        self.case.steps.append({"n": n, "text": label, "screenshot": shot, "dialog": True})

    def capture_erreur(self) -> str:
        """Chemin du screenshot d'échec (à passer à driver.save_screenshot)."""
        self._close_dialog()                     # une alerte ouverte empêcherait la capture
        return str(self.shots / f"{self.case.id}_erreur.png")

    def reussi(self) -> None:
        self._end(sys._getframe(1).f_lineno, None)

    def echoue(self, erreur: BaseException) -> None:
        self._end(None, erreur)

    # ----------------------------------------------------------------- fin --
    def _end(self, end_line, erreur) -> None:
        sys.settrace(None)
        self._frame.f_trace = None
        c = self.case
        c.duration_ms = int((time.perf_counter() - self._t0) * 1000)
        if end_line is None:                    # ligne de rapport.reussi() qui suit debut()
            lines = self.source.splitlines()
            end_line = next((i for i in range(self._start, len(lines) + 1)
                             if "rapport.reussi()" in lines[i - 1]), len(lines))
        fail_line = None
        if erreur is not None:
            tb = erreur.__traceback__
            while tb is not None:
                if Path(tb.tb_frame.f_code.co_filename).resolve() == self.script_path:
                    fail_line = tb.tb_lineno
                tb = tb.tb_next
            if isinstance(erreur, AssertionError):
                c.status, c.message = "FAIL", str(erreur) or "assertion fausse"
            else:
                first = (str(erreur).splitlines() or [""])[0]
                c.status, c.message = "ERROR", f"{type(erreur).__name__}: {first}"
        else:
            c.status = "PASS"

        block = _Block(self.source, self.tree, self._start + 1, end_line)
        for a in block.asserts:
            if a["line"] not in self._lines_run:
                continue                         # jamais atteinte (cas arrêté avant)
            ok = not (c.status == "FAIL" and a["line"] == fail_line)
            c.assertions.append({"kind": f"assert {a['op']}", "label": f"assert {a['code']}",
                                 "expected": a["expected"], "actual": a["expected"] if ok else c.message,
                                 "ok": ok, "file": self.script, "line": a["line"], "code": a["code"]})
        for s in block.selectors:
            if s.pop("run_line", s["line"]) not in self._lines_run:
                continue
            if any(x["by"] == s["by"] and x["value"] == s["value"] for x in c.selectors):
                continue
            s["found"] = 0 if (c.status == "ERROR" and s["line"] == fail_line) else 1
            c.selectors.append(s)

        for a in c.assertions:
            self.log(f"      {'✓' if a['ok'] else '✕'} l.{a['line']} {a['label']}")
        self._close_dialog()
        if not FAST:
            ok = c.status == "PASS"
            c.final_screenshot = self._annotated(
                f"{c.id} · RÉSULTAT : {'✓ PASS' if ok else '✕ ' + c.status}",
                "Toutes les vérifications sont correctes." if ok else c.message,
                "#0aac23" if ok else "#dc3c3d", self._last_element, f"{c.id}_resultat.png")
        icon = {"PASS": "✅ PASS", "FAIL": "❌ FAIL", "ERROR": "⚠️ ERROR"}[c.status]
        self.log(f"{c.id}: {icon} ({c.duration_ms} ms)" + (f" - {c.message}" if c.message else ""))
        self.results.append(c)
        self.case = None

    def synthese(self) -> dict:
        """Tableau de synthèse (comme à la fin du TP) + rapport JSON."""
        res = self.results
        passed = sum(r.status == "PASS" for r in res)
        rate = round(100 * passed / len(res), 1) if res else 0
        total_ms = int((time.perf_counter() - self._t_start) * 1000)
        self.log("-" * 70)
        self.log("Synthèse des résultats automatisés")
        self.log(f"{'Fonctionnalité':<34}{'Cas':>4}{'PASS':>6}{'FAIL':>6}{'Taux':>8}")
        self.log(f"{self.feature_name:<34}{len(res):>4}{passed:>6}{len(res) - passed:>6}{rate:>7g}%")
        self.log(f"BILAN {self.feature_id} : {passed}/{len(res)} réussis ({rate} %) en {total_ms / 1000:.1f} s")
        caps = self.driver.capabilities
        size = self.driver.get_window_size()
        report = {
            "feature_id": self.feature_id, "feature_name": self.feature_name,
            "student": self.student, "script": self.script, "url": self.url,
            "executed_at": datetime.now().isoformat(timespec="seconds"),
            "run_id": f"{self.feature_id}-{self.stamp}", "log_file": self.log_rel,
            "environment": {"browser": f"{caps.get('browserName', '?')} {caps.get('browserVersion', '?')}",
                            "selenium": selenium.__version__, "python": platform.python_version(),
                            "os": f"{platform.system()} {platform.release()}",
                            "viewport": f"{size['width']}×{size['height']}"},
            "total": len(res), "passed": passed,
            "failed": sum(r.status == "FAIL" for r in res),
            "errors": sum(r.status == "ERROR" for r in res),
            "pass_rate": rate, "duration_ms": total_ms,
            "cases": [asdict(r) for r in res],
        }
        (OUT / "results" / f"{self.feature_id}.json").write_text(
            json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        self.log(f"Rapport : results/{self.feature_id}.json · captures : screenshots/{self.feature_id}/")
        self._log_file.close()
        return report

    # ------------------------------------------------------------- captures --
    def _save(self, name: str) -> str | None:
        try:
            self.driver.save_screenshot(str(self.shots / name))
            return f"screenshots/{self.feature_id}/{name}"
        except Exception as exc:
            self.log(f"    (capture impossible : {exc.__class__.__name__})")
            return None

    def _annotated(self, tag, text, color, element, name):
        try:
            self.driver.execute_script(_JS_ANNOTATE, element, html.escape(tag), html.escape(text), color)
        except Exception:
            pass
        return self._save(name)

    def _close_dialog(self):
        try:
            self.driver.switch_to.alert.dismiss()
        except Exception:
            pass
