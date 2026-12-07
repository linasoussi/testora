"""
TESTORA · run_all.py
====================
Orchestrateur : exécute les 3 scripts étudiants l'un après l'autre, puis
déclenche le Quality Intelligence Engine qui met à jour le dashboard.

    python run_all.py                       # navigateur visible
    python run_all.py --headless           # sans fenêtre Chrome

Chaque script reste exécutable seul (exigence : un script par étudiant).
"""

import subprocess
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):          # flèches et accents dans la console Windows
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HERE = Path(__file__).resolve().parent
SCRIPTS = ["etudiant1_lina_soussi.py", "etudiant2_yassmine_mouaddeb.py", "etudiant3_wassim_loussif.py"]
ENGINE = HERE.parent / "04_Valeur_Ajoutee_TESTORA" / "quality_engine" / "quality_engine.py"


def main() -> int:
    flags = sys.argv[1:]
    codes = {}
    for script in SCRIPTS:
        print(f"\n######## {script} ########", flush=True)
        codes[script] = subprocess.call([sys.executable, str(HERE / script), *flags], cwd=HERE)

    print("\n######## Quality Intelligence Engine ########", flush=True)
    subprocess.call([sys.executable, str(ENGINE)], cwd=ENGINE.parent)

    print("\nRésumé des codes de sortie (0 = tous les cas PASS) :")
    for script, code in codes.items():
        print(f"  {script:<14} → {code}")
    return 0 if all(c == 0 for c in codes.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
