"""Test ultra-simple pour A1 - À mettre à la racine du projet"""
import sqlite3
import os

print("🧪 Test A1\n")

# Test 1: Vérifier que init_db fonctionne
print("1️⃣ Exécution de init_db...")
os.system("python scripts/init_db.py")
print("   ✅ Fait\n")

# Test 2: Vérifier que l'import fonctionne  
print("2️⃣ Exécution de import_data...")
os.system("python scripts/import_data.py")
print("   ✅ Fait\n")

# Test 3: Vérifier les données
print("3️⃣ Vérification des données...")
conn = sqlite3.connect('db/database.db')
cursor = conn.cursor()

cursor.execute("SELECT COUNT(*) FROM etablissements")
nb_etab = cursor.fetchone()[0]

cursor.execute("SELECT COUNT(*) FROM contraventions")  
nb_contra = cursor.fetchone()[0]

conn.close()

print(f"   🏪 Établissements: {nb_etab}")
print(f"   📋 Contraventions: {nb_contra}")

if nb_etab > 0 and nb_contra > 0:
    print("\n🎉 SUCCÈS - A1 validé!")
else:
    print("\n❌ ÉCHEC - A1 non validé")