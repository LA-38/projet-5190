from flask import Flask, render_template, request, g, jsonify, Response
import sqlite3
import os
from datetime import datetime
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
import atexit
import sys
import xml.etree.ElementTree as ET
from xml.dom import minidom
import csv
from io import StringIO
import json
from jsonschema import validate, ValidationError

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'scripts'))
from import_data import synchronisation_complete

app = Flask(__name__, static_folder='static', static_url_path='/static')

DB_PATH = os.path.join(os.path.dirname(__file__), 'db', 'database.db')

def get_db():
    db = getattr(g, '_database', None)
    if db is None:
        db = g._database = sqlite3.connect(DB_PATH)
        db.row_factory = sqlite3.Row
    return db

def job_synchronisation():
    
    try:
        nombre_importe = synchronisation_complete()
        print(f"{nombre_importe} contraventions enregistrées.")
    except Exception as e:
        print(f" Échec de la synchronisation: {e}")
    
scheduler = BackgroundScheduler()
scheduler.add_job(
    func=job_synchronisation,
    trigger=CronTrigger(hour=0, minute=0),  # À minuit chaque jour
    id='synchronisation_quotidienne',
    name='Synchronisation des données avec la ville de Montréal',
    replace_existing=True
)
scheduler.start()
atexit.register(lambda: scheduler.shutdown())

def valider_format_date(date_str):
    try:
        datetime.strptime(date_str, '%Y-%m-%d')
        return True
    except (ValueError, TypeError):
        return False

@app.teardown_appcontext
def close_connection(exception):
    db = getattr(g, '_database', None)
    if db is not None:
        db.close()

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/recherche')
def recherche():
    nom = request.args.get('nom', '').strip()
    proprietaire = request.args.get('proprietaire', '').strip()
    rue = request.args.get('rue', '').strip()
    
    db = get_db()
    cursor = db.cursor()
    
    query = """
        SELECT 
            c.id,
            c.date_infraction,
            c.description,
            c.montant,
            c.date_jugement,
            e.nom as etablissement_nom,
            e.proprietaire,
            e.adresse,
            e.rue,
            e.ville
        FROM contraventions c
        JOIN etablissements e ON c.etablissement_id = e.id
        WHERE 1=1
    """
    params = []
    
    if nom:
        query += " AND e.nom LIKE ?"
        params.append(f"%{nom}%")
    if proprietaire:
        query += " AND e.proprietaire LIKE ?"
        params.append(f"%{proprietaire}%")
    if rue:
        query += " AND e.rue LIKE ?"
        params.append(f"%{rue}%")
    
    query += " ORDER BY c.date_infraction DESC"
    
    cursor.execute(query, params)
    resultats = cursor.fetchall()
    
    return render_template('results.html', 
                         resultats=resultats, 
                         criteres={'nom': nom, 'proprietaire': proprietaire, 'rue': rue})


