"""
TESTORA · Étudiante 2 : Yassmine Mouaddeb
F2 — Listes déroulantes (liste simple + suggestions de pays)
============================================================
Site testé : https://rahulshettyacademy.com/AutomationPractice/

Écrit comme le TP « Automatisation des tests avec Selenium » du cours :
classe Select (select_by_visible_text, first_selected_option.text),
WebDriverWait + expected_conditions, assert, ✅ PASS / ❌ FAIL,
driver.save_screenshot() uniquement en cas d'échec, puis driver.quit().
"""

# 1. Importer les librairies nécessaires
import os
import sys
import time

from selenium import webdriver
from selenium.common.exceptions import TimeoutException
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import Select, WebDriverWait

from testora import Rapport     

URL = os.environ.get("TESTORA_URL", "https://rahulshettyacademy.com/AutomationPractice/")

# 2. Ouvrir le navigateur
options = webdriver.ChromeOptions()
options.add_argument("--window-size=1366,900")
if "--headless" in sys.argv:                   
    options.add_argument("--headless=new")
driver = webdriver.Chrome(options=options)
wait = WebDriverWait(driver, 10)                
rapport = Rapport(driver, "F2", "Listes déroulantes", "Yassmine Mouaddeb", __file__, URL)


def suggestions_visibles():
    """Textes des suggestions de pays affichées sous le champ."""
    items = driver.find_elements(By.CSS_SELECTOR, "ul.ui-autocomplete li.ui-menu-item") 
  
    return driver.execute_script(
        "return arguments[0].filter(li => li.offsetParent !== null).map(li => li.innerText.trim());", items)


# ---------------------------------------------------------------------------
# TC-F2-01 : Choisir une option dans la liste simple
# ---------------------------------------------------------------------------
rapport.debut("TC-F2-01", "Choisir une option dans la liste simple", "Haute")
try:
    driver.get(URL)
    element = driver.find_element(By.ID, "dropdown-class-example")   
    dropdown = Select(element)
    rapport.capture("Liste au départ : « Select »", element)
    assert dropdown.first_selected_option.text == "Select", f"valeur de départ : {dropdown.first_selected_option.text}"

    dropdown.select_by_visible_text("Option2")
    rapport.capture("Choix de « Option2 » dans la liste", element)
    assert dropdown.first_selected_option.text == "Option2", f"option affichée : {dropdown.first_selected_option.text}"
    assert element.get_attribute("value") == "option2", f"valeur envoyée : {element.get_attribute('value')}"
    rapport.reussi()                                               
except Exception as erreur:
    driver.save_screenshot(rapport.capture_erreur())                 
    rapport.echoue(erreur)                                           


# ---------------------------------------------------------------------------
# TC-F2-02 : Contenu de la liste simple
# ---------------------------------------------------------------------------
rapport.debut("TC-F2-02", "Contenu de la liste simple", "Moyenne")
try:
    driver.get(URL)
    element = driver.find_element(By.ID, "dropdown-class-example")    
    options_lues = [o.text for o in Select(element).options]
    rapport.capture(f"Options lues : {', '.join(options_lues)}", element)

    assert len(options_lues) == 4, f"{len(options_lues)} options"
    assert options_lues == ["Select", "Option1", "Option2", "Option3"], f"options : {options_lues}"
    rapport.reussi()
except Exception as erreur:
    driver.save_screenshot(rapport.capture_erreur())
    rapport.echoue(erreur)


# ---------------------------------------------------------------------------
# TC-F2-03 : Choisir un pays avec les suggestions
# ---------------------------------------------------------------------------
rapport.debut("TC-F2-03", "Choisir un pays avec les suggestions", "Haute")
try:
    driver.get(URL)
    pays = wait.until(EC.element_to_be_clickable((By.ID, "autocomplete")))   
    pays.send_keys("Tun")
    wait.until(lambda d: suggestions_visibles())                              
    trouves = suggestions_visibles()
    rapport.capture(f"Saisie « Tun » → suggestions : {', '.join(trouves)}", pays)
    assert "Tunisia" in trouves, f"suggestions : {trouves}"

    tunisia = wait.until(EC.element_to_be_clickable(
        (By.XPATH, "//ul[contains(@class,'ui-autocomplete')]//li[normalize-space(.)='Tunisia']")))   
    tunisia.click()
    rapport.capture("Clic sur « Tunisia »", pays)
    assert pays.get_attribute("value") == "Tunisia", f"champ pays : {pays.get_attribute('value')}"
    rapport.reussi()
except Exception as erreur:
    driver.save_screenshot(rapport.capture_erreur())
    rapport.echoue(erreur)


# ---------------------------------------------------------------------------
# TC-F2-04 : Pas de suggestion avec une seule lettre
# ---------------------------------------------------------------------------
rapport.debut("TC-F2-04", "Pas de suggestion avec une seule lettre", "Basse")
try:
    driver.get(URL)
    pays = wait.until(EC.element_to_be_clickable((By.ID, "autocomplete")))   
    pays.send_keys("a")
    # On laisse 1,5 s aux suggestions pour apparaître : si rien n'apparaît
    # (TimeoutException), c'est justement le comportement attendu.
    try:
        WebDriverWait(driver, 1.5).until(lambda d: suggestions_visibles())
    except TimeoutException:
        pass
    nb = len(suggestions_visibles())
    rapport.capture(f"Saisie « a », 1,5 s plus tard : {nb} suggestion(s)", pays)
    assert nb == 0, f"{nb} suggestions pour une seule lettre"
    rapport.reussi()
except Exception as erreur:
    driver.save_screenshot(rapport.capture_erreur())
    rapport.echoue(erreur)


# ---------------------------------------------------------------------------
# TC-F2-05 : 10 suggestions au maximum (maxResults: 10 dans le code de la page)
# ---------------------------------------------------------------------------
rapport.debut("TC-F2-05", "10 suggestions au maximum", "Moyenne")
try:
    driver.get(URL)
    pays = wait.until(EC.element_to_be_clickable((By.ID, "autocomplete")))   
    pays.send_keys("an")
    wait.until(lambda d: suggestions_visibles())
    nb = len(suggestions_visibles())
    rapport.capture(f"Saisie « an » → {nb} suggestions affichées", pays)
    assert nb <= 10, f"{nb} suggestions affichées au lieu de 10 maximum → BUG-F2-01"
    rapport.reussi()
except Exception as erreur:
    driver.save_screenshot(rapport.capture_erreur())
    rapport.echoue(erreur)


# 3. Synthèse puis fermeture du navigateur
bilan = rapport.synthese()
time.sleep(2)
driver.quit()
sys.exit(0 if bilan["passed"] == bilan["total"] else 1)
