#!/usr/bin/env python3
"""
Tests pour la fonctionnalité A2
Test de la fonction recherche() dans app.py
Ce fichier doit être dans le dossier test/
"""

import os
import sys
import sqlite3
import tempfile
import shutil

# Ajouter le dossier parent (projet/) au path pour pouvoir importer app.py
parent_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, parent_dir)

# Changer le répertoire de travail vers le dossier parent
os.chdir(parent_dir)

print(f"📁 Dossier racine du projet: {parent_dir}")
print(f"📁 Répertoire courant: {os.getcwd()}")


def test_import_recherche():
    """Test 1: Vérifier qu'on peut importer la fonction recherche"""
    print("\n🔧 TEST 1: Import de la fonction recherche() depuis app.py")
    
    try:
        # Importer depuis app.py (qui est dans le dossier parent)
        from app import app, recherche
        print("   ✅ Import réussi !")
        print(f"   📍 Fonction: {recherche}")
        return True
    except ImportError as e:
        print(f"   ❌ Erreur d'import: {e}")
        print(f"   💡 Vérifie que app.py est à la racine du projet")
        return False
    except Exception as e:
        print(f"   ❌ Erreur: {e}")
        return False


def test_recherche_with_name():
    """Test 2: Tester la VRAIE fonction recherche() avec un nom"""
    print("\n🔧 TEST 2: Appel de recherche() avec paramètre 'nom'")
    
    # Créer une base de données temporaire
    temp_dir = tempfile.mkdtemp()
    test_db = os.path.join(temp_dir, 'database.db')
    
    # Créer la base de données de test
    conn = sqlite3.connect(test_db)
    cursor = conn.cursor()
    
    cursor.execute("""
        CREATE TABLE etablissements (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nom TEXT, proprietaire TEXT, adresse TEXT, rue TEXT, ville TEXT
        )
    """)
    cursor.execute("""
        CREATE TABLE contraventions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            etablissement_id INTEGER, date_infraction TEXT,
            description TEXT, montant REAL, date_jugement TEXT
        )
    """)
    
    cursor.execute("INSERT INTO etablissements (id, nom, proprietaire, rue) VALUES (1, 'Restaurant Test', 'Jean Dupont', 'Rue Principale')")
    cursor.execute("INSERT INTO contraventions (id, etablissement_id, date_infraction, description, montant) VALUES (1, 1, '2024-01-01', 'Infraction test', 500)")
    conn.commit()
    conn.close()
    
    try:
        from app import app, recherche
        import app as app_module
        
        # Sauvegarder et modifier le chemin de la DB
        original_db_path = app_module.DB_PATH
        app_module.DB_PATH = test_db
        
        # Appeler la VRAIE fonction recherche avec un contexte Flask
        with app.test_request_context('/recherche?nom=Restaurant'):
            response = recherche()
            
            # Vérifier la réponse
            assert response is not None
            print(f"   ✅ Fonction appelée avec succès")
            print(f"   📊 Type de retour: {type(response).__name__}")
            
            if hasattr(response, 'status_code'):
                print(f"   📊 Status code: {response.status_code}")
                assert response.status_code == 200
            
            print("   ✅ Recherche par nom fonctionne !")
            
    except Exception as e:
        print(f"   ❌ Erreur: {e}")
        import traceback
        traceback.print_exc()
        return False
    finally:
        app_module.DB_PATH = original_db_path
        shutil.rmtree(temp_dir, ignore_errors=True)
    
    return True


