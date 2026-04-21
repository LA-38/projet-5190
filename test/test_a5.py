import requests

BASE_URL = "http://localhost:5000"

"""Test pour requête valide"""

def tester_tableau_2_colonnes():

    print("Test de recherche avec Ajax ")
    
    date_debut = "2022-01-01"
    date_fin = "2024-12-31"
    
    print(f"\n- Periode: {date_debut} -> {date_fin}")
    
    try:
        response = requests.get(
            f"{BASE_URL}/contrevenants",
            params={"du": date_debut, "au": date_fin}
        )
        
        if response.status_code != 200:
            print(f"Erreur API: {response.status_code}")
            return
        
        data = response.json()
        contravenants = data.get('contrevenants', [])
        
        # Limite à 10 résultats
        nb_total = len(contravenants)
        contravenants = contravenants[:10]
        
        print(f"\n- Resultat:")
        print(f"   Total etablissements dans l'API: {nb_total}")
        print(f"   Total contraventions periode: {data.get('total_contraventions', 0)}")
        
        # Afficher le tableau
        print("\n\n- Tableau de resultat")
        print("\n")
        
        # En-tete
        print("| NOM DE L ETABLISSEMENT                             | NB CONTRAVENTIONS")
        print("-" * 75)
        
        # Afficher les 10 premiers etablissements
        for i, etab in enumerate(contravenants, 1):
            nom = etab.get('nom_etablissement', 'Inconnu')[:48]
            nb = etab.get('nombre_contraventions', 0)
            nom = nom.replace('|', ' ')
            
            # Formatage simple
            print(f"| {nom:<50} | {nb:^18} |")
        print("\n")
    except requests.exceptions.ConnectionError:
        print("\nERREUR: Serveur non demarre!")
    except Exception as e:
        print(f"\nERREUR: {e}")

if __name__ == "__main__":
    tester_tableau_2_colonnes()