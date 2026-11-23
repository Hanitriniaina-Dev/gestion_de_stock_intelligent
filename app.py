import streamlit as st
import pandas as pd
import numpy as np
from datetime import datetime
import requests
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from models import DATABASE_URL, Produit, Mouvement, Alerte
import calculs 

# Configuration de la page Streamlit
st.set_page_config(page_title="Suivi des Stocks", page_icon="📦", layout="wide")

# Connexion à la base de données
engine = create_engine(DATABASE_URL)
Session = sessionmaker(bind=engine)
session = Session()

# --- MENU LATÉRAL ---
st.sidebar.title("Navigation")
menu = st.sidebar.radio("Aller à :", ["Tableau de bord", "Produits", "Mouvements", "Analyse / Prévision", "Alertes"])

# ==========================================
# 1. TABLEAU DE BORD
# ==========================================
if menu == "Tableau de bord":
    st.title("📦 Tableau de bord")
    st.markdown("Vue d'ensemble de votre stock.")
    
    df_produits = calculs.get_produits()
    
    # Calcul des métriques
    produits_critiques = []
    for _, row in df_produits.iterrows():
        stock = calculs.calculer_stock_courant(row['id_produit'])
        seuil, _ = calculs.calculer_seuil(row['id_produit'])
        if stock <= seuil:
            produits_critiques.append((row['nom'], stock, seuil))
            
    # Affichage des indicateurs
    col1, col2, col3 = st.columns(3)
    col1.metric("Nombre de produits suivis", len(df_produits))
    col2.metric("Produits en situation critique", len(produits_critiques), delta="-Attention" if produits_critiques else "Tout va bien", delta_color="inverse")
    
    # Alertes récentes
    df_alertes = pd.read_sql("SELECT * FROM alerte ORDER BY date_generation DESC LIMIT 5", engine)
    col3.metric("Alertes récentes (5 max)", len(df_alertes))
    
    st.divider()
    
    # Tableau des produits critiques
    st.subheader("⚠️ Produits nécessitant un réapprovisionnement")
    if produits_critiques:
        df_crit = pd.DataFrame(produits_critiques, columns=["Produit", "Stock Actuel", "Seuil"])
        st.dataframe(df_crit, use_container_width=True)
    else:
        st.success("Aucun produit n'est actuellement en situation critique.")

# ==========================================
# 2. PRODUITS
# ==========================================
elif menu == "Produits":
    st.title("📋 Référentiel des Produits")
    df_produits = calculs.get_produits()
    
    # Ajout du stock courant pour l'affichage
    df_produits['stock_courant'] = df_produits['id_produit'].apply(calculs.calculer_stock_courant)
    
    st.dataframe(df_produits[['reference', 'nom', 'unite', 'stock_initial', 'stock_courant', 'delai_fournisseur_jours']], use_container_width=True)

# ==========================================
# 3. MOUVEMENTS
# ==========================================
elif menu == "Mouvements":
    st.title("🔄 Enregistrement des Mouvements")
    
    df_produits = calculs.get_produits()
    liste_produits = {f"{row['reference']} - {row['nom']}": row['id_produit'] for _, row in df_produits.iterrows()}
    
    with st.form("form_mouvement"):
        st.subheader("Nouveau mouvement")
        produit_choisi = st.selectbox("Produit", list(liste_produits.keys()))
        type_mvt = st.selectbox("Type de mouvement", ["ENTREE", "SORTIE", "CORRECTION"])
        quantite = st.number_input("Quantité", min_value=0.01, step=1.0)
        date_mvt = st.date_input("Date", datetime.today())
        commentaire = st.text_input("Commentaire (optionnel)")
        
        submit = st.form_submit_button("Valider le mouvement")
        
        if submit:
            id_produit = liste_produits[produit_choisi]
            
            # Contrôle de cohérence (F03) : empêcher stock négatif
            if type_mvt == "SORTIE":
                stock_actuel = calculs.calculer_stock_courant(id_produit)
                if stock_actuel - quantite < 0:
                    st.error(f"❌ Erreur : Stock insuffisant ! Stock actuel : {stock_actuel}")
                else:
                    nouveau_mvt = Mouvement(id_produit=id_produit, date_mouvement=date_mvt, type_mouvement=type_mvt, quantite=quantite, commentaire=commentaire)
                    session.add(nouveau_mvt)
                    session.commit()
                                        # ... (après session.commit())
                    # --- APPEL AU WEBHOOK N8N ---
                    try:
                        url_webhook = "http://localhost:5678/webhook/alerte-mouvement" 
                        payload = {"id_produit": id_produit, "action": type_mvt, "quantite": quantite}
                        requests.post(url_webhook, json=payload, timeout=2)
                        st.toast("n8n a été notifié pour vérification !")
                    except Exception as e:
                        st.toast(f"n8n non joignable (normal si le workflow n'est pas actif)", icon="⚠️")
                    # ----------------------------
                    st.success("✅ Mouvement enregistré avec succès !")
                    st.rerun()
            else:
                nouveau_mvt = Mouvement(id_produit=id_produit, date_mouvement=date_mvt, type_mouvement=type_mvt, quantite=quantite, commentaire=commentaire)
                session.add(nouveau_mvt)
                session.commit()
                                # ... (après session.commit())
                # --- APPEL AU WEBHOOK N8N ---
                try:
                    url_webhook = "http://localhost:5678/webhook-test/alerte-mouvement" # Remplace par ton URL si différente
                    payload = {"id_produit": id_produit, "action": type_mvt, "quantite": quantite}
                    requests.post(url_webhook, json=payload, timeout=2)
                    st.toast("n8n a été notifié pour vérification !")
                except Exception as e:
                    st.toast(f"n8n non joignable (normal si le workflow n'est pas actif)", icon="⚠️")
                # ----------------------------
                st.success("✅ Mouvement enregistré avec succès !")
                st.rerun()
                
    st.divider()
    st.subheader("Historique récent")
    df_mvts = pd.read_sql("SELECT m.id_mouvement, p.nom, m.date_mouvement, m.type_mouvement, m.quantite, m.commentaire FROM mouvement m JOIN produit p ON m.id_produit = p.id_produit ORDER BY m.date_mouvement DESC LIMIT 20", engine)
    st.dataframe(df_mvts, use_container_width=True)

