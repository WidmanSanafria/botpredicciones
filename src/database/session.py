"""
Conexión a PostgreSQL usando SQLAlchemy.
"""

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session

from src.config import settings

# Engine de conexión a PostgreSQL
engine = create_engine(
    settings.DATABASE_URL,
    echo=True,  # Muestra SQL en consola (útil para debug)
    pool_size=5,
    max_overflow=10,
)

# Sesión para interactuar con la base de datos
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db() -> Session:
    """Genera una sesión de base de datos (para usar con FastAPI o scripts)."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db():
    """Crea todas las tablas en la base de datos si no existen."""
    from src.database.models import Base
    Base.metadata.create_all(bind=engine)
    print("✅ Tablas creadas correctamente.")


def test_connection():
    """Prueba la conexión a PostgreSQL."""
    try:
        with engine.connect() as conn:
            result = conn.execute("SELECT 1")
            print("✅ Conexión a PostgreSQL exitosa.")
            return True
    except Exception as e:
        print(f"❌ Conexión fallida: {e}")
        return False
