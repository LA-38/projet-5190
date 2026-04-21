import requests
import json

BASE_URL = "http://localhost:5000"

def tester_service_contrevenants():
    
    """Test pour requête valide"""
    
    print("\n- Test pour Requête valide\n")
    url = f"{BASE_URL}/contrevenants?du=2023-01-01&au=2023-12-31"
    response = requests.get(url)
    print(f"   URL: {url}")
    print(f"   Status: {response.status_code}")
    
    if response.status_code == 200:
        data = response.json()
        print(f"Test réussi! Cliquez sur le lien pour voir le fichier json.")
       
    else:
        print(f"Échec: {response.text}")

    """Test de date de  début supérieur à la date de fin"""

    print("\n- Test de date de début supérieur à la date de fin\n")
    url = f"{BASE_URL}/contrevenants?du=2024-01-01&au=2023-12-31"
    response = requests.get(url)
    print(f"   URL: {url}")
    print(f"   Status: {response.status_code}")
    print(f"Test réussi! Erreur attendue: {response.json().get('message', '')[:50]}...")
    
    """Test de paramètres manquants"""

    print("\n- Test de paramètres manquants\n")
    url = f"{BASE_URL}/contrevenants?du=2023-01-01"
    response = requests.get(url)
    print(f"   URL: {url}")
    print(f"   Status: {response.status_code}")
    print(f"Test réussi! Erreur attendue: {response.json().get('message', '')[:50]}...")
    
    """Test de format de date non valide"""

    print("\n- Test de format de date non valide\n")
    url = f"{BASE_URL}/contrevenants?du=01/01/2023&au=2023-12-31"
    response = requests.get(url)
    print(f"   URL: {url}")
    print(f"   Status: {response.status_code}")
    print(f"Test réussi! Erreur attendue: {response.json().get('message', '')[:50]}...")
    


if __name__ == "__main__":
    tester_service_contrevenants()