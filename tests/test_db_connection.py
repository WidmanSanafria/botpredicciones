"""
Test de conexión a PostgreSQL.
Ejecutar: python tests/test_db_connection.py
"""

import sys
sys.path.insert(0, "/Users/wsanafria/widman/openclawKimi/botPredicciones")

from src.database.session import test_connection, init_db

print("🔄 Probando conexión a PostgreSQL...\n")

connected = test_connection()

if connected:
    print("\n🔄 Creando tablas...")
    init_db()
    print("\n✅ Todo listo. La base de datos está operativa.")
else:
    print("\n⚠️  No se pudo conectar. Asegurate de tener Docker corriendo:")
    print("   docker-compose up -d")
    sys.exit(1)
