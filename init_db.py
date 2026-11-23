from models import Base, DATABASE_URL
from sqlalchemy import create_engine

def init_database():
    print("Connexion à la base de données...")
    engine = create_engine(DATABASE_URL)
    
    print("Création des tables (migration)...")
    Base.metadata.create_all(engine)
    
    print("✅ Base de données initialisée avec succès ! Les tables sont créées.")

if __name__ == "__main__":
    init_database()