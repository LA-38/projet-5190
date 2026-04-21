import urllib.request
import sqlite3
import csv
from io import StringIO
import os
import sys

DB_PATH = os.path.join(os.path.dirname(__file__), '..', 'db', 'database.db')
CSV_URL = 'https://data.montreal.ca/dataset/05a9e718-6810-4e73-8bb9-5955efeb91a0/resource/7f939a08-be8a-45e1-b208-d8744dca8fc6/download/violations.csv'

def vider_base_donnees():
    
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("PRAGMA foreign_keys = OFF")
    cursor.execute("DELETE FROM contraventions")
    cursor.execute("DELETE FROM etablissements")
    cursor.execute("DELETE FROM sqlite_sequence WHERE name IN ('etablissements', 'contraventions')")
    cursor.execute("PRAGMA foreign_keys = ON")
    
    conn.commit()
    conn.close()

def telecharger_csv():
    try:
        req = urllib.request.Request(
            CSV_URL,
            data=None,
            headers={
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
            }
        )
        
        with urllib.request.urlopen(req, timeout=30) as response:
            csv_content = response.read().decode('utf-8')
        print("Téléchargement réussi")
        return csv_content
    except Exception as e:
        print(f"Erreur de téléchargement: {e}")
        sys.exit(1)

def importer_donnees(csv_content):
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    csv_reader = csv.DictReader(StringIO(csv_content))
    
    compteur = 0
    erreurs = 0
        
    for row in csv_reader:
        try:
            nom_etablissement = row.get('etablissement', '').strip()
            if not nom_etablissement:
                erreurs += 1
                continue
            
            proprietaire = row.get('proprietaire', '').strip()
            adresse = row.get('adresse', '').strip()
            ville = row.get('ville', 'Montréal').strip()
            date_infraction = row.get('date', '').strip()
            description = row.get('description', '').strip()
            montant = row.get('montant', '').strip()
            date_jugement = row.get('date_jugement', '').strip()
            
            rue = ''
            if adresse:
                parts = adresse.split(',')
                rue = parts[0].strip() if parts else ''
            
            if montant:
                try:
                    montant = float(montant)
                except ValueError:
                    montant = None
            
            if date_infraction and len(date_infraction) == 8:
                date_infraction = f"{date_infraction[:4]}-{date_infraction[4:6]}-{date_infraction[6:8]}"
            
            if date_jugement and len(date_jugement) == 8:
                date_jugement = f"{date_jugement[:4]}-{date_jugement[4:6]}-{date_jugement[6:8]}"
            
            cursor.execute("SELECT id FROM etablissements WHERE nom = ? AND adresse = ?", (nom_etablissement, adresse))
            result = cursor.fetchone()
            
            if result:
                etablissement_id = result[0]
            else:
                cursor.execute("""
                    INSERT INTO etablissements (nom, proprietaire, adresse, rue, ville)
                    VALUES (?, ?, ?, ?, ?)
                """, (nom_etablissement, proprietaire, adresse, rue, ville))
                etablissement_id = cursor.lastrowid
            
            cursor.execute("""
                INSERT INTO contraventions 
                (etablissement_id, date_infraction, description, montant, date_jugement)
                VALUES (?, ?, ?, ?, ?)
            """, (etablissement_id, date_infraction, description, montant, date_jugement))
            
            compteur += 1
            
            if compteur % 100 == 0:
                conn.commit()
                
        except Exception as e:
            erreurs += 1
            if erreurs <= 5:
                print(f"    Erreur sur une ligne: {e}")
    
    conn.commit()
    conn.close()
    
def synchronisation_complete():

    try:
        vider_base_donnees()        
        csv_content = telecharger_csv()        
        nombre_importe = importer_donnees(csv_content)
        return nombre_importe
        
    except Exception as e:
        raise 

def main():
       
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    
    if not os.path.exists(DB_PATH):
        from init_db import init_database
        init_database()
    
    csv_content = telecharger_csv()
    importer_donnees(csv_content)

if __name__ == "__main__":
    main()