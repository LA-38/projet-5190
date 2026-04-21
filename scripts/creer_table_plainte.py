import sqlite3

# Connexion à la base de données
conn = sqlite3.connect('db/database.db')
cursor = conn.cursor()

# Création de la table plaintes
cursor.execute('''
    CREATE TABLE IF NOT EXISTS plaintes (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nom_etablissement TEXT NOT NULL,
        adresse TEXT NOT NULL,
        ville TEXT NOT NULL,
        date_visite DATE NOT NULL,
        client_nom TEXT NOT NULL,
        client_prenom TEXT NOT NULL,
        description TEXT NOT NULL
    )
''')

conn.commit()
conn.close()

print("✅ Table 'plaintes' créée avec succès!")
print("   Colonnes: id, nom_etablissement, adresse, ville, date_visite, client_nom, client_prenom, description")