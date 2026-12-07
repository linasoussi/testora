"""
TESTORA · Vérification du sceau de preuve
=========================================
Recalcule l'empreinte SHA-256 des preuves (catalogue, résultats JSON, captures)
et la compare au sceau enregistré dans reports/quality_report.json.

    python 04_Valeur_Ajoutee_TESTORA/quality_engine/verifier_sceau.py

Code de sortie 0 = sceau valide, 1 = preuves modifiées depuis la génération.
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import seal  # noqa: E402

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

REPORT = seal.BASE / "04_Valeur_Ajoutee_TESTORA" / "reports" / "quality_report.json"


def main() -> int:
    recorded = json.loads(REPORT.read_text(encoding="utf-8"))["seal"]
    now = seal.compute()
    print(f"Sceau enregistré : {recorded['id']}  ({recorded['files']} fichiers)")
    print(f"Sceau recalculé  : {now['id']}  ({now['files']} fichiers)")
    if now["sha256"] == recorded["sha256"]:
        print("✓ SCEAU VALIDE — les preuves sont identiques à celles des rapports.")
        return 0
    print("✕ SCEAU INVALIDE — au moins un fichier de preuve a été modifié, ajouté ou supprimé.")
    return 1


if __name__ == "__main__":
    sys.exit(main())
