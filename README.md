# TESTORA — Projet final · Test logiciel manuel et automatisé

> *Chaque test laisse une preuve.*
> Site testé : **Rahul Shetty Automation Practice** — https://rahulshettyacademy.com/AutomationPractice/

| Membre | Fonctionnalité | Script |
|---|---|---|
| Lina Soussi | F1 · Boutons radio et cases à cocher | `etudiant1_lina_soussi.py` |
| Yassmine Mouaddeb | F2 · Listes déroulantes | `etudiant2_yassmine_mouaddeb.py` |
| Wassim Loussif | F3 · Alertes JavaScript | `etudiant3_wassim_loussif.py` |

## Structure du dossier de remise

```
TESTORA/
├── .vscode/                         ← lancer chaque script avec F5 dans VS Code
├── testora.config.json              ← groupe, membres, classe, enseignant
├── 01_Livrable_Test_Manuel/
│   ├── Rapport_Test_Manuel.pdf      ← par fonctionnalité : plan → fiches de cas → anomalies → bilan
│   └── test_catalog.json            ← source des cas manuels
├── 02_Livrable_Automatisation/
│   ├── etudiant1_lina_soussi.py
│   ├── etudiant2_yassmine_mouaddeb.py
│   ├── etudiant3_wassim_loussif.py
│   ├── testora/rapport.py           ← carnet de bord : captures, journal, rapport JSON (aucun test)
│   ├── run_all.py                   ← lance les 3 scripts + le Quality Engine
│   ├── rapports/                    ← Rapport_Auto_<Fx>_<Nom>.pdf : chaque cas, étape par étape, avec captures
│   ├── screenshots/F1 F2 F3/        ← une capture par étape + une capture du verdict par cas
│   ├── logs/  results/
├── 03_Livrable_Rapport_Final/
│   └── Rapport_Final_Groupe.pdf
└── 04_Valeur_Ajoutee_TESTORA/
    ├── frontend/index.html          ← dashboard (double-clic, hors-ligne) : Test Replay, analytics, bugs, sceau
    ├── quality_engine/              ← analyse + recommandations + sceau de preuve (seal.py, verifier_sceau.py)
    └── reports/build_reports.py     ← génère tous les PDF
```

## Lancer les tests dans VS Code

1. `pip install -r 02_Livrable_Automatisation/requirements.txt` (Python 3.10+ et Google Chrome requis).
2. **Fichier → Ouvrir le dossier… → TESTORA**.
3. Onglet **Exécuter et déboguer** (Ctrl+Shift+D) → choisir par exemple **« F1 · Lina Soussi »** → **F5**.
   Chrome s'ouvre, exécute les 5 cas, et la console affiche chaque étape et chaque verdict.
4. **« 📄 Générer les rapports PDF »** met à jour tous les PDF ; **« 🔏 Vérifier le sceau TESTORA »** contrôle les preuves.

En terminal :

```powershell
cd 02_Livrable_Automatisation
python etudiant1_lina_soussi.py          # un étudiant, Chrome visible
python run_all.py                        # les 3 étudiants + Quality Engine
python ..\04_Valeur_Ajoutee_TESTORA\reports\build_reports.py
python ..\04_Valeur_Ajoutee_TESTORA\quality_engine\verifier_sceau.py
```

## Signature n°1 : le sceau de preuve TESTORA

