import streamlit as st
import pandas as pd
import numpy as np
from datetime import datetime
import requests
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from models import DATABASE_URL, Produit, Mouvement, Alerte
import calculs

# ============================================================
# CONFIGURATION DE LA PAGE
# ============================================================
st.set_page_config(
    page_title="Suivi des Stocks",
    page_icon="📦",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ============================================================
# CSS PERSONNALISÉ — INSPIRATION BOOTSTRAP + SIDEBAR ADMIN
# ============================================================
st.markdown("""
<style>
    /* ---------- Typographie ---------- */
    html, body, [class*="css"] {
        font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto,
                     "Helvetica Neue", Arial, "Noto Sans", sans-serif;
        color: #212529;
    }
    h1, h2, h3, h4, h5, h6 {
        font-weight: 600;
        letter-spacing: -0.02em;
        color: #1a1d21;
    }
    h1 { font-size: 2rem; margin-bottom: 0.5rem; }
    h2 { font-size: 1.5rem; margin-top: 1.5rem; margin-bottom: 0.75rem; }
    h3 { font-size: 1.25rem; margin-top: 1.25rem; margin-bottom: 0.5rem; }

    /* ---------- Conteneur principal ---------- */
    .block-container {
        padding-top: 2rem;
        padding-bottom: 3rem;
        max-width: 1400px;
    }

    /* ---------- SIDEBAR ADMIN ---------- */
    section[data-testid="stSidebar"] {
        background: linear-gradient(180deg, #0d6efd 0%, #0a58ca 100%);
    }
    section[data-testid="stSidebar"] * {
        color: #ffffff !important;
    }

    /* Marque / logo en haut de sidebar */
    .admin-brand {
        display: flex;
        align-items: center;
        gap: 0.75rem;
        padding: 1.25rem 1rem 1rem 1rem;
        margin-bottom: 0.5rem;
        border-bottom: 1px solid rgba(255, 255, 255, 0.2);
    }
    .admin-brand .brand-icon {
        width: 42px;
        height: 42px;
        display: flex;
        align-items: center;
        justify-content: center;
        background: rgba(255, 255, 255, 0.2);
        border-radius: 0.5rem;
        font-size: 1.5rem;
        flex-shrink: 0;
    }
    .admin-brand .brand-text {
        display: flex;
        flex-direction: column;
        line-height: 1.15;
    }
    .admin-brand .brand-title {
        font-size: 1rem;
        font-weight: 700;
        letter-spacing: -0.01em;
    }
    .admin-brand .brand-subtitle {
        font-size: 0.75rem;
        opacity: 0.85;
        text-transform: uppercase;
        letter-spacing: 0.05em;
    }

    /* Étiquette de section dans la sidebar */
    .sidebar-section {
        font-size: 0.7rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.1em;
        opacity: 0.75;
        padding: 1rem 1rem 0.25rem 1rem;
        text-align: left;
    }

    /* ---------- MENU SIDEBAR : boutons personnalisés alignés à gauche ---------- */
    section[data-testid="stSidebar"] .stButton {
        margin: 0 0.5rem 0.15rem 0.5rem;
    }
    section[data-testid="stSidebar"] .stButton > button {
        width: 100%;
        text-align: left !important;
        justify-content: flex-start !important;
        background: transparent !important;
        color: #ffffff !important;
        border: 1px solid transparent !important;
        border-radius: 0.5rem !important;
        padding: 0.65rem 0.85rem !important;
        font-size: 0.95rem !important;
        font-weight: 500 !important;
        box-shadow: none !important;
        transition: background 0.2s ease, transform 0.15s ease !important;
    }
    section[data-testid="stSidebar"] .stButton > button > div {
        justify-content: flex-start !important;
        text-align: left !important;
        width: 100%;
    }
    section[data-testid="stSidebar"] .stButton > button p {
        text-align: left !important;
        width: 100%;
    }
    section[data-testid="stSidebar"] .stButton > button:hover {
        background: rgba(255, 255, 255, 0.15) !important;
        transform: translateX(2px);
    }
    section[data-testid="stSidebar"] .stButton > button:focus {
        box-shadow: none !important;
        outline: none !important;
    }

    /* Pied de sidebar */
    .sidebar-footer {
        padding: 1rem;
        margin-top: 1rem;
        border-top: 1px solid rgba(255, 255, 255, 0.2);
        font-size: 0.8rem;
        opacity: 0.75;
        text-align: left;
    }

    /* ---------- Métriques (cartes Bootstrap) ---------- */
    div[data-testid="stMetric"] {
        background: #ffffff;
        border: 1px solid #e9ecef;
        border-radius: 0.75rem;
        padding: 1.25rem 1.5rem;
        box-shadow: 0 0.125rem 0.25rem rgba(0, 0, 0, 0.05);
        transition: box-shadow 0.2s ease, transform 0.2s ease;
    }
    div[data-testid="stMetric"]:hover {
        box-shadow: 0 0.5rem 1rem rgba(0, 0, 0, 0.08);
        transform: translateY(-2px);
    }
    div[data-testid="stMetric"] label {
        font-size: 0.85rem;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        color: #6c757d !important;
    }
    div[data-testid="stMetric"] div[data-testid="stMetricValue"] {
        font-size: 2rem;
        font-weight: 700;
        color: #0d6efd;
    }

    /* ---------- Boutons (contenu principal) ---------- */
    .stButton > button,
    .stFormSubmitButton > button {
        background: #0d6efd;
        color: #ffffff;
        border: 1px solid #0d6efd;
        border-radius: 0.5rem;
        padding: 0.55rem 1.25rem;
        font-weight: 600;
        font-size: 0.95rem;
        transition: all 0.2s ease;
        box-shadow: 0 0.125rem 0.25rem rgba(13, 110, 253, 0.2);
    }
    .stButton > button:hover,
    .stFormSubmitButton > button:hover {
        background: #0b5ed7;
        border-color: #0a58ca;
        box-shadow: 0 0.25rem 0.5rem rgba(13, 110, 253, 0.3);
        transform: translateY(-1px);
    }
    .stButton > button:active,
    .stFormSubmitButton > button:active {
        transform: translateY(0);
    }

    /* ---------- Champs de formulaire ---------- */
    .stTextInput > div > div > input,
    .stNumberInput > div > div > input,
    .stDateInput > div > div > input,
    .stSelectbox > div > div > div {
        border-radius: 0.5rem !important;
        border: 1px solid #ced4da !important;
        padding: 0.5rem 0.75rem !important;
        font-size: 0.95rem !important;
        transition: border-color 0.2s ease, box-shadow 0.2s ease;
    }
    .stTextInput > div > div > input:focus,
    .stNumberInput > div > div > input:focus,
    .stDateInput > div > div > input:focus,
    .stSelectbox > div > div > div:focus-within {
        border-color: #86b7fe !important;
        box-shadow: 0 0 0 0.25rem rgba(13, 110, 253, 0.25) !important;
    }

    /* ---------- Formulaires (cartes) ---------- */
    div[data-testid="stForm"] {
        background: #ffffff;
        border: 1px solid #e9ecef;
        border-radius: 0.75rem;
        padding: 1.75rem;
        box-shadow: 0 0.125rem 0.25rem rgba(0, 0, 0, 0.05);
    }

    /* ---------- Tableaux (DataFrame) ---------- */
    div[data-testid="stDataFrame"] {
        border: 1px solid #e9ecef;
        border-radius: 0.75rem;
        overflow: hidden;
        box-shadow: 0 0.125rem 0.25rem rgba(0, 0, 0, 0.05);
    }
    /* En-têtes de colonnes en texte normal (non gras, non majuscule) */
    div[data-testid="stDataFrame"] thead th,
    div[data-testid="stDataFrame"] [role="columnheader"],
    div[data-testid="stDataFrame"] [role="columnheader"] * {
        font-weight: 400 !important;
        text-transform: none !important;
        letter-spacing: normal !important;
        font-size: 0.9rem !important;
        color: #212529 !important;
    }

    /* ---------- Alertes ---------- */
    div[data-testid="stAlert"] {
        border-radius: 0.5rem;
        border-left: 4px solid;
        padding: 1rem 1.25rem;
        font-size: 0.95rem;
    }

    /* ---------- Séparateurs ---------- */
    hr {
        border: none;
        border-top: 1px solid #e9ecef;
        margin: 2rem 0;
    }

    /* ---------- Sous-titres avec accent ---------- */
    .section-title {
        display: flex;
        align-items: center;
        gap: 0.5rem;
        font-size: 1.25rem;
        font-weight: 600;
        color: #1a1d21;
        margin: 1.5rem 0 1rem 0;
        padding-left: 0.75rem;
        border-left: 4px solid #0d6efd;
    }

    /* ---------- En-tête de page RÉDUIT ---------- */
    .page-header {
        background: linear-gradient(135deg, #0d6efd 0%, #0a58ca 100%);
        color: #ffffff;
        padding: 0.85rem 1.25rem;
        border-radius: 0.5rem;
        margin-bottom: 0.85rem;
        box-shadow: 0 0.25rem 0.5rem rgba(13, 110, 253, 0.2);
    }
    .page-header h1 {
        color: #ffffff !important;
        margin: 0;
        font-size: 1.15rem !important;
        font-weight: 600;
    }
    .page-header p {
        margin: 0.15rem 0 0 0;
        opacity: 0.9;
        font-size: 0.78rem !important;
    }
</style>
""", unsafe_allow_html=True)

# ============================================================
# CONNEXION À LA BASE DE DONNÉES
# ============================================================
engine = create_engine(DATABASE_URL)
Session = sessionmaker(bind=engine)
session = Session()

# ============================================================
# SIDEBAR ADMIN — menu par boutons alignés à gauche
# ============================================================
if "menu_actif" not in st.session_state:
    st.session_state.menu_actif = "Tableau de bord"

MENUS = ["Tableau de bord", "Produits", "Mouvements", "Analyse / Prévision", "Alertes"]

with st.sidebar:
    # Marque / logo
    st.markdown("""
        <div class="admin-brand">
            <div class="brand-icon">📦</div>
            <div class="brand-text">
                <span class="brand-title">StockAdmin</span>
                <span class="brand-subtitle">Gestion des stocks</span>
            </div>
        </div>
    """, unsafe_allow_html=True)

    # Étiquette de section
    st.markdown('<div class="sidebar-section">Menu principal</div>', unsafe_allow_html=True)

    # Menu par boutons (pas de radio bouton), alignés à gauche
    for item in MENUS:
        if item == st.session_state.menu_actif:
            st.markdown(
                f'<style>section[data-testid="stSidebar"] .stButton > button[key="btn_{item}"]'
                f'{{background: rgba(255,255,255,0.25) !important;'
                f'font-weight: 600 !important;'
                f'box-shadow: inset 3px 0 0 #ffffff !important;}}</style>',
                unsafe_allow_html=True
            )
        if st.button(item, key=f"btn_{item}", use_container_width=True):
            st.session_state.menu_actif = item
            st.rerun()

    # Pied de sidebar — version uniquement
    st.markdown("""
        <div class="sidebar-footer">
            v1.0 — Connecté à la base
        </div>
    """, unsafe_allow_html=True)

menu = st.session_state.menu_actif

# ============================================================
# 1. TABLEAU DE BORD
# ============================================================
if menu == "Tableau de bord":
    st.markdown("""
        <div class="page-header">
            <h1>📦 Tableau de bord</h1>
            <p>Vue d'ensemble de votre stock en temps réel.</p>
        </div>
    """, unsafe_allow_html=True)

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
    col2.metric(
        "Produits en situation critique",
        len(produits_critiques),
        delta="-Attention" if produits_critiques else "Tout va bien",
        delta_color="inverse"
    )

    # Alertes récentes
    df_alertes = pd.read_sql(
        "SELECT * FROM alerte ORDER BY date_generation DESC LIMIT 5", engine
    )
    col3.metric("Alertes récentes (5 max)", len(df_alertes))

    st.divider()

    # Tableau des produits critiques
    st.markdown('<div class="section-title">⚠️ Produits nécessitant un réapprovisionnement</div>',
                unsafe_allow_html=True)
    if produits_critiques:
        df_crit = pd.DataFrame(produits_critiques, columns=["Produit", "Stock Actuel", "Seuil"])
        st.dataframe(df_crit, use_container_width=True)
    else:
        st.success("Aucun produit n'est actuellement en situation critique.")

# ============================================================
# 2. PRODUITS
# ============================================================
elif menu == "Produits":
    st.markdown("""
        <div class="page-header">
            <h1>📋 Référentiel des Produits</h1>
            <p>Liste complète des produits suivis et de leur stock courant.</p>
        </div>
    """, unsafe_allow_html=True)

    df_produits = calculs.get_produits()

    # Ajout du stock courant pour l'affichage
    df_produits['stock_courant'] = df_produits['id_produit'].apply(calculs.calculer_stock_courant)

    # Renommage des colonnes pour affichage (texte normal lisible)
    df_affichage = df_produits[['reference', 'nom', 'unite', 'stock_initial',
                                 'stock_courant', 'delai_fournisseur_jours']].rename(columns={
        'reference': 'Référence',
        'nom': 'Nom',
        'unite': 'Unité',
        'stock_initial': 'Stock initial',
        'stock_courant': 'Stock courant',
        'delai_fournisseur_jours': 'Délai fournisseur (jours)',
    })
    st.dataframe(df_affichage, use_container_width=True)

# ============================================================
# 3. MOUVEMENTS
# ============================================================
elif menu == "Mouvements":
    st.markdown("""
        <div class="page-header">
            <h1>🔄 Enregistrement des Mouvements</h1>
            <p>Saisissez les entrées, sorties et corrections de stock.</p>
        </div>
    """, unsafe_allow_html=True)

    df_produits = calculs.get_produits()
    liste_produits = {
        f"{row['reference']} - {row['nom']}": row['id_produit']
        for _, row in df_produits.iterrows()
    }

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
                    nouveau_mvt = Mouvement(
                        id_produit=id_produit,
                        date_mouvement=date_mvt,
                        type_mouvement=type_mvt,
                        quantite=quantite,
                        commentaire=commentaire
                    )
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
                nouveau_mvt = Mouvement(
                    id_produit=id_produit,
                    date_mouvement=date_mvt,
                    type_mouvement=type_mvt,
                    quantite=quantite,
                    commentaire=commentaire
                )
                session.add(nouveau_mvt)
                session.commit()
                # ... (après session.commit())
                # --- APPEL AU WEBHOOK N8N ---
                try:
                    url_webhook = "http://localhost:5678/webhook-test/alerte-mouvement"
                    payload = {"id_produit": id_produit, "action": type_mvt, "quantite": quantite}
                    requests.post(url_webhook, json=payload, timeout=2)
                    st.toast("n8n a été notifié pour vérification !")
                except Exception as e:
                    st.toast(f"n8n non joignable (normal si le workflow n'est pas actif)", icon="⚠️")
                # ----------------------------
                st.success("✅ Mouvement enregistré avec succès !")
                st.rerun()

    st.divider()
    st.markdown('<div class="section-title">Historique récent</div>', unsafe_allow_html=True)
    df_mvts = pd.read_sql(
        "SELECT m.id_mouvement, p.nom, m.date_mouvement, m.type_mouvement, "
        "m.quantite, m.commentaire FROM mouvement m "
        "JOIN produit p ON m.id_produit = p.id_produit "
        "ORDER BY m.date_mouvement DESC LIMIT 20",
        engine
    )
    # Renommage des colonnes pour affichage
    df_mvts_affichage = df_mvts.rename(columns={
        'id_mouvement': 'ID mouvement',
        'nom': 'Produit',
        'date_mouvement': 'Date',
        'type_mouvement': 'Type',
        'quantite': 'Quantité',
        'commentaire': 'Commentaire',
    })
    st.dataframe(df_mvts_affichage, use_container_width=True)

# ============================================================
# 4. ANALYSE / PRÉVISION
# ============================================================
elif menu == "Analyse / Prévision":
    st.markdown("""
        <div class="page-header">
            <h1>📈 Analyse et Prévision</h1>
            <p>Suivi de la consommation et estimation des besoins futurs.</p>
        </div>
    """, unsafe_allow_html=True)

    df_produits = calculs.get_produits()
    liste_produits = {
        f"{row['reference']} - {row['nom']}": row['id_produit']
        for _, row in df_produits.iterrows()
    }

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
    st.markdown('<div class="section-title">Graphique de consommation (30 derniers jours)</div>',
                unsafe_allow_html=True)

    # Récupération des données pour le graphique
    df_m = calculs.get_mouvements()
    sorties = df_m[(df_m['id_produit'] == id_produit) &
                   (df_m['type_mouvement'] == 'SORTIE')].copy()
    if not sorties.empty:
        sorties['date_mouvement'] = pd.to_datetime(sorties['date_mouvement'])
        graph_data = sorties.groupby('date_mouvement')['quantite'].sum().reset_index()
        # On garde les 30 derniers jours
        graph_data = graph_data.tail(30)

        # Affichage du graphique
        st.line_chart(graph_data.set_index('date_mouvement')['quantite'])
    else:
        st.warning("Aucune sortie enregistrée pour ce produit.")

# ============================================================
# 5. ALERTES
# ============================================================
elif menu == "Alertes":
    st.markdown("""
        <div class="page-header">
            <h1>🚨 Gestion des Alertes</h1>
            <p>Suivi et traitement des alertes de stock critique.</p>
        </div>
    """, unsafe_allow_html=True)

    # Requête triée en DESC (le plus récent en premier)
    df_alertes = pd.read_sql(
        "SELECT a.id_alerte, p.nom, a.date_generation, a.type_alerte, "
        "a.stock_constate, a.seuil_calcule, a.quantite_proposee, "
        "a.statut_traitement FROM alerte a "
        "JOIN produit p ON a.id_produit = p.id_produit "
        "ORDER BY a.date_generation DESC",
        engine
    )

    if df_alertes.empty:
        st.success("Aucune alerte enregistrée pour le moment.")
    else:
        # -------- FILTRE AU-DESSUS DU TABLEAU --------
        st.markdown('<div class="section-title">Filtrer les alertes</div>',
                    unsafe_allow_html=True)
        alerte_selectionnee = st.selectbox(
            "Choisir une alerte pour la marquer comme traitée",
            df_alertes['id_alerte']
        )

        if st.button("Marquer comme TRAITÉE"):
            alerte = session.query(Alerte).filter(
                Alerte.id_alerte == alerte_selectionnee
            ).first()
            if alerte:
                alerte.statut_traitement = "TRAITE"
                session.commit()
                st.success("Alerte mise à jour !")
                st.rerun()

        # -------- TABLEAU DES ALERTES --------
        st.markdown('<div class="section-title">Alertes de stock critique</div>',
                    unsafe_allow_html=True)
        # Renommage des colonnes pour affichage
        df_alertes_affichage = df_alertes.rename(columns={
            'id_alerte': 'ID alerte',
            'nom': 'Produit',
            'date_generation': 'Date de génération',
            'type_alerte': 'Type d\'alerte',
            'stock_constate': 'Stock constaté',
            'seuil_calcule': 'Seuil calculé',
            'quantite_proposee': 'Quantité proposée',
            'statut_traitement': 'Statut',
        })
        st.dataframe(df_alertes_affichage, use_container_width=True)