@app.route('/contrevenants', methods=['GET'])
def obtenir_contrevenants_entre_dates():
    # Récupérer les paramètres
    date_debut = request.args.get('du', '').strip()
    date_fin = request.args.get('au', '').strip()
    
    # Vérifier que les deux paramètres sont présents
    if not date_debut or not date_fin:
        return jsonify({
            'error': 'Paramètres manquants',
            'message': 'Veuillez fournir les paramètres "Date de début" et "Date de fin"',
            'exemple': '/contrevenants?du=2022-05-08&au=2024-05-15'
        }), 400
    
    # Valider le format des dates
    if not valider_format_date(date_debut):
        return jsonify({
            'error': 'Format de date invalide',
            'message': f'La date de début "{date_debut}" n\'est pas au format ISO 8601 (YYYY-MM-DD)',
            'exemple': '2022-05-08'
        }), 400
    
    if not valider_format_date(date_fin):
        return jsonify({
            'error': 'Format de date invalide',
            'message': f'La date de fin "{date_fin}" n\'est pas au format ISO 8601 (YYYY-MM-DD)',
            'exemple': '2024-05-15'
        }), 400
    
    # Vérifier que date_debut <= date_fin
    if date_debut > date_fin:
        return jsonify({
            'error': 'Dates invalides',
            'message': 'La date de début doit être antérieure ou égale à la date de fin'
        }), 400
    
    try:
        db = get_db()
        cursor = db.cursor()
        
        # Requête SQL: regrouper par établissement et compter les contraventions
        query = """
            SELECT 
                e.nom as nom_etablissement,
                e.adresse,
                e.rue,
                e.ville,
                COUNT(c.id) as nombre_contraventions,
                SUM(c.montant) as montant_total,
                MIN(c.date_infraction) as premiere_infraction,
                MAX(c.date_infraction) as derniere_infraction
            FROM contraventions c
            JOIN etablissements e ON c.etablissement_id = e.id
            WHERE c.date_infraction BETWEEN ? AND ?
            GROUP BY e.id
            ORDER BY nombre_contraventions DESC, e.nom ASC
        """
        
        cursor.execute(query, (date_debut, date_fin))
        resultats = cursor.fetchall()
        
        # Convertir les résultats en liste de dictionnaires
        liste_contrevenants = []  # Changé de 'contrevenants' à 'liste_contrevenants'
        for row in resultats:
            liste_contrevenants.append({
                'nom_etablissement': row['nom_etablissement'],
                'adresse': row['adresse'],
                'rue': row['rue'],
                'ville': row['ville'],
                'nombre_contraventions': row['nombre_contraventions'],
                'montant_total': float(row['montant_total']) if row['montant_total'] else 0,
                'premiere_infraction': row['premiere_infraction'],
                'derniere_infraction': row['derniere_infraction']
            })
        
        # Calculer le nombre total de contraventions
        total_contraventions = sum(c['nombre_contraventions'] for c in liste_contrevenants)
        
        # Préparer la réponse JSON complète
        response = {
            'statut': 'succes',
            'periode': {
                'du': date_debut,
                'au': date_fin
            },
            'total_etablissements': len(liste_contrevenants),
            'total_contraventions': total_contraventions,
            'contrevenants': liste_contrevenants
        }
        
        return jsonify(response), 200
        
    except sqlite3.Error as e:
        return jsonify({
            'error': 'Erreur base de données',
            'message': str(e)
        }), 500
    except Exception as e:
        return jsonify({
            'error': 'Erreur serveur',
            'message': str(e)
        }), 500
    
# ============ C3: SERVICE REST TOP ÉTABLISSEMENTS INFRACTIONS (CSV) ============

@app.route('/api/top-infractions/csv', methods=['GET'])
def obtenir_top_infractions_csv():
    """
    Service REST qui retourne la liste des établissements ayant commis une ou plusieurs infractions.
    Format: CSV (UTF-8)
    Contenu: uniquement le nom de l'établissement et le nombre d'infractions
    """
    try:
        db = get_db()
        cursor = db.cursor()
        
        limit = request.args.get('limit', type=int)
        min_infractions = request.args.get('min_infractions', type=int)
        
        query = """
            SELECT 
                e.nom as nom_etablissement,
                COUNT(c.id) as nombre_infractions
            FROM etablissements e
            LEFT JOIN contraventions c ON e.id = c.etablissement_id
            GROUP BY e.id
            HAVING COUNT(c.id) > 0
            ORDER BY nombre_infractions DESC, e.nom ASC
        """
        
        if min_infractions:
            query = query.replace(
                "HAVING COUNT(c.id) > 0",
                f"HAVING COUNT(c.id) >= {min_infractions}"
            )
        
        cursor.execute(query)
        resultats = cursor.fetchall()
        
        if limit and limit > 0:
            resultats = resultats[:limit]
        
        # Calculer les statistiques
        total_etablissements = len(resultats)
        total_infractions = sum(row['nombre_infractions'] for row in resultats)
        moyenne_infractions = total_infractions / total_etablissements if total_etablissements else 0
        
        # Créer le CSV dans un buffer
        output = StringIO()
        writer = csv.writer(output, delimiter=',', quoting=csv.QUOTE_MINIMAL)
        
        # Écrire les en-têtes
        writer.writerow(['Nom de l\'établissement', 'Nombre d\'infractions'])
        
        # Écrire les données
        for row in resultats:
            writer.writerow([row['nom_etablissement'], row['nombre_infractions']])
        
        # Ajouter une ligne de statistiques à la fin (optionnel)
        writer.writerow([])
        writer.writerow(['STATISTIQUES', ''])
        writer.writerow(['Total établissements', total_etablissements])
        writer.writerow(['Total infractions', total_infractions])
        writer.writerow(['Moyenne infractions', f"{moyenne_infractions:.2f}"])
        
        # Récupérer le contenu CSV
        csv_content = output.getvalue()
        output.close()
        
        # Retourner la réponse CSV
        return Response(
            csv_content, 
            mimetype='text/csv; charset=utf-8',
            headers={
                'Content-Type': 'text/csv; charset=utf-8',
                'Content-Disposition': 'inline; filename="top_infractions.csv"'
            }
        )
        
    except Exception as e:
        return Response(
            f"Erreur: {str(e)}", 
            mimetype='text/csv; charset=utf-8', 
            status=500
        )

