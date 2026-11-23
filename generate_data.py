import random
from datetime import datetime, timedelta
from sqlalchemy.orm import sessionmaker
from models import create_engine, Produit, Mouvement, DATABASE_URL

# Configuration de la session
engine = create_engine(DATABASE_URL)
Session = sessionmaker(bind=engine)
session = Session()

# Liste de noms de produits typiques pour un magasin ou un labo
NOMS_PRODUITS = [
    "Vis inox 4x40", "Gants nitrile taille M", "Papier A4 80g", "Stylo bille bleu",
    "Tournevis cruciforme", "Masque chirurgical", "Éthanol 96%", "Câble réseau RJ45",
    "Ampoule LED 10W", "Cartouche d'encre noire", "Scotch transparent", "Boîte archive",
    "Gel hydroalcoolique", "Pile AA 1.5V", "Clé USB 32Go", "Souris optique",
    "Écran 24 pouces", "Clavier AZERTY", "Ruban adhésif", "Cahier 200 pages",
    "Seringue 5ml", "Compresses stériles", "Thermomètre infrarouge", "Visseuse sans fil",
    "Perceuse à percussion"
]

def generate_data():
    print("Nettoyage des anciennes données (si existantes)...")
    # On vide les tables pour éviter les doublons si on relance le script
    session.query(Mouvement).delete()
    session.query(Produit).delete()
    session.commit()

    print("Création des produits...")
    produits = []
    for i in range(25):  # 25 produits (entre 20 et 30)
        nom = random.choice(NOMS_PRODUITS)
        # S'assurer que la référence est unique
        ref = f"REF-{1000 + i}"
        
        p = Produit(
            reference=ref,
            nom=f"{nom} ({i+1})", # Ajout d'un numéro pour différencier si même nom
            unite=random.choice(["Boîte", "Unité", "Carton", "Litre", "Paquet"]),
            stock_initial=random.randint(100, 500),
            delai_fournisseur_jours=random.randint(2, 10), # Délais variables (2 à 10 jours)
            actif=True
        )
        produits.append(p)
        session.add(p)
    
    session.commit()

    print("Génération de 90 jours de mouvements...")
    date_debut = datetime.today() - timedelta(days=90)
    
    for p in produits:
        for jour in range(90):
            date_actuelle = date_debut + timedelta(days=jour)
            
            # 70% de chance d'avoir une sortie (consommation), 15% une entrée, 15% rien
            proba = random.random()
            
            if proba < 0.70: # SORTIE
                # Consommation normale : entre 1 et 5 unités par jour
                qte = random.randint(1, 5)
                
                # --- INJECTION D'ANOMALIE (Pour tester la règle moyenne + 2*ecart-type) ---
                # On ajoute une sortie énorme (ex: 50) sur quelques jours spécifiques
                if random.random() < 0.02: # 2% de chance d'anomalie majeure
                    qte = random.randint(30, 60) 
                    commentaire = "Anomalie simulée - forte consommation"
                else:
                    commentaire = "Sortie normale"
                
                m = Mouvement(
                    id_produit=p.id_produit,
                    date_mouvement=date_actuelle.date(),
                    type_mouvement="SORTIE",
                    quantite=qte,
                    commentaire=commentaire
                )
                session.add(m)
                
            elif proba < 0.85: # ENTREE
                qte = random.randint(10, 50)
                m = Mouvement(
                    id_produit=p.id_produit,
                    date_mouvement=date_actuelle.date(),
                    type_mouvement="ENTREE",
                    quantite=qte,
                    commentaire="Réapprovisionnement"
                )
                session.add(m)

            # --- INJECTION D'ANOMALIE DE SAISIE (Quantité négative) ---
            # On crée volontairement un mouvement invalide de temps en temps
            if random.random() < 0.005: # 0.5% de chance
                m_err = Mouvement(
                    id_produit=p.id_produit,
                    date_mouvement=date_actuelle.date(),
                    type_mouvement="SORTIE",
                    quantite=-5, # Quantité négative (invalide)
                    commentaire="Test anomalie saisie"
                )
                session.add(m_err)

    session.commit()
    print("✅ Données générées avec succès : 25 produits et 90 jours de mouvements.")
    print("Note : Quelques anomalies (fortes sorties et quantités négatives) ont été ajoutées volontairement.")

if __name__ == "__main__":
    
    generate_data()