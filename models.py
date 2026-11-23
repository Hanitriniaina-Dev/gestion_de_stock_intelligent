from sqlalchemy import create_engine, Column, Integer, String, Numeric, Date, DateTime, Boolean, ForeignKey, CheckConstraint
from sqlalchemy.orm import declarative_base, relationship
from datetime import datetime

# ⚠️ REMPLACE 'ton_mot_de_passe' par le mot de passe de ton PostgreSQL
DATABASE_URL = "postgresql://postgres:2914@localhost:5000/stock_db"

Base = declarative_base()

class Produit(Base):
    __tablename__ = 'produit'
    id_produit = Column(Integer, primary_key=True, autoincrement=True)
    reference = Column(String(50), unique=True, nullable=False)
    nom = Column(String(100), nullable=False)
    unite = Column(String(20), nullable=False)
    stock_initial = Column(Numeric(10, 2), nullable=False, default=0)
    delai_fournisseur_jours = Column(Integer, nullable=False)
    actif = Column(Boolean, default=True)
    
    mouvements = relationship("Mouvement", back_populates="produit")
    alertes = relationship("Alerte", back_populates="produit")

class Mouvement(Base):
    __tablename__ = 'mouvement'
    id_mouvement = Column(Integer, primary_key=True, autoincrement=True)
    id_produit = Column(Integer, ForeignKey('produit.id_produit'), nullable=False)
    date_mouvement = Column(Date, nullable=False, default=datetime.utcnow)
    type_mouvement = Column(String(20), nullable=False)
    quantite = Column(Numeric(10, 2), nullable=False)
    commentaire = Column(String, nullable=True)
    
    produit = relationship("Produit", back_populates="mouvements")

    __table_args__ = (
        CheckConstraint("type_mouvement IN ('ENTREE', 'SORTIE', 'CORRECTION')", name='check_type_mouvement'),
    )

class Alerte(Base):
    __tablename__ = 'alerte'
    id_alerte = Column(Integer, primary_key=True, autoincrement=True)
    id_produit = Column(Integer, ForeignKey('produit.id_produit'), nullable=False)
    date_generation = Column(DateTime, default=datetime.utcnow)
    type_alerte = Column(String(50), nullable=False)
    stock_constate = Column(Numeric(10, 2))
    seuil_calcule = Column(Numeric(10, 2))
    quantite_proposee = Column(Numeric(10, 2))
    statut_traitement = Column(String(20), default='NOUVEAU')
    
    produit = relationship("Produit", back_populates="alertes")