# ============ C2: SERVICE REST TOP ÉTABLISSEMENTS INFRACTIONS (XML) ============

@app.route('/api/top-infractions/xml', methods=['GET'])
def obtenir_top_infractions_xml():
    """
    Service REST qui retourne la liste des établissements ayant commis une ou plusieurs infractions.
    Format: XML (UTF-8)
    Contenu: uniquement le nom de l'établissement et le nombre d'infractions
    """
    try:
        db = get_db()
        cursor = db.cursor()
        
        limit = request.args.get('limit', type=int)
        min_infractions = request.args.get('min_infractions', type=int)
        
        query = """
            SELECT 
                e.nom as nom_etablissement,
                COUNT(c.id) as nombre_infractions
            FROM etablissements e
            LEFT JOIN contraventions c ON e.id = c.etablissement_id
            GROUP BY e.id
            HAVING COUNT(c.id) > 0
            ORDER BY nombre_infractions DESC, e.nom ASC
        """
        
        if min_infractions:
            query = query.replace(
                "HAVING COUNT(c.id) > 0",
                f"HAVING COUNT(c.id) >= {min_infractions}"
            )
        
        cursor.execute(query)
        resultats = cursor.fetchall()
        
        if limit and limit > 0:
            resultats = resultats[:limit]
        
        # Construction du XML
        root = ET.Element('top_infractions')
        
        # Ajouter le classement (uniquement nom et nombre d'infractions)
        classement = ET.SubElement(root, 'classement')
        
        for row in resultats:
            etab = ET.SubElement(classement, 'etablissement')
            ET.SubElement(etab, 'nom').text = row['nom_etablissement'] or ''
            ET.SubElement(etab, 'nombre_infractions').text = str(row['nombre_infractions'])
        
        # Convertir en chaîne XML avec formatage
        xml_str = minidom.parseString(ET.tostring(root, encoding='utf-8')).toprettyxml(indent='  ')
        
        # Retourner la réponse XML
        return Response(xml_str, mimetype='application/xml; charset=utf-8')
        
    except Exception as e:
        root = ET.Element('error')
        ET.SubElement(root, 'message').text = str(e)
        xml_str = minidom.parseString(ET.tostring(root, encoding='utf-8')).toprettyxml(indent='  ')
        return Response(xml_str, mimetype='application/xml; charset=utf-8', status=500)
    
@app.route('/api/restaurants', methods=['GET'])
def obtenir_liste_restaurants():
    """
    Service REST qui retourne la liste de tous les restaurants (établissements)
    pour alimenter la liste déroulante.
    
    Retourne:
        JSON avec la liste des noms d'établissements triés alphabétiquement
    """
    try:
        db = get_db()
        cursor = db.cursor()
        
        # Récupérer tous les noms d'établissements uniques, triés alphabétiquement
        cursor.execute("""
            SELECT DISTINCT nom 
            FROM etablissements 
            ORDER BY nom ASC
        """)
        
        resultats = cursor.fetchall()
        restaurants = [row['nom'] for row in resultats]
        
        return jsonify({
            'statut': 'succes',
            'total': len(restaurants),
            'restaurants': restaurants
        }), 200
        
    except sqlite3.Error as e:
        return jsonify({
            'error': 'Erreur base de données',
            'message': str(e)
        }), 500
    except Exception as e:
        return jsonify({
            'error': 'Erreur serveur',
            'message': str(e)
        }), 500