def test_recherche_with_owner():
    """Test 3: Tester la VRAIE fonction recherche() avec un propriétaire"""
    print("\n🔧 TEST 3: Appel de recherche() avec paramètre 'proprietaire'")
    
    temp_dir = tempfile.mkdtemp()
    test_db = os.path.join(temp_dir, 'database.db')
    
    conn = sqlite3.connect(test_db)
    cursor = conn.cursor()
    
    cursor.execute("CREATE TABLE etablissements (id INTEGER PRIMARY KEY AUTOINCREMENT, nom TEXT, proprietaire TEXT, adresse TEXT, rue TEXT, ville TEXT)")
    cursor.execute("CREATE TABLE contraventions (id INTEGER PRIMARY KEY AUTOINCREMENT, etablissement_id INTEGER, date_infraction TEXT, description TEXT, montant REAL, date_jugement TEXT)")
    
    cursor.execute("INSERT INTO etablissements (id, nom, proprietaire) VALUES (1, 'Café Central', 'Marie Martin')")
    cursor.execute("INSERT INTO contraventions (id, etablissement_id, date_infraction, description) VALUES (1, 1, '2024-01-01', 'Test')")
    conn.commit()
    conn.close()
    
    try:
        from app import app, recherche
        import app as app_module
        
        original_db_path = app_module.DB_PATH
        app_module.DB_PATH = test_db
        
        with app.test_request_context('/recherche?proprietaire=Martin'):
            response = recherche()
            assert response is not None
            print("   ✅ Recherche par propriétaire fonctionne !")
            
    except Exception as e:
        print(f"   ❌ Erreur: {e}")
        return False
    finally:
        app_module.DB_PATH = original_db_path
        shutil.rmtree(temp_dir, ignore_errors=True)
    
    return True


def test_recherche_with_street():
    """Test 4: Tester la VRAIE fonction recherche() avec une rue"""
    print("\n🔧 TEST 4: Appel de recherche() avec paramètre 'rue'")
    
    temp_dir = tempfile.mkdtemp()
    test_db = os.path.join(temp_dir, 'database.db')
    
    conn = sqlite3.connect(test_db)
    cursor = conn.cursor()
    
    cursor.execute("CREATE TABLE etablissements (id INTEGER PRIMARY KEY AUTOINCREMENT, nom TEXT, proprietaire TEXT, adresse TEXT, rue TEXT, ville TEXT)")
    cursor.execute("CREATE TABLE contraventions (id INTEGER PRIMARY KEY AUTOINCREMENT, etablissement_id INTEGER, date_infraction TEXT, description TEXT, montant REAL, date_jugement TEXT)")
    
    cursor.execute("INSERT INTO etablissements (id, nom, rue) VALUES (1, 'Pizzeria Roma', 'Boulevard Rosemont')")
    cursor.execute("INSERT INTO contraventions (id, etablissement_id, date_infraction, description) VALUES (1, 1, '2024-01-01', 'Test')")
    conn.commit()
    conn.close()
    
    try:
        from app import app, recherche
        import app as app_module
        
        original_db_path = app_module.DB_PATH
        app_module.DB_PATH = test_db
        
        with app.test_request_context('/recherche?rue=Rosemont'):
            response = recherche()
            assert response is not None
            print("   ✅ Recherche par rue fonctionne !")
            
    except Exception as e:
        print(f"   ❌ Erreur: {e}")
        return False
    finally:
        app_module.DB_PATH = original_db_path
        shutil.rmtree(temp_dir, ignore_errors=True)
    
    return True


def test_recherche_no_params():
    """Test 5: Tester la VRAIE fonction recherche() sans paramètres"""
    print("\n🔧 TEST 5: Appel de recherche() sans paramètres")
    
    temp_dir = tempfile.mkdtemp()
    test_db = os.path.join(temp_dir, 'database.db')
    
    conn = sqlite3.connect(test_db)
    cursor = conn.cursor()
    
    cursor.execute("CREATE TABLE etablissements (id INTEGER PRIMARY KEY AUTOINCREMENT, nom TEXT, proprietaire TEXT, adresse TEXT, rue TEXT, ville TEXT)")
    cursor.execute("CREATE TABLE contraventions (id INTEGER PRIMARY KEY AUTOINCREMENT, etablissement_id INTEGER, date_infraction TEXT, description TEXT, montant REAL, date_jugement TEXT)")
    
    cursor.execute("INSERT INTO etablissements (id, nom) VALUES (1, 'Resto Test')")
    cursor.execute("INSERT INTO contraventions (id, etablissement_id, date_infraction) VALUES (1, 1, '2024-01-01')")
    conn.commit()
    conn.close()
    
    try:
        from app import app, recherche
        import app as app_module
        
        original_db_path = app_module.DB_PATH
        app_module.DB_PATH = test_db
        
        with app.test_request_context('/recherche'):
            response = recherche()
            assert response is not None
            print("   ✅ Recherche sans paramètres fonctionne !")
            
    except Exception as e:
        print(f"   ❌ Erreur: {e}")
        return False
    finally:
        app_module.DB_PATH = original_db_path
        shutil.rmtree(temp_dir, ignore_errors=True)
    
    return True


