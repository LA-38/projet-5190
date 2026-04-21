import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(__file__), '..', 'db', 'database.db')

def init_database():
    
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)
    
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    cursor.execute("""
        CREATE TABLE etablissements (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nom TEXT NOT NULL,
            proprietaire TEXT,
            adresse TEXT,
            rue TEXT,
            ville TEXT,
            date_creation DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    cursor.execute("""
        CREATE TABLE contraventions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            etablissement_id INTEGER NOT NULL,
            date_infraction DATE,
            description TEXT,
            montant REAL,
            date_jugement DATE,
            FOREIGN KEY (etablissement_id) REFERENCES etablissements(id) ON DELETE CASCADE
        )
    """)
    
    cursor.execute("CREATE INDEX idx_etablissements_nom ON etablissements(nom)")
    cursor.execute("CREATE INDEX idx_etablissements_rue ON etablissements(rue)")
    cursor.execute("CREATE INDEX idx_contraventions_date ON contraventions(date_infraction)")
    
    conn.commit()
    conn.close()


if __name__ == "__main__":
    init_database()