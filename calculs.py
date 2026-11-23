import pandas as pd
from sqlalchemy import create_engine
import numpy as np
from models import DATABASE_URL

# Création du moteur de base de données
engine = create_engine(DATABASE_URL)

def get_produits():
    """Récupère la liste des produits depuis PostgreSQL"""
    return pd.read_sql("SELECT * FROM produit", engine)

def get_mouvements():
    """Récupère tous les mouvements depuis PostgreSQL"""
    return pd.read_sql("SELECT * FROM mouvement", engine)

def calculer_stock_courant(id_produit):
    """Calcule le stock actuel : Stock initial + Entrées - Sorties ± Corrections"""
    df_p = get_produits()
    df_m = get_mouvements()
    
    produit = df_p[df_p['id_produit'] == id_produit].iloc[0]
    stock = float(produit['stock_initial'])
    
    mouvements_produit = df_m[df_m['id_produit'] == id_produit]
    
    for _, mvt in mouvements_produit.iterrows():
        if mvt['type_mouvement'] == 'ENTREE':
            stock += float(mvt['quantite'])
        elif mvt['type_mouvement'] == 'SORTIE':
            stock -= float(mvt['quantite'])
        elif mvt['type_mouvement'] == 'CORRECTION':
            stock += float(mvt['quantite']) # La correction peut être positive ou négative
            
    return stock

def calculer_seuil(id_produit, periode_jours=30):
    """
    Calcule le seuil de réapprovisionnement.
    Formule : (Conso Moyenne Journalière * Délai Fournisseur) + (Conso Moyenne Journalière * 2)
    """
    df_p = get_produits()
    df_m = get_mouvements()
    
    produit = df_p[df_p['id_produit'] == id_produit].iloc[0]
    delai = int(produit['delai_fournisseur_jours'])
    
    # Filtrer les mouvements de type SORTIE pour ce produit
    sorties = df_m[(df_m['id_produit'] == id_produit) & (df_m['type_mouvement'] == 'SORTIE')].copy()
    
    if sorties.empty:
        return 0.0, 0.0 # Pas de consommation, pas de seuil
        
    # Convertir la date en format datetime
    sorties['date_mouvement'] = pd.to_datetime(sorties['date_mouvement'])
    
    # Trouver la date la plus récente dans l'historique
    date_fin = sorties['date_mouvement'].max()
    date_debut = date_fin - pd.Timedelta(days=periode_jours)
    
    # Filtrer sur la période d'observation (30 derniers jours)
    sorties_periode = sorties[(sorties['date_mouvement'] >= date_debut) & (sorties['date_mouvement'] <= date_fin)]
    
    # Somme totale sortie sur la période
    total_sorties = sorties_periode['quantite'].sum()
    
    # Consommation moyenne journalière (sur 30 jours)
    conso_moyenne = total_sorties / periode_jours
    
    # Calcul du seuil
    stock_securite = conso_moyenne * 2
    seuil = (conso_moyenne * delai) + stock_securite
    
    return round(seuil, 2), round(conso_moyenne, 2)
def detecter_anomalies(id_produit, periode_jours=30):
    """
    Détecte les mouvements de consommation anormaux.
    Règle : Une consommation journalière > Moyenne + (2 * Ecart-type) est une anomalie.
    """
    df_m = get_mouvements()
    
    # On ne garde que les sorties de ce produit
    sorties = df_m[(df_m['id_produit'] == id_produit) & (df_m['type_mouvement'] == 'SORTIE')].copy()
    
    if sorties.empty:
        return []
        
    sorties['date_mouvement'] = pd.to_datetime(sorties['date_mouvement'])
    
    # Agrégation par jour (si plusieurs sorties le même jour, on les additionne)
    conso_journaliere = sorties.groupby('date_mouvement')['quantite'].sum().reset_index()
    
    # On garde les 30 derniers jours pour la référence
    date_fin = conso_journaliere['date_mouvement'].max()
    date_debut = date_fin - pd.Timedelta(days=periode_jours)
    conso_periode = conso_journaliere[conso_journaliere['date_mouvement'] >= date_debut]
    
    if len(conso_periode) < 2:
        return []
        
    moyenne = conso_periode['quantite'].mean()
    ecart_type = conso_periode['quantite'].std()
    seuil_anomalie = moyenne + (2 * ecart_type)
    
    # On cherche les jours qui dépassent ce seuil
    anomalies = conso_periode[conso_periode['quantite'] > seuil_anomalie]
    
    resultats = []
    for _, row in anomalies.iterrows():
        resultats.append({
            "date": row['date_mouvement'].strftime('%Y-%m-%d'),
            "quantite": row['quantite'],
            "seuil_statistique": round(seuil_anomalie, 2)
        })
        
    return resultats