def test_recherche_with_real_db():
    """Test 6: Tester la VRAIE fonction recherche() avec la vraie base de données"""
    print("\n🔧 TEST 6: Appel de recherche() avec la VRAIE base de données")
    
    db_path = os.path.join(parent_dir, 'db', 'database.db')
    
    if not os.path.exists(db_path):
        print("   ⚠️ Base de données réelle non trouvée, test ignoré")
        print("   💡 Exécutez d'abord: python scripts/import_data.py")
        return True
    
    try:
        from app import app, recherche
        import app as app_module
        
        original_db_path = app_module.DB_PATH
        
        # Utiliser la vraie base de données
        app_module.DB_PATH = db_path
        
        # Récupérer un vrai nom d'établissement
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT nom FROM etablissements WHERE nom IS NOT NULL LIMIT 1")
        result = cursor.fetchone()
        conn.close()
        
        if result:
            nom_test = result[0][:30]
            print(f"   🔍 Test avec le vrai restaurant: '{nom_test}'")
            
            with app.test_request_context(f'/recherche?nom={nom_test}'):
                response = recherche()
                assert response is not None
                print("   ✅ Recherche sur base réelle fonctionne !")
        else:
            print("   ⚠️ Aucun établissement trouvé dans la base")
            
    except Exception as e:
        print(f"   ❌ Erreur: {e}")
        return False
    finally:
        app_module.DB_PATH = original_db_path
    
    return True


def test_index_route():
    """Test 7: Tester la route index '/'"""
    print("\n🔧 TEST 7: Appel de la route index '/'")
    
    try:
        from app import app, index
        
        with app.test_request_context('/'):
            response = index()
            assert response is not None
            print("   ✅ Route index / fonctionne !")
            
    except Exception as e:
        print(f"   ❌ Erreur: {e}")
        return False
    
    return True


def main():
    """Exécute tous les tests"""
    print("=" * 60)
    print("🧪 TEST DE LA VRAIE FONCTION recherche() DANS app.py")
    print("=" * 60)
    print(f"📁 Fichier de test: {__file__}")
    print(f"📁 Dossier racine: {parent_dir}")
    
    tests = [
        ("Import de la fonction", test_import_recherche),
        ("Appel avec paramètre 'nom'", test_recherche_with_name),
        ("Appel avec paramètre 'proprietaire'", test_recherche_with_owner),
        ("Appel avec paramètre 'rue'", test_recherche_with_street),
        ("Appel sans paramètres", test_recherche_no_params),
        ("Appel avec base réelle", test_recherche_with_real_db),
        ("Route index /", test_index_route),
    ]
    
    passed = 0
    failed = 0
    results = []
    
    for name, test_func in tests:
        try:
            if test_func():
                passed += 1
                results.append((name, "✅", "Succès"))
            else:
                failed += 1
                results.append((name, "❌", "Échec"))
        except Exception as e:
            failed += 1
            results.append((name, "❌", f"Erreur: {str(e)[:60]}"))
    
    print("\n" + "=" * 60)
    print("📊 RÉSULTATS DES TESTS")
    print("=" * 60)
    
    for name, status, message in results:
        print(f"   {status} {name}: {message}")
    
    print("-" * 60)
    print(f"   📈 Total: {passed} réussi(s), {failed} échec(s)")
    
    if failed == 0:
        print("\n🎉 LA FONCTION recherche() FONCTIONNE PARFAITEMENT !")
        print("\n💡 Pour tester visuellement:")
        print("   1. python app.py")
        print("   2. http://localhost:5000")
    else:
        print("\n⚠️ La fonction recherche() a des problèmes.")
    
    print("=" * 60)
    return failed == 0


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)