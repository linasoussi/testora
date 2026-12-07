"""
TESTORA · Quality Intelligence Engine
=====================================
Croise le test MANUEL (01_Livrable_Test_Manuel/test_catalog.json) et le test
AUTOMATISÉ (02_Livrable_Automatisation/results/F*.json) pour produire :

  1. des indicateurs par fonctionnalité (taux de réussite manuel / auto,
     concordance des verdicts, indice de qualité pondéré par la priorité) ;
  2. une analyse des anomalies (Bug Intelligence) : sévérité, densité, origine ;
  3. des recommandations générées par règles + une décision de mise en
     production (GO / GO SOUS RÉSERVE / NO-GO) argumentée.

Sorties :
  04_Valeur_Ajoutee_TESTORA/reports/quality_report.json   (rapport machine)
  04_Valeur_Ajoutee_TESTORA/frontend/data/testora-data.js (données du dashboard)

Aucune dépendance externe : bibliothèque standard Python uniquement.
"""

from __future__ import annotations

import json
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import seal  # noqa: E402  (sceau de preuve TESTORA)

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

BASE = Path(__file__).resolve().parents[2]                 # dossier TESTORA/
CONFIG = BASE / "testora.config.json"
CATALOG = BASE / "01_Livrable_Test_Manuel" / "test_catalog.json"
AUTO_DIR = BASE / "02_Livrable_Automatisation"
OUT_JSON = BASE / "04_Valeur_Ajoutee_TESTORA" / "reports" / "quality_report.json"
OUT_JS = BASE / "04_Valeur_Ajoutee_TESTORA" / "frontend" / "data" / "testora-data.js"

# Pondérations : un échec sur un cas prioritaire pèse plus lourd.
PRIORITY_WEIGHT = {"Haute": 3, "Moyenne": 2, "Basse": 1}
SEVERITY_WEIGHT = {"Bloquante": 10, "Majeure": 5, "Mineure": 2, "Triviale": 1}
SLOW_CASE_MS = 10_000


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def weighted_index(cases: list[dict], status_key: str) -> float:
    """Indice de qualité (0-100) : réussite pondérée par la priorité du cas."""
    total = sum(PRIORITY_WEIGHT.get(c["priority"], 1) for c in cases)
    ok = sum(PRIORITY_WEIGHT.get(c["priority"], 1) for c in cases if c.get(status_key) == "PASS")
    return round(100 * ok / total, 1) if total else 0.0


def rate(cases, key) -> float:
    return round(100 * sum(c.get(key) == "PASS" for c in cases) / len(cases), 1) if cases else 0.0