def calculer_moyenne_mobile(id_produit, fenetre=7):
    """
    Calcule la prévision de consommation via une moyenne mobile sur les 7 derniers jours.
    """
    df_m = get_mouvements()
    sorties = df_m[(df_m['id_produit'] == id_produit) & (df_m['type_mouvement'] == 'SORTIE')].copy()
    
    if sorties.empty:
        return 0.0
        
    sorties['date_mouvement'] = pd.to_datetime(sorties['date_mouvement'])
    
    # Création d'une série temporelle continue (pour inclure les jours à 0)
    serie = sorties.groupby('date_mouvement')['quantite'].sum()
    idx_complet = pd.date_range(start=serie.index.min(), end=serie.index.max())
    serie_complete = serie.reindex(idx_complet, fill_value=0)
    
    # Moyenne mobile sur les 7 derniers jours
    if len(serie_complete) >= fenetre:
        moyenne_mobile = serie_complete.tail(fenetre).mean()
    else:
        moyenne_mobile = serie_complete.mean()
        
    return round(moyenne_mobile, 2)

def calculer_mae(id_produit, periode_test=14, fenetre=7):
    """
    Calcule l'Erreur Absolue Moyenne (MAE) entre la prévision (moyenne mobile) 
    et la réalité sur une période de test.
    """
    df_m = get_mouvements()
    sorties = df_m[(df_m['id_produit'] == id_produit) & (df_m['type_mouvement'] == 'SORTIE')].copy()
    
    if sorties.empty or len(sorties) < (periode_test + fenetre):
        return None
        
    sorties['date_mouvement'] = pd.to_datetime(sorties['date_mouvement'])
    
    serie = sorties.groupby('date_mouvement')['quantite'].sum()
    idx_complet = pd.date_range(start=serie.index.min(), end=serie.index.max())
    serie_complete = serie.reindex(idx_complet, fill_value=0)
    
    # On sépare l'historique (entrainement) et la période de test (les derniers jours)
    historique = serie_complete.iloc[:-(periode_test)]
    test = serie_complete.iloc[-(periode_test):]
    
    erreurs = []
    # On simule une prévision jour après jour
    for i in range(len(test)):
        # La prévision est la moyenne des 7 jours précédant le jour testé
        jours_precedents = historique.tail(fenetre)
        if len(jours_precedents) > 0:
            prevision = jours_precedents.mean()
        else:
            prevision = 0
            
        reel = test.iloc[i]
        erreurs.append(abs(reel - prevision))
        
        # On ajoute le jour réel à l'historique pour le jour suivant
        historique = pd.concat([historique, pd.Series([reel], index=[test.index[i]])])
        
    mae = np.mean(erreurs)
    return round(mae, 2)

# --- Script de test pour vérifier nos calculs ---
if __name__ == "__main__":
    df_produits = get_produits()
    
    print("=== SCAN DES ANOMALIES SUR TOUS LES PRODUITS ===")
    total_anomalies = 0
    
    for index, row in df_produits.iterrows():
        id_p = row['id_produit']
        nom_p = row['nom']
        
        anomalies = detecter_anomalies(id_p)
        if len(anomalies) > 0:
            total_anomalies += len(anomalies)
            print(f"\n⚠️ {nom_p} : {len(anomalies)} anomalie(s) détectée(s) !")
            for a in anomalies:
                print(f"   - {a['date']} : Qte {a['quantite']} (Seuil: {a['seuil_statistique']})")
                
    if total_anomalies == 0:
        print("\nAucune anomalie trouvée. (Le hasard a fait qu'aucun jour ne dépasse Moyenne + 2*Ecart-type).")
    else:
        print(f"\nTotal : {total_anomalies} anomalies trouvées dans la base.")