@app.route('/api/restaurants/<path:nom_restaurant>/infractions', methods=['GET'])
def obtenir_infractions_restaurant(nom_restaurant):
    """
    Service REST qui retourne toutes les infractions d'un restaurant spécifique.
    
    Paramètres:
        nom_restaurant: Le nom de l'établissement (dans l'URL)
    
    Retourne:
        JSON avec la liste des infractions et des informations sur l'établissement
    """
    try:
        db = get_db()
        cursor = db.cursor()
        
        # Récupérer les informations de l'établissement
        cursor.execute("""
            SELECT id, nom, proprietaire, adresse, rue, ville
            FROM etablissements
            WHERE nom = ?
        """, (nom_restaurant,))
        
        etablissement = cursor.fetchone()
        
        if not etablissement:
            return jsonify({
                'error': 'Établissement non trouvé',
                'message': f'Aucun établissement trouvé avec le nom "{nom_restaurant}"'
            }), 404
        
        # Récupérer toutes les infractions de cet établissement
        cursor.execute("""
            SELECT 
                c.id,
                c.date_infraction,
                c.description,
                c.montant,
                c.date_jugement
            FROM contraventions c
            WHERE c.etablissement_id = ?
            ORDER BY c.date_infraction DESC
        """, (etablissement['id'],))
        
        infractions = cursor.fetchall()
        
        # Formater les infractions
        liste_infractions = []
        montant_total = 0
        
        for inf in infractions:
            montant = float(inf['montant']) if inf['montant'] else 0
            montant_total += montant
            
            liste_infractions.append({
                'id': inf['id'],
                'date_infraction': inf['date_infraction'],
                'description': inf['description'],
                'montant': montant,
                'date_jugement': inf['date_jugement']
            })
        
        # Préparer la réponse
        response = {
            'statut': 'succes',
            'etablissement': {
                'nom': etablissement['nom'],
                'proprietaire': etablissement['proprietaire'],
                'adresse': etablissement['adresse'],
                'rue': etablissement['rue'],
                'ville': etablissement['ville']
            },
            'statistiques': {
                'total_infractions': len(liste_infractions),
                'montant_total': montant_total,
                'montant_moyen': montant_total / len(liste_infractions) if liste_infractions else 0
            },
            'infractions': liste_infractions
        }
        
        return jsonify(response), 200
        
    except sqlite3.Error as e:
        return jsonify({
            'error': 'Erreur base de données',
            'message': str(e)
        }), 500
    except Exception as e:
        return jsonify({
            'error': 'Erreur serveur',
            'message': str(e)
        }), 500

# ============ C1: SERVICE REST TOP ÉTABLISSEMENTS INFRACTIONS ============

@app.route('/api/top-infractions', methods=['GET'])
def obtenir_top_infractions():
    """
    Service REST qui retourne la liste des établissements ayant commis une ou plusieurs infractions.
    Pour chaque établissement, on indique le nombre d'infractions connues.
    La liste est triée en ordre décroissant du nombre d'infractions.
    
    Paramètres optionnels:
        - limit: nombre maximum de résultats à retourner (ex: ?limit=10)
        - min_infractions: nombre minimum d'infractions (ex: ?min_infractions=5)
    
    Retourne:
        JSON avec la liste des établissements et leur nombre d'infractions
    """
    try:
        db = get_db()
        cursor = db.cursor()
        
        # Récupérer les paramètres optionnels
        limit = request.args.get('limit', type=int)
        min_infractions = request.args.get('min_infractions', type=int)
        
        # Construction de la requête SQL
        query = """
            SELECT 
                e.id,
                e.nom as nom_etablissement,
                e.adresse,
                e.rue,
                e.ville,
                e.proprietaire,
                COUNT(c.id) as nombre_infractions,
                SUM(c.montant) as montant_total,
                MIN(c.date_infraction) as premiere_infraction,
                MAX(c.date_infraction) as derniere_infraction
            FROM etablissements e
            LEFT JOIN contraventions c ON e.id = c.etablissement_id
            GROUP BY e.id
            HAVING COUNT(c.id) > 0
            ORDER BY nombre_infractions DESC, e.nom ASC
        """
        
        params = []
        
        # Appliquer le filtre min_infractions si présent
        if min_infractions:
            # On doit utiliser HAVING pour filtrer après le GROUP BY
            query = query.replace(
                "HAVING COUNT(c.id) > 0",
                f"HAVING COUNT(c.id) >= {min_infractions}"
            )
        
        cursor.execute(query, params)
        resultats = cursor.fetchall()
        
        # Appliquer la limite après récupération (ou on peut le faire dans la requête)
        if limit and limit > 0:
            resultats = resultats[:limit]
        
        # Construire la liste des établissements
        etablissements = []
        for row in resultats:
            etablissements.append({
                'id': row['id'],
                'nom': row['nom_etablissement'],
                'adresse': row['adresse'],
                'rue': row['rue'],
                'ville': row['ville'],
                'proprietaire': row['proprietaire'],
                'nombre_infractions': row['nombre_infractions'],
                'montant_total': float(row['montant_total']) if row['montant_total'] else 0,
                'premiere_infraction': row['premiere_infraction'],
                'derniere_infraction': row['derniere_infraction']
            })
        
        # Calculer les statistiques globales
        total_infractions = sum(e['nombre_infractions'] for e in etablissements)
        moyenne_infractions = total_infractions / len(etablissements) if etablissements else 0
        
        # Préparer la réponse JSON
        response = {
            'statut': 'succes',
            'total_etablissements': len(etablissements),
            'total_infractions': total_infractions,
            'moyenne_infractions': round(moyenne_infractions, 2),
            'classement': etablissements
        }
        
        return jsonify(response), 200
        
    except sqlite3.Error as e:
        return jsonify({
            'error': 'Erreur base de données',
            'message': str(e)
        }), 500
    except Exception as e:
        return jsonify({
            'error': 'Erreur serveur',
            'message': str(e)
        }), 500
    