def analyse() -> dict:
    config = load_json(CONFIG)
    catalog = load_json(CATALOG)
    members = {m["id"]: m for m in config["members"]}
    anomalies = catalog["anomalies"]

    features, all_cases, environments = [], [], {}
    for feat in catalog["features"]:
        auto_file = AUTO_DIR / "results" / f"{feat['id']}.json"
        auto = load_json(auto_file) if auto_file.exists() else {"cases": []}
        auto_by_id = {c["id"]: c for c in auto["cases"]}
        if auto.get("environment"):
            environments = auto["environment"]

        cases = []
        for c in feat["cases"]:
            a = auto_by_id.get(c["id"], {})
            row = {
                "id": c["id"], "feature": feat["id"], "title": c["title"],
                "priority": c["priority"], "type": c["type"],
                "goal": c.get("goal", ""),
                "preconditions": c["preconditions"], "steps": c["steps"], "data": c["data"],
                "expected": c["expected"], "actual": c["actual"],
                "manual": c["status"],
                "auto": a.get("status", "NOT_RUN"),
                "auto_ms": a.get("duration_ms"),
                "auto_message": a.get("message", ""),
                "auto_steps": a.get("steps", []),
                "assertions": a.get("assertions", []),
                "selectors": a.get("selectors", []),
                "screenshot": a.get("final_screenshot"),
                "anomaly": c.get("anomaly"),
            }
            row["agree"] = row["manual"] == row["auto"]
            cases.append(row)
        all_cases += cases

        feat_bugs = [b for b in anomalies if b["feature"] == feat["id"]]
        features.append({
            "id": feat["id"], "name": feat["name"],
            "member": members.get(feat["member"], {}),
            "objective": feat["objective"], "scope": feat["scope"],
            "risks": feat["risks"], "success_criteria": feat["success_criteria"],
            "exploratory": feat.get("exploratory", []),
            "total": len(cases),
            "manual_pass_rate": rate(cases, "manual"),
            "auto_pass_rate": rate(cases, "auto"),
            "concordance": round(100 * sum(c["agree"] for c in cases) / len(cases), 1),
            "quality_index": weighted_index(cases, "auto"),
            "auto_duration_ms": auto.get("duration_ms"),
            "log_file": auto.get("log_file"),
            "executed_at": auto.get("executed_at"),
            "bug_count": len(feat_bugs),
            "bug_score": sum(SEVERITY_WEIGHT.get(b["severity"], 1) for b in feat_bugs),
            "cases": cases,
        })

    # ---- Indicateurs globaux --------------------------------------------- #
    n = len(all_cases)
    sev_count = {s: sum(b["severity"] == s for b in anomalies) for s in SEVERITY_WEIGHT}
    manual_only = [b for b in anomalies if not b["case"].startswith("TC-")]
    kpis = {
        "features": len(features), "cases": n,
        "manual_pass": sum(c["manual"] == "PASS" for c in all_cases),
        "auto_pass": sum(c["auto"] == "PASS" for c in all_cases),
        "manual_pass_rate": rate(all_cases, "manual"),
        "auto_pass_rate": rate(all_cases, "auto"),
        "concordance": round(100 * sum(c["agree"] for c in all_cases) / n, 1) if n else 0,
        "quality_index": weighted_index(all_cases, "auto"),
        "anomalies": len(anomalies),
        "anomalies_by_severity": sev_count,
        "manual_only_findings": len(manual_only),
        "auto_total_ms": sum(f["auto_duration_ms"] or 0 for f in features),
        "high_priority_pass_rate": rate([c for c in all_cases if c["priority"] == "Haute"], "auto"),
    }

    mfile = BASE / "04_Valeur_Ajoutee_TESTORA" / "mutation_lab" / "mutation_report.json"
    mutation = load_json(mfile) if mfile.exists() else None
    proof = seal.compute()
    proof["svg"] = seal.fingerprint_svg(proof["sha256"], [c["auto"] for c in all_cases])
    return {
        "seal": proof,
        "mutation": mutation,
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "config": config, "execution": catalog["execution"], "environment": environments,
        "kpis": kpis, "features": features, "anomalies": anomalies,
        "recommendations": recommend(features, anomalies, all_cases, kpis) + recommend_mutation(mutation),
        "decision": decide(kpis, anomalies),
    }


# --------------------------------------------------------------------------- #
#  Moteur de règles
# --------------------------------------------------------------------------- #
def recommend(features, anomalies, cases, kpis) -> list[dict]:
    recos = []

    def add(level, area, title, detail):
        recos.append({"level": level, "area": area, "title": title, "detail": detail})

    # R1 – toute anomalie Majeure/Bloquante devient une action prioritaire
    for b in anomalies:
        if b["severity"] in ("Bloquante", "Majeure"):
            add("critical", b["feature"], f"Corriger {b['id']} avant mise en production",
                f"{b['title']}. Correctif proposé : {b['fix']}")

    # R2 – une fonctionnalité sous 90 % d'indice qualité est à surveiller
    for f in features:
        if f["quality_index"] < 90:
            add("warning", f["id"], f"{f['id']} · indice qualité {f['quality_index']} %",
                f"Au moins un cas échoue sur « {f['name']} ». Ajouter un test de non-régression "
                f"dès la livraison du correctif.")

    # R3 – divergence manuel / auto = test instable ou mal automatisé
    for c in cases:
        if not c["agree"]:
            add("critical", c["feature"], f"Divergence de verdict sur {c['id']}",
                f"Manuel {c['manual']} vs automatisé {c['auto']} : vérifier le sélecteur, "
                f"l'attente explicite et les données de test.")
    if all(c["agree"] for c in cases):
        add("good", "Global", "Automatisation fidèle au test manuel",
            f"{kpis['concordance']} % de concordance des verdicts sur {kpis['cases']} cas : "
            "les scripts peuvent servir de filet de non-régression.")

    # R4 – trouvailles uniquement manuelles → automatisation à compléter
    for b in anomalies:
        if not b["case"].startswith("TC-"):
            add("info", b["feature"], f"Automatiser la détection de {b['id']}",
                "Trouvé en test exploratoire uniquement : ajouter un contrôle automatique "
                "de la liste des pays contre la norme ISO 3166-1.")

    # R5 – cas lents → optimisation de la suite
    slow = [c for c in cases if (c["auto_ms"] or 0) > SLOW_CASE_MS]
    if slow:
        ids = ", ".join(f"{c['id']} ({c['auto_ms'] / 1000:.1f} s)" for c in slow)
        add("info", "Performance", "Accélérer les cas les plus lents",
            f"{ids}. Le 1er cas de chaque script inclut le premier chargement du site "
            "(réseau, cache vide) : prévoir un préchargement ou un délai d'attente plus large.")

    # R6 – accessibilité
    if any("ccessibilit" in b.get("impact", "") for b in anomalies):
        add("warning", "Accessibilité", "Ajouter un audit d'accessibilité automatisé",
            "Intégrer axe-core à la suite Selenium pour détecter les libellés orphelins "
            "et autres violations WCAG à chaque exécution.")
    return recos


