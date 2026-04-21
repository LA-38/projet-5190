import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from scripts.import_data import synchronisation_complete, vider_base_donnees
import sqlite3

DB_PATH = os.path.join(os.path.dirname(__file__), '..', 'db', 'database.db')

def compter_enregistrements():

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    cursor.execute("SELECT COUNT(*) FROM etablissements")
    nb_etab = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(*) FROM contraventions")
    nb_cont = cursor.fetchone()[0]
    
    conn.close()
    return nb_etab, nb_cont

def test_synchronisation():
    """Nombre d'enregistrements avant synchronisation"""
    avant_etab, avant_cont = compter_enregistrements()
    print(f"   Établissements avant: {avant_etab}")
    print(f"   Contraventions avant: {avant_cont}")
    
    """Synchronisation"""
    synchronisation_complete()
    
    """Nombre d'enregistrements après synchronisation"""
    apres_etab, apres_cont = compter_enregistrements()
    print(f"   Établissements après: {apres_etab}")
    print(f"   Contraventions après: {apres_cont}")
    

if __name__ == "__main__":
    test_synchronisation()