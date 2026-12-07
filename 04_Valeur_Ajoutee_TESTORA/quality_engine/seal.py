"""
TESTORA · Sceau de preuve (« Proof-of-Test »)
=============================================
Notre signature : chaque campagne de test reçoit un SCEAU UNIQUE.

  1. On calcule une empreinte SHA-256 de toutes les preuves de la campagne :
     catalogue manuel + rapports JSON Selenium + chaque capture d'écran
     + rapport du Mutation Lab.
  2. Cette empreinte donne un identifiant lisible (ex. TST-3F9A-0C21-B7E4)
     et un motif graphique unique, l'« ADN qualité » de la campagne.
  3. verifier_sceau.py recalcule l'empreinte : si un seul pixel d'une capture
     ou un seul verdict est modifié après coup, le sceau devient INVALIDE.

Résultat : des rapports dont l'authenticité se vérifie en une commande.
"""

from __future__ import annotations

import hashlib
import math
from pathlib import Path

BASE = Path(__file__).resolve().parents[2]
AUTO = BASE / "02_Livrable_Automatisation"


def evidence_files() -> list[Path]:
    """Liste triée (ordre stable) des fichiers qui servent de preuve."""
    files = [BASE / "01_Livrable_Test_Manuel" / "test_catalog.json"]
    files += sorted((AUTO / "results").glob("F*.json"))
    files += sorted((AUTO / "screenshots").rglob("*.png"))
    files.append(BASE / "04_Valeur_Ajoutee_TESTORA" / "mutation_lab" / "mutation_report.json")
    return [f for f in files if f.exists()]


def compute() -> dict:
    h = hashlib.sha256()
    files = evidence_files()
    for f in files:
        h.update(f.relative_to(BASE).as_posix().encode())   # le nom compte aussi
        h.update(f.read_bytes())
    digest = h.hexdigest()
    seal_id = "TST-" + "-".join(digest[i:i + 4].upper() for i in (0, 4, 8))
    return {"id": seal_id, "sha256": digest, "files": len(files)}


def fingerprint_svg(digest: str, verdicts: list[str], size: int = 240) -> str:
    """Motif « ADN qualité » : unique pour chaque empreinte.

    - anneau extérieur : 64 rayons dont la longueur vient de l'empreinte ;
    - anneau intérieur : un segment par cas de test (vert = PASS, rouge = FAIL) ;
    - centre : identifiant du sceau.
    """
    c = size / 2
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {size} {size}" width="{size}" height="{size}" '
           f'font-family="Segoe UI, Arial">']
    out.append(f'<circle cx="{c}" cy="{c}" r="{c - 2}" fill="#0f1424"/>')
    # Rayons dérivés de l'empreinte
    for i in range(64):
        nib = int(digest[i % len(digest)], 16)
        a = 2 * math.pi * i / 64 - math.pi / 2
        r1, r2 = c * 0.62, c * 0.62 + 6 + nib * 2.3
        hue = 250 + (int(digest[(i * 3) % 64], 16) - 8) * 4          # violets / bleus
        out.append(f'<line x1="{c + r1 * math.cos(a):.1f}" y1="{c + r1 * math.sin(a):.1f}" '
                   f'x2="{c + r2 * math.cos(a):.1f}" y2="{c + r2 * math.sin(a):.1f}" '
                   f'stroke="hsl({hue},75%,{58 + nib}%)" stroke-width="2.4" stroke-linecap="round"/>')
    # Un arc par cas de test
    n = max(len(verdicts), 1)
    r = c * 0.5
    for i, v in enumerate(verdicts):
        a0 = 2 * math.pi * i / n - math.pi / 2 + 0.05
        a1 = 2 * math.pi * (i + 1) / n - math.pi / 2 - 0.05
        x0, y0 = c + r * math.cos(a0), c + r * math.sin(a0)
        x1, y1 = c + r * math.cos(a1), c + r * math.sin(a1)
        col = "#0aac23" if v == "PASS" else "#dc3c3d"
        out.append(f'<path d="M{x0:.1f},{y0:.1f} A{r},{r} 0 0 1 {x1:.1f},{y1:.1f}" fill="none" '
                   f'stroke="{col}" stroke-width="9" stroke-linecap="butt"/>')
    out.append(f'<text x="{c}" y="{c - 6}" text-anchor="middle" fill="#b6a9f5" font-size="{size * .045:.0f}" '
               f'font-weight="700" letter-spacing="3">TESTORA</text>')
    out.append(f'<text x="{c}" y="{c + 10}" text-anchor="middle" fill="#fff" font-size="{size * .05:.0f}" '
               f'font-weight="700">{digest[:4].upper()}·{digest[4:8].upper()}</text>')
    out.append(f'<text x="{c}" y="{c + 24}" text-anchor="middle" fill="#9aa3bd" font-size="{size * .034:.0f}">'
               f'{digest[8:12].upper()}</text>')
    out.append("</svg>")
    return "".join(out)