def recommend_mutation(mutation) -> list[dict]:
    """Règles issues du Mutation Lab : efficacité réelle des tests et correctifs prouvés."""
    if not mutation:
        return []
    sc, fx, out = mutation["score"], mutation["fixes"], []
    out.append({"level": "good" if sc["percent"] >= 80 else "warning", "area": "Mutation Lab",
                "title": f"Score de mutation {sc['killed']}/{sc['total']} ({sc['percent']} %)",
                "detail": "Part des bugs injectés volontairement que nos scripts détectent. Au-delà de 80 %, "
                          "la suite est considérée comme efficace."})
    for m in mutation["mutants"]:
        if not m["killed"]:
            out.append({"level": "info", "area": f"Mutation Lab · {m['feature']}",
                        "title": f"Mutant survivant {m['id']} : {m['title']}",
                        "detail": m["note"] or "Ajouter une assertion qui détecte ce changement."})
    if fx["pass"] == fx["total"]:
        out.append({"level": "good", "area": "Correctifs",
                    "title": f"Correctifs prouvés : {fx['pass']}/{fx['total']} cas réussis sur la page corrigée",
                    "detail": "Les corrections proposées dans les fiches d'anomalie ont été appliquées à une copie "
                              "de la page : tous les cas en échec passent."})
    return out


def decide(kpis, anomalies) -> dict:
    open_bugs = [b for b in anomalies if b["status"] == "Ouverte"]
    blocking = [b for b in open_bugs if b["severity"] == "Bloquante"]
    major = [b for b in open_bugs if b["severity"] == "Majeure"]
    if blocking or kpis["high_priority_pass_rate"] < 100:
        verdict, level = "NO-GO", "critical"
    elif major or kpis["quality_index"] < 95:
        verdict, level = "GO SOUS RÉSERVE", "warning"
    else:
        verdict, level = "GO", "good"
    reasons = [
        f"Cas de priorité Haute : {kpis['high_priority_pass_rate']} % de réussite",
        f"Indice qualité pondéré : {kpis['quality_index']} %",
        f"{len(open_bugs)} anomalie(s) ouverte(s) dont {len(major)} majeure(s), {len(blocking)} bloquante(s)",
    ]
    return {"verdict": verdict, "level": level, "reasons": reasons}


def main():
    report = analyse()
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JS.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(report, ensure_ascii=False, indent=2)
    OUT_JSON.write_text(payload, encoding="utf-8")
    # Fichier .js (et non .json) : le dashboard s'ouvre en double-clic (file://)
    # sans serveur, car fetch() de fichiers locaux est bloqué par les navigateurs.
    OUT_JS.write_text(f"window.TESTORA_DATA = {payload};\n", encoding="utf-8")

    k, d = report["kpis"], report["decision"]
    print(f"Quality Intelligence Engine · {k['cases']} cas · {k['features']} fonctionnalités")
    print(f"  Réussite manuelle {k['manual_pass_rate']} % · automatisée {k['auto_pass_rate']} % "
          f"· concordance {k['concordance']} %")
    print(f"  Indice qualité {k['quality_index']} % · {k['anomalies']} anomalies")
    print(f"  Décision : {d['verdict']}")
    print(f"  Sceau de preuve : {report['seal']['id']} ({report['seal']['files']} fichiers)")
    print(f"  → {OUT_JSON.relative_to(BASE)}\n  → {OUT_JS.relative_to(BASE)}")


if __name__ == "__main__":
    main()
