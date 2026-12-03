import os
from pathlib import Path
from datetime import datetime
import pandas as pd
from sqlalchemy import create_engine, text
from dotenv import load_dotenv

# Cargar variables de entorno desde .env (override=False respeta las variables de Docker)
load_dotenv(encoding="utf-8", override=False)

# Ruta absoluta dinámica hacia la carpeta /data del proyecto
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"

# Configuración de conexión
DB_USER = os.getenv("POSTGRES_USER", "data_engineer")
DB_PASSWORD = os.getenv("POSTGRES_PASSWORD", "data_password")
DB_HOST = os.getenv("POSTGRES_HOST", "localhost")
DB_PORT = os.getenv("POSTGRES_PORT", "5432")
DB_NAME = os.getenv("POSTGRES_DB", "ecommerce_dw")

DATABASE_URL = f"postgresql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"


def get_engine():
    """Crea y retorna el motor de conexión a SQLAlchemy."""
    return create_engine(DATABASE_URL)


def create_raw_schema(engine):
    """Garantiza la existencia del esquema 'raw' en el Data Warehouse."""
    with engine.begin() as connection:
        connection.execute(text("CREATE SCHEMA IF NOT EXISTS raw;"))
    print("Schema 'raw' verificado/creado con éxito.")


def ingest_csv_to_raw(file_name, table_name, engine, chunk_size=50000):
    """Lee un CSV masivo por lotes y lo carga en la tabla del esquema raw protegiendo la RAM."""
    file_path = DATA_DIR / file_name

    if not file_path.exists():
        raise FileNotFoundError(f"Error crítico: El archivo {file_path} no existe.")

    print(f"Iniciando ingesta masiva de '{file_path}' en 'raw.{table_name}'...")

    try:
        # Eliminar tabla previa con CASCADE para liberar dependencias de vistas dbt (staging)
        with engine.begin() as connection:
            connection.execute(text(f"DROP TABLE IF EXISTS raw.{table_name} CASCADE;"))

        for chunk in pd.read_csv(file_path, chunksize=chunk_size):
            chunk["_ingested_at"] = datetime.now()

            # Al haber ejecutado DROP CASCADE previamente, todos los lotes usan 'append'
            chunk.to_sql(
                name=table_name,
                con=engine,
                schema="raw",
                if_exists="append",
                index=False
            )

            print(f"Lote procesado para la tabla 'raw.{table_name}'...")

        print(f"Tabla 'raw.{table_name}' ingestada correctamente por completo.")

    except Exception as e:
        print(f"Error crítico al procesar {file_name}: {e}")
        raise


def main():
    print("Iniciando proceso de ingesta masiva en la Capa RAW...")
    engine = get_engine()
    create_raw_schema(engine)

    files_to_ingest = [
        ("raw_customers.csv", "customers"),
        ("raw_products.csv", "products"),
        ("raw_orders.csv", "orders"),
        ("raw_order_items.csv", "order_items")
    ]

    for file_name, table_name in files_to_ingest:
        ingest_csv_to_raw(file_name, table_name, engine)

    print("Proceso de ingesta masiva completado exitosamente.")


if __name__ == "__main__":
    main()