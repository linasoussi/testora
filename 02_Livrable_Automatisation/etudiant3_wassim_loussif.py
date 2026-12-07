"""
TESTORA · Étudiant 3 : Wassim Loussif
F3 — Alertes JavaScript (Alert et Confirm)
==========================================
Site testé : https://rahulshettyacademy.com/AutomationPractice/

Écrit comme le TP « Automatisation des tests avec Selenium » du cours.
Commandes d'alerte (fiche « Selenium commands ») :
  driver.switch_to.alert · alert.text · alert.accept() · alert.dismiss()
On attend la fenêtre avec WebDriverWait + EC.alert_is_present().
Selenium ne peut pas photographier une fenêtre native : rapport.alerte()
affiche une reconstitution (signalée comme telle) du texte réellement lu.
"""

# 1. Importer les librairies nécessaires
import os
import sys
import time

from selenium import webdriver
from selenium.common.exceptions import NoAlertPresentException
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
rapport = Rapport(driver, "F3", "Alertes JavaScript", "Wassim Loussif", __file__, URL)


def fenetre_ouverte():
    """True si une fenêtre alert/confirm est encore affichée."""
    try:
        driver.switch_to.alert
        return True
    except NoAlertPresentException:
        return False


# ---------------------------------------------------------------------------
# TC-F3-01 : Alerte avec le nom saisi
# ---------------------------------------------------------------------------
rapport.debut("TC-F3-01", "Alerte avec le nom saisi", "Haute")
try:
    driver.get(URL)
    nom = driver.find_element(By.ID, "name")                       
    nom.send_keys("TESTORA")
    rapport.capture("Saisie du nom : « TESTORA »", nom)
    bouton = driver.find_element(By.ID, "alertbtn")                  
    rapport.capture("Clic sur le bouton « Alert »", bouton)
    bouton.click()

    alert = wait.until(EC.alert_is_present())                     
    texte = alert.text
    alert.accept()                                                 
    rapport.alerte("alert", texte, "OK")
    assert texte == "Hello TESTORA, share this practice page and share your knowledge", f"message : {texte}"
    rapport.reussi()                                              
except Exception as erreur:
    driver.save_screenshot(rapport.capture_erreur())                 
    rapport.echoue(erreur)                                           


# ---------------------------------------------------------------------------
# TC-F3-02 : Confirmer avec OK
# ---------------------------------------------------------------------------
rapport.debut("TC-F3-02", "Confirmer avec OK", "Haute")
try:
    driver.get(URL)
    nom = driver.find_element(By.ID, "name")                       
    nom.send_keys("QA Team")
    rapport.capture("Saisie du nom : « QA Team »", nom)
    bouton = driver.find_element(By.ID, "confirmbtn")                 
    rapport.capture("Clic sur le bouton « Confirm »", bouton)
    bouton.click()

    confirm = wait.until(EC.alert_is_present())
    texte = confirm.text
    confirm.accept()                                                
    rapport.alerte("confirm", texte, "OK")
    assert texte == "Hello QA Team, Are you sure you want to confirm?", f"message : {texte}"
    assert not fenetre_ouverte(), "la fenêtre est restée ouverte après OK"
    rapport.reussi()
except Exception as erreur:
    driver.save_screenshot(rapport.capture_erreur())
    rapport.echoue(erreur)


# ---------------------------------------------------------------------------
# TC-F3-03 : Annuler la confirmation
# ---------------------------------------------------------------------------
rapport.debut("TC-F3-03", "Annuler la confirmation", "Haute")
try:
    driver.get(URL)
    nom = driver.find_element(By.ID, "name")                        
    nom.send_keys("Cancel Case")
    rapport.capture("Saisie du nom : « Cancel Case »", nom)
    bouton = driver.find_element(By.ID, "confirmbtn")           
    rapport.capture("Clic sur le bouton « Confirm »", bouton)
    bouton.click()

    confirm = wait.until(EC.alert_is_present())
    texte = confirm.text
    confirm.dismiss()                                                
    rapport.alerte("confirm", texte, "Annuler")
    assert not fenetre_ouverte(), "la fenêtre est restée ouverte après Annuler"

    # La page doit rester utilisable : on clique sur Radio2
    radio2 = wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, "input[value='radio2']"))) 
    radio2.click()
    rapport.capture("La page répond toujours : Radio2 est sélectionné", radio2)
    assert radio2.is_selected(), "la page ne répond plus (Radio2 non sélectionné)"
    rapport.reussi()
except Exception as erreur:
    driver.save_screenshot(rapport.capture_erreur())
    rapport.echoue(erreur)


# ---------------------------------------------------------------------------
# TC-F3-04 : Le champ se vide après l'alerte
# ---------------------------------------------------------------------------
rapport.debut("TC-F3-04", "Le champ se vide après l'alerte", "Moyenne")
try:
    driver.get(URL)
    nom = driver.find_element(By.ID, "name")                        
    nom.send_keys("Reset")
    rapport.capture("Saisie du nom : « Reset »", nom)
    bouton = driver.find_element(By.ID, "alertbtn")                 
    rapport.capture("Clic sur le bouton « Alert »", bouton)
    bouton.click()

    alert = wait.until(EC.alert_is_present())
    texte = alert.text
    alert.accept()
    rapport.alerte("alert", texte, "OK")
    rapport.capture("Après l'alerte : contenu du champ nom", nom)
    assert nom.get_attribute("value") == "", f"le champ contient encore « {nom.get_attribute('value')} »"
    rapport.reussi()
except Exception as erreur:
    driver.save_screenshot(rapport.capture_erreur())
    rapport.echoue(erreur)


# ---------------------------------------------------------------------------
# TC-F3-05 : Alerte sans nom
# ---------------------------------------------------------------------------
rapport.debut("TC-F3-05", "Alerte sans nom", "Basse")
try:
    driver.get(URL)
    nom = driver.find_element(By.ID, "name")                        
    rapport.capture("Le champ nom est laissé vide", nom)
    bouton = driver.find_element(By.ID, "alertbtn")               
    rapport.capture("Clic sur le bouton « Alert »", bouton)
    bouton.click()

    alert = wait.until(EC.alert_is_present())
    texte = alert.text
    alert.accept()
    rapport.alerte("alert", texte, "OK")

    assert "Hello ," not in texte, f"message affiché : « {texte} » → BUG-F3-01"
    rapport.reussi()
except Exception as erreur:
    driver.save_screenshot(rapport.capture_erreur())
    rapport.echoue(erreur)


bilan = rapport.synthese()
time.sleep(2)
driver.quit()
sys.exit(0 if bilan["passed"] == bilan["total"] else 1)