Chaque campagne reçoit une empreinte **SHA-256** de toutes ses preuves (catalogue manuel, résultats JSON,
chaque capture d'écran). Elle donne un identifiant unique (ex. `TST-E07E-C84A-FDFC`) imprimé en pied de chaque
page des rapports, et un motif graphique unique, l'**ADN qualité** (un segment par cas : vert réussi, rouge échoué).
`verifier_sceau.py` recalcule l'empreinte : si une capture est retouchée ou un verdict modifié, le sceau devient invalide.

## Signature n°2 : le Mutation Lab — « qui teste les tests ? »

`04_Valeur_Ajoutee_TESTORA/mutation_lab/mutation_lab.py` :
1. **Contrôle** — copie locale de la page réelle : nos 15 tests doivent y donner les mêmes verdicts qu'en ligne.
2. **Mutants** — 11 copies de la page avec un bug injecté exprès (case qui ne se décoche plus, faute dans
   l'alerte, page bloquée après « Annuler »…). Si un test change de verdict, le bug est détecté (mutant tué).
   **Score de mutation** = mutants tués / mutants créés. Le mutant M11 (simple couleur) est un témoin : sa survie est attendue.
3. **Correctifs prouvés** — les corrections des fiches d'anomalie sont appliquées à une copie de la page et les
   15 tests relancés : les cas en échec doivent passer.

## Dashboard v2 : ce qui est nouveau

Ouvrir `04_Valeur_Ajoutee_TESTORA/frontend/index.html` (double-clic, hors-ligne).

| Fonction | Où | À quoi ça sert pendant la soutenance |
|---|---|---|
| **Mode soutenance** | bouton en haut à droite | Déroulé guidé des 20 minutes (10 étapes), minuteur, notes de l'orateur, <kbd>PageSuiv</kbd>/<kbd>PagePréc</kbd> (compatible télécommande) |
| **Plan de test & traçabilité** | menu « Plan de test » | Objectif, périmètre, risques, critère de réussite ; matrice risque → cas → verdicts → anomalie → mutants |
| **Console live** | menu « Console live » | Rejoue l'exécution Selenium (étapes, assertions avec n° de ligne, verdicts, durées réelles) |
| **Recherche rapide** | touche <kbd>/</kbd> | Aller à n'importe quel cas, bug, mutant ou page |
| Analytics | menu « Test Analytics » | Répartition des cas par priorité et par type |
| Thème clair / sombre, impression PDF, version mobile | barre du haut | — |

Fichiers : `frontend/css/experience.css`, `frontend/js/experience.js` (aucune bibliothèque, aucun CDN).

## ORA : l'assistant du dashboard

Bouton **« Demander à ORA »** en bas à droite du dashboard (ou <kbd>Ctrl</kbd>+<kbd>K</kbd>). On pose une question
en français (« quel est le bug le plus grave ? », « résultats de Wassim », « explique TC-F2-05 », « la correction
marche-t-elle ? »…) et ORA répond avec des chiffres, des fiches de bug et des captures **calculés à partir des vrais
résultats** (`frontend/data/testora-data.js`). 100 % local : pas d'Internet, pas d'IA en ligne, aucune donnée envoyée.
Réponse lue à voix haute avec 🔊. Code : `frontend/js/assistant.js`.

## Sélecteurs et assertions (méthode du TP Selenium du cours)

Chaque script est écrit comme la correction du TP « Automatisation des tests avec Selenium » :

```python
rapport.debut("TC-F2-01", "Choisir une option dans la liste simple", "Haute")
try:
    driver.get(URL)
    dropdown = Select(driver.find_element(By.ID, "dropdown-class-example"))
    dropdown.select_by_visible_text("Option2")
    assert dropdown.first_selected_option.text == "Option2", "..."
    rapport.reussi()                                   # TC-F2-01: ✅ PASS
except Exception as erreur:
    driver.save_screenshot(rapport.capture_erreur())   # screenshot seulement si échec
    rapport.echoue(erreur)                             # TC-F2-01: ❌ FAIL
...
time.sleep(2)
driver.quit()
```

Sélecteurs : `find_element(s)(By.ID / By.CSS_SELECTOR / By.XPATH, ...)`, `Select`, et
`WebDriverWait(driver, 10).until(EC.element_to_be_clickable(...))` / `EC.alert_is_present()` pour les attentes.
`testora/rapport.py` relit le script : chaque `assert` et chaque sélecteur, avec sa ligne, apparaît dans
la console, le JSON, les rapports PDF et le dashboard.

## Résultats de la campagne du 4 décembre 2026

| | F1 · Lina | F2 · Yassmine | F3 · Wassim | Total |
|---|---|---|---|---|
| Manuel | 4/5 | 4/5 | 4/5 | **80 %** |
| Automatisé | 4/5 | 4/5 | 4/5 | **80 %** |

Verdicts identiques manuel / automatisé : **100 %** · Cas de priorité Haute : **100 % réussis** · 4 anomalies.