# ==========================================
# 4. ANALYSE / PRÉVISION
# ==========================================
elif menu == "Analyse / Prévision":
    st.title("📈 Analyse et Prévision")
    
    df_produits = calculs.get_produits()
    liste_produits = {f"{row['reference']} - {row['nom']}": row['id_produit'] for _, row in df_produits.iterrows()}
    
    produit_analyse = st.selectbox("Sélectionnez un produit à analyser", list(liste_produits.keys()))
    id_produit = liste_produits[produit_analyse]
    
    # Calculs
    stock = calculs.calculer_stock_courant(id_produit)
    seuil_fixe, conso_moy = calculs.calculer_seuil(id_produit)
    mm = calculs.calculer_moyenne_mobile(id_produit)
    mae = calculs.calculer_mae(id_produit)
    
    col1, col2, col3 = st.columns(3)
    col1.metric("Stock Actuel", stock)
    col2.metric("Seuil Fixe (30j)", seuil_fixe)
    col3.metric("Prévision (Moyenne Mobile 7j)", f"{mm} / jour")
    
    if mae is not None:
        st.info(f"📊 Erreur Absolue Moyenne (MAE) de la prévision : {mae}")
    
    st.divider()
    st.subheader("Graphique de consommation (30 derniers jours)")
    
    # Récupération des données pour le graphique
    df_m = calculs.get_mouvements()
    sorties = df_m[(df_m['id_produit'] == id_produit) & (df_m['type_mouvement'] == 'SORTIE')].copy()
    if not sorties.empty:
        sorties['date_mouvement'] = pd.to_datetime(sorties['date_mouvement'])
        graph_data = sorties.groupby('date_mouvement')['quantite'].sum().reset_index()
        # On garde les 30 derniers jours
        graph_data = graph_data.tail(30)
        
        # Affichage du graphique
        st.line_chart(graph_data.set_index('date_mouvement')['quantite'])
    else:
        st.warning("Aucune sortie enregistrée pour ce produit.")

# ==========================================
# 5. ALERTES
# ==========================================
elif menu == "Alertes":
    st.title("🚨 Gestion des Alertes")
    
    df_alertes = pd.read_sql("SELECT a.id_alerte, p.nom, a.date_generation, a.type_alerte, a.stock_constate, a.seuil_calcule, a.quantite_proposee, a.statut_traitement FROM alerte a JOIN produit p ON a.id_produit = p.id_produit ORDER BY a.date_generation DESC", engine)
    
    if df_alertes.empty:
        st.success("Aucune alerte enregistrée pour le moment.")
    else:
        # Affichage des alertes non traitées
        st.subheader("Alertes de stock critique")
        st.dataframe(df_alertes, use_container_width=True)
        
        # Filtre des alertes
        st.subheader("Filtrer les alertes")
        alerte_selectionnee = st.selectbox("Choisir une alerte pour la marquer comme traitée", df_alertes['id_alerte'])
        
        if st.button("Marquer comme TRAITÉE"):
            alerte = session.query(Alerte).filter(Alerte.id_alerte == alerte_selectionnee).first()
            if alerte:
                alerte.statut_traitement = "TRAITE"
                session.commit()
                st.success("Alerte mise à jour !")
                st.rerun()