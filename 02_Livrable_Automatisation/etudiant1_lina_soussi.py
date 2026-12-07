"""
TESTORA · Étudiante 1 : Lina Soussi
F1 — Boutons radio et cases à cocher
====================================
Site testé : https://rahulshettyacademy.com/AutomationPractice/

Écrit comme le TP « Automatisation des tests avec Selenium » du cours :
find_element(s) + By, is_selected(), assert, ✅ PASS / ❌ FAIL,
driver.save_screenshot() uniquement en cas d'échec (try/except),
time.sleep(2) puis driver.quit() à la fin.
"""

# 1. Importer les librairies nécessaires
import os
import sys
import time

from selenium import webdriver
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from testora import Rapport    

URL = os.environ.get("TESTORA_URL", "https://rahulshettyacademy.com/AutomationPractice/")

# 2. Ouvrir le navigateur
options = webdriver.ChromeOptions()
options.add_argument("--window-size=1366,900")
if "--headless" in sys.argv:                  
    options.add_argument("--headless=new")
driver = webdriver.Chrome(options=options)
wait = WebDriverWait(driver, 10)                
rapport = Rapport(driver, "F1", "Boutons radio et cases à cocher", "Lina Soussi", __file__, URL)


# ---------------------------------------------------------------------------
# TC-F1-01 : Choisir un bouton radio
# ---------------------------------------------------------------------------
rapport.debut("TC-F1-01", "Choisir un bouton radio", "Haute")
try:
    driver.get(URL)
    radios = driver.find_elements(By.CSS_SELECTOR, "input[name='radioButton']")
    rapport.capture("Page ouverte : aucun bouton radio n'est choisi", radios[0])
    assert not any(r.is_selected() for r in radios), "un bouton est déjà choisi au départ"

    radios[0].click()
    rapport.capture("Clic sur Radio1", radios[0])
    choisis = [r.get_attribute("value") for r in radios if r.is_selected()]
    assert radios[0].is_selected(), "Radio1 n'est pas sélectionné"
    assert choisis == ["radio1"], f"boutons choisis : {choisis}"
    rapport.reussi()                                               
except Exception as erreur:
    driver.save_screenshot(rapport.capture_erreur())                  
    rapport.echoue(erreur)                                            


# ---------------------------------------------------------------------------
# TC-F1-02 : Un seul bouton radio à la fois
# ---------------------------------------------------------------------------
rapport.debut("TC-F1-02", "Un seul bouton radio à la fois", "Haute")
try:
    driver.get(URL)
    radio1 = wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, "input[value='radio1']")))  # Radio1
    radio3 = wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, "input[value='radio3']")))  # Radio3
    radio1.click()
    rapport.capture("Clic sur Radio1", radio1)
    radio3.click()
    rapport.capture("Clic sur Radio3 : Radio1 doit se désélectionner", radio3)

    assert not radio1.is_selected(), "Radio1 est resté sélectionné"
    assert radio3.is_selected(), "Radio3 n'est pas sélectionné"
    rapport.reussi()
except Exception as erreur:
    driver.save_screenshot(rapport.capture_erreur())
    rapport.echoue(erreur)


# ---------------------------------------------------------------------------
# TC-F1-03 : Cocher puis décocher une case
# ---------------------------------------------------------------------------
rapport.debut("TC-F1-03", "Cocher puis décocher une case", "Haute")
try:
    driver.get(URL)
    option1 = wait.until(EC.element_to_be_clickable((By.ID, "checkBoxOption1"))) 
    assert not option1.is_selected(), "Option1 est déjà cochée au départ"

    option1.click()
    rapport.capture("1er clic sur Option1 → la case est cochée", option1)
    assert option1.is_selected(), "Option1 ne se coche pas"

    option1.click()
    rapport.capture("2e clic sur Option1 → la case est décochée", option1)
    assert not option1.is_selected(), "Option1 ne se décoche pas"
    rapport.reussi()
except Exception as erreur:
    driver.save_screenshot(rapport.capture_erreur())
    rapport.echoue(erreur)


# ---------------------------------------------------------------------------
# TC-F1-04 : Cocher plusieurs cases
# ---------------------------------------------------------------------------
rapport.debut("TC-F1-04", "Cocher plusieurs cases", "Moyenne")
try:
    driver.get(URL)
    cases = driver.find_elements(By.CSS_SELECTOR, "#checkbox-example input[type='checkbox']") 
    for case in cases:
        case.click()
    bloc = driver.find_element(By.ID, "checkbox-example")                                  
    rapport.capture("Option1, Option2 et Option3 cochées", bloc)

    etats = [case.is_selected() for case in cases]
    assert len(cases) == 3, f"{len(cases)} cases trouvées"
    assert etats == [True, True, True], f"états des cases : {etats}"
    rapport.reussi()
except Exception as erreur:
    driver.save_screenshot(rapport.capture_erreur())
    rapport.echoue(erreur)


# ---------------------------------------------------------------------------
# TC-F1-05 : Cocher une case en cliquant sur son texte
# ---------------------------------------------------------------------------
rapport.debut("TC-F1-05", "Cocher une case en cliquant sur son texte", "Moyenne")
try:
    driver.get(URL)
    label = driver.find_element(By.XPATH, "//div[@id='checkbox-example']//label[contains(., 'Option2')]") 
    driver.execute_script("arguments[0].scrollIntoView({block:'center'});", label)
    # Selenium clique au centre de l'élément : on vise la FIN du mot « Option2 »,
    # comme un utilisateur qui clique sur le texte et pas sur la case.
    ActionChains(driver).move_to_element_with_offset(label, label.size["width"] // 2 - 4, 0).click().perform()
    rapport.capture("Clic sur le mot « Option2 » (pas sur la case)", label)

    cible = label.get_attribute("for")             # id de la case reliée au texte
    rapport.capture(f"Diagnostic : le texte pointe vers id=« {cible} »", label)
    option2 = driver.find_element(By.ID, "checkBoxOption2")                 
    assert cible == "checkBoxOption2", f"le texte pointe vers « {cible} » au lieu de « checkBoxOption2 » → BUG-F1-01"
    assert option2.is_selected(), "Option2 n'est pas cochée après le clic sur son texte"
    rapport.reussi()
except Exception as erreur:
    driver.save_screenshot(rapport.capture_erreur())
    rapport.echoue(erreur)


# 3. Synthèse puis fermeture du navigateur
bilan = rapport.synthese()
time.sleep(2)
driver.quit()
sys.exit(0 if bilan["passed"] == bilan["total"] else 1)
