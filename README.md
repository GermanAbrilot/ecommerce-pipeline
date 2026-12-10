
#  E-Commerce End-to-End Data Engineering Pipeline

![Data Engineering](https://img.shields.io/badge/Domain-Data_Engineering-blue)
![Python](https://img.shields.io/badge/Python-3.10-yellow)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-15-blue)
![dbt](https://img.shields.io/badge/dbt--core-1.7+-orange)
![Apache Airflow](https://img.shields.io/badge/Apache_Airflow-2.8-teal)
![Docker](https://img.shields.io/badge/Docker_Compose-Supported-blue)
[![Power BI](https://img.shields.io/badge/Power%20BI-Star%20Schema-F2C811?logo=powerbi&logoColor=black)](https://powerbi.microsoft.com/)

Pipeline de Ingeniería de Datos *end-to-end* completamente contenerizado que ingesta, modela, valida y visualiza **500.000 órdenes de e-commerce** (con estacionalidad y distribuciones de negocio realistas) bajo una **Arquitectura Medallion (Bronze, Silver, Gold)** y un **Esquema Estrella (Kimball)** consumido en Power BI.

---

## Arquitectura

```text
                 ┌──────────────────────┐
                 │    Faker (Python)    │
                 │  500,000 Transactions│
                 └──────────┬───────────┘
                            │
                            ▼
                 ┌──────────────────┐
                 │ Python / Pandas  │
                 │ Chunked Ingestion│
                 └────────┬─────────┘
                          │
                          ▼
             ┌──────────────────────────────┐
             │         RAW Layer            │
             │         PostgreSQL           │
             │       Schema: raw_data       │
             └──────────────┬───────────────┘
                            │
                            ▼
                     ┌─────────────────┐
                     │    dbt / SQL    │
                     │ Transformations │
                     └────────┬────────┘
                              │
                              ▼
             ┌──────────────────────────────┐
             │        STAGING Layer         │
             │          PostgreSQL          │
             │   Schema: analytics_staging  │
             └──────────────┬───────────────┘
                            │
                            ▼
                     ┌─────────────────┐
                     │   dbt / Jinja   │
                     │ Dimensional SQL │
                     └────────┬────────┘
                              │
                              ▼
             ┌──────────────────────────────┐
             │         MARTS Layer          │
             │          PostgreSQL          │
             │    Schema: analytics_marts   │
             │                              │
             │         Star Schema          │
             └──────────────────────────────┘

                            ▲
                            │
                     ┌──────┴──────────┐
                     │ Apache Airflow  │
                     │   DAG Workflow  │
                     └─────────────────┘
```

---

##  Decisiones Clave de Ingeniería

* **Generación Sintética con Lógica de Negocio Realista:** En lugar de distribuciones uniformes aleatorias, el generador aplica pesos probabilísticos (`random.choices`) para modelar estacionalidad mensual, jerarquía de precios por categoría y tasas operativas reales (~80% órdenes completadas, ~11,5% canceladas/reembolsadas).

* **Idempotencia y Gestión de Dependencias en PostgreSQL:** Las cargas a la capa Bronze utilizan truncado/reemplazo controlado con `CASCADE` para evitar bloqueos por vistas dependientes en dbt al re-ejecutar el DAG completo.

* **Modelado Dimensional Pragmático (Kimball Star Schema):** Capa Gold (`analytics_marts`): Construida alrededor de hechos transaccionales y dimensiones conformadas (`dim_customers, dim_products, dim_calendario`).

* **Capa Semántica (Power BI):** Para la vista ejecutiva (v1), se implementó un esquema estrella puro centrado en `fct_orders` conectado mediante relaciones 1:* unidireccionales hacia `dim_customers` y `dim_calendario`. 


---

##  Stack Tecnológico

| Tecnología | Uso |
| --- | --- |
| **Python 3.10** | Generación sintética y procesamiento de datos |
| **Faker** | Simulación de transacciones y perfiles de usuarios |
| **Pandas / SQLAlchemy** | Manipulación por lotes y operaciones con PostgreSQL |
| **PostgreSQL 15** | Data Warehouse relacional |
| **dbt Core** | Transformaciones, modelado modular y testing |
| **SQL / Jinja** | Transformación analítica y plantillas dinámicas |
| **Apache Airflow 2.8** | Orquestación y gestión de dependencias del DAG |
| **Docker / Compose** | Containerización y aislamiento de entornos |
| **Git / GitHub** | Control de versiones (Feature Branch Workflow) |
| **Power BI / DAX** | Modelado semántico Star Schema y visualización ejecutiva |
	

---
## Resultados y Visualización (Power BI)

<img width="1181" height="666" alt="executive_dashboard" src="https://github.com/user-attachments/assets/808f9b24-7764-41a0-9d1d-6e9607c1a29e" />

El tablero ejecutivo consolida los indicadores financieros y operativos del negocio sobre el universo de 500.000 órdenes:

* **Ventas Netas:** $249,17 mill. (calculado exclusivamente sobre órdenes con estado COMPLETED).

* **Órdenes Completadas:** 400.172 (80,03% de efectividad operativa).

* **Ticket Promedio:** $622,65 por orden completada.

* **Unidades Vendidas:** 759.594 ítems entregados.

* **Tasa de Cancelación y Reembolso:** 11,46%.

**Modelo Dimensional en Power BI (Star Schema)**

Relaciones limpias de uno a muchos (1:*) con dirección de filtro única desde las dimensiones hacia la tabla de hechos:
<img width="1014" height="648" alt="star_schema_model" src="https://github.com/user-attachments/assets/bb2e3511-54bc-4fe8-b2da-2d7e920c700d" />


---

##  Guía de Ejecución Local

### Requisitos Previos

* Docker Desktop instalado y en ejecución.
* Git.
* Power BI Desktop (opcional, para abrir `powerbi/ecommerce_dashboard.pbix`).

---

### 1. Clonar el repositorio 

```bash
git clone https://github.com/GermanAbrilot/ecommerce-pipeline.git
cd ecommerce-pipeline
```

### 2. Configurar variables de entorno

```bash
cp .env.example .env

```

### 3. Levantar la infraestructura con Docker

```bash
docker compose up -d --build

```

### 4. Generar datos masivos e iniciar el flujo en Airflow

1. Abrir la interfaz web de Airflow en: `http://localhost:8080` (Credenciales: `admin` / contraseña generada o asignada).
2. El DAG `ecommerce_end_to_end_pipeline` ejecutará automáticamente:
* **Generación de 500k registros** mediante `generate_fake_data.py`.
* **Carga masiva por lotes** a la capa RAW mediante `load_raw_data.py`.
* **Transformaciones y modelado** en Staging y Marts con `dbt run`.
* **Validación de calidad** con `dbt test`.

### 5. Conectar Power BI
Abre `powerbi/ecommerce_dashboard.pbix` y haz clic en Actualizar `(Refresh)` apuntando a `localhost:5433` (base de datos ecommerce_dw).

---

##  Pruebas de Calidad de Datos (dbt Tests)

Las pruebas automáticas garantizan la integridad analítica del modelo:

```bash
docker exec -it airflow_standalone dbt test --project-dir /opt/airflow/dbt_ecommerce --profiles-dir /opt/airflow/dbt_ecommerce

```

---

##  Autor

* **Germán Abrilot**
* [GitHub Profile](https://github.com/GermanAbrilot)
* [LinkedIn](https://www.linkedin.com/in/german-dev/)