# ============ D1: SERVICE REST POUR DEMANDE D'INSPECTION ============

# Schéma JSON pour valider les plaintes
plainte_schema = {
    "type": "object",
    "properties": {
        "nom_etablissement": {
            "type": "string",
            "minLength": 1
        },
        "adresse": {
            "type": "string",
            "minLength": 1
        },
        "ville": {
            "type": "string",
            "minLength": 1
        },
        "date_visite": {
            "type": "string",
            "format": "date"
        },
        "client_nom": {
            "type": "string",
            "minLength": 1
        },
        "client_prenom": {
            "type": "string",
            "minLength": 1
        },
        "description": {
            "type": "string",
            "minLength": 1
        }
    },
    "required": [
        "nom_etablissement",
        "adresse",
        "ville",
        "date_visite",
        "client_nom",
        "client_prenom",
        "description"
    ]
}

@app.route('/api/plaintes', methods=['POST'])
def creer_plainte():
    """
    Service REST pour créer une demande d'inspection.
    """
    try:
        # Récupérer les données JSON
        data = request.get_json()
        
        if not data:
            return jsonify({'error': 'Données manquantes'}), 400
        
        # Valider avec le schéma JSON
        try:
            validate(instance=data, schema=plainte_schema)
        except ValidationError as e:
            return jsonify({
                'error': 'Validation échouée',
                'message': e.message
            }), 400
        
        # Insérer dans la base de données
        conn = get_db()
        cursor = conn.cursor()
        
        cursor.execute("""
            INSERT INTO plaintes (
                nom_etablissement, 
                adresse, 
                ville, 
                date_visite, 
                client_nom, 
                client_prenom, 
                description
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            data['nom_etablissement'],
            data['adresse'],
            data['ville'],
            data['date_visite'],
            data['client_nom'],
            data['client_prenom'],
            data['description']
        ))
        
        conn.commit()
        plainte_id = cursor.lastrowid
        conn.close()
        
        return jsonify({
            'statut': 'succes',
            'message': 'Demande d\'inspection créée avec succès',
            'id': plainte_id
        }), 201
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/plaintes', methods=['GET'])
def lister_plaintes():
    """Service pour lister toutes les plaintes"""
    try:
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT id, nom_etablissement, adresse, ville, date_visite, 
                   client_nom, client_prenom, description
            FROM plaintes
            ORDER BY id DESC
        """)
        plaintes = [dict(row) for row in cursor.fetchall()]
        conn.close()
        
        return jsonify({
            'statut': 'succes',
            'total': len(plaintes),
            'plaintes': plaintes
        }), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# ============ D2: SERVICE REST POUR SUPPRIMER UNE DEMANDE D'INSPECTION ============

@app.route('/api/plaintes/<int:plainte_id>', methods=['DELETE'])
def supprimer_plainte(plainte_id):
    """
    Service REST pour supprimer une demande d'inspection.
    DELETE /api/plaintes/{id}
    """
    try:
        conn = get_db()
        cursor = conn.cursor()
        
        # Vérifier si la plainte existe
        cursor.execute("SELECT id FROM plaintes WHERE id = ?", (plainte_id,))
        plainte = cursor.fetchone()
        
        if not plainte:
            return jsonify({
                'error': 'Plainte non trouvée',
                'message': f'Aucune plainte avec l\'ID {plainte_id}'
            }), 404
        
        # Supprimer la plainte
        cursor.execute("DELETE FROM plaintes WHERE id = ?", (plainte_id,))
        conn.commit()
        conn.close()
        
        return jsonify({
            'statut': 'succes',
            'message': f'Plainte {plainte_id} supprimée avec succès',
            'id_supprime': plainte_id
        }), 200
        
    except Exception as e:
        return jsonify({
            'error': 'Erreur serveur',
            'message': str(e)
        }), 500

@app.route('/plainte')
def page_plainte():
    """Page HTML pour soumettre une plainte"""
    return render_template('plainte.html')
        
@app.route('/doc')
def doc():
    """Page de documentation RAML"""
    return render_template('doc.html')
    

# Route temporaire pour /inscription (à développer plus tard)
@app.route('/inscription')
def inscription():
    return render_template('base.html')

# Route temporaire pour /profil (à développer plus tard)
@app.route('/profil')
def profil():
    return render_template('base.html')

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(debug=False, host='0.0.0.0', port=port)
else:
    # Pour gunicorn (production)
    pass