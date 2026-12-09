import csv
import random
from datetime import datetime, timedelta
from pathlib import Path
from faker import Faker

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"

NUM_CUSTOMERS = 10_000
NUM_PRODUCTS = 500
NUM_ORDERS = 500_000
BATCH_SIZE = 50_000

fake = Faker("es_CL")


def generate_customers():
    file_path = DATA_DIR / "raw_customers.csv"
    with open(file_path, mode="w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["customer_id", "first_name", "last_name", "email", "city", "signup_date"])
        for cid in range(1, NUM_CUSTOMERS + 1):
            first = fake.first_name()
            last = fake.last_name()
            writer.writerow([
                cid,
                first,
                last,
                f"user{cid}_{fake.ascii_safe_email()}",
                fake.city(),
                fake.date_between(start_date="-3y", end_date="-1y").isoformat(),
            ])
    print(f"Generados {NUM_CUSTOMERS} clientes.")


def generate_products():
    file_path = DATA_DIR / "raw_products.csv"
    categories = ["Electrónica", "Hogar", "Alimentos", "Ropa", "Deportes"]
    # Distribución realista de catálogo y rangos de precio por categoría
    cat_weights = [0.25, 0.25, 0.15, 0.20, 0.15]
    price_ranges = {
        "Electrónica": (80.0, 850.0),
        "Hogar": (25.0, 450.0),
        "Deportes": (20.0, 320.0),
        "Ropa": (12.0, 140.0),
        "Alimentos": (5.0, 65.0),
    }

    products = {}
    with open(file_path, mode="w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["product_id", "product_name", "category", "unit_price"])
        for i in range(1, NUM_PRODUCTS + 1):
            pid = f"PROD-{i:04d}"
            cat = random.choices(categories, weights=cat_weights, k=1)[0]
            low, high = price_ranges[cat]
            price = round(random.uniform(low, high), 2)
            products[pid] = price
            writer.writerow([
                pid,
                f"Producto {fake.ean8()}",
                cat,
                price,
            ])
    print(f"Generados {NUM_PRODUCTS} productos.")
    return products


def _build_seasonal_dates(days_back=365):
    """Precalcula los últimos 365 días con pesos estacionales (picos en mayo, nov y dic)."""
    now = datetime.now()
    dates = []
    weights = []
    # Multiplicadores mensuales de demanda e-commerce
    month_seasonality = {
        1: 0.80, 2: 0.75, 3: 0.90, 4: 0.95,
        5: 1.25,  # CyberDay / Día de la Madre
        6: 0.90, 7: 0.95, 8: 0.90, 9: 1.00,
        10: 1.15, # CyberMonday
        11: 1.45, # Black Friday
        12: 1.60, # Navidad
    }
    for d in range(days_back):
        dt = now - timedelta(days=d)
        dates.append(dt)
        weights.append(month_seasonality[dt.month])
    return dates, weights


def generate_orders_and_items(product_prices):
    orders_path = DATA_DIR / "raw_orders.csv"
    items_path = DATA_DIR / "raw_order_items.csv"

    # Tasas realistas de operación e-commerce (~11.5% cancelación/reembolso)
    statuses = ["COMPLETED", "PENDING", "CANCELLED", "REFUNDED"]
    status_weights = [0.80, 0.085, 0.075, 0.04]

    product_ids = list(product_prices.keys())
    seasonal_dates, date_weights = _build_seasonal_dates(365)

    with open(orders_path, mode="w", newline="", encoding="utf-8") as f_ord, \
         open(items_path, mode="w", newline="", encoding="utf-8") as f_itm:

        w_ord = csv.writer(f_ord)
        w_itm = csv.writer(f_itm)

        w_ord.writerow(["order_id", "customer_id", "order_date", "order_status", "total_amount"])
        w_itm.writerow(["item_id", "order_id", "product_id", "quantity", "unit_price"])

        item_id = 1
        for start in range(1, NUM_ORDERS + 1, BATCH_SIZE):
            ord_batch = []
            itm_batch = []

            # Muestreo vectorizado por lote para máxima velocidad
            batch_len = min(BATCH_SIZE, NUM_ORDERS - start + 1)
            batch_dates = random.choices(seasonal_dates, weights=date_weights, k=batch_len)
            batch_statuses = random.choices(statuses, weights=status_weights, k=batch_len)

            for idx in range(batch_len):
                oid = start + idx
                order_total = 0.0
                for _ in range(random.choices([1, 2, 3, 4], weights=[0.45, 0.30, 0.15, 0.10], k=1)[0]):
                    pid = random.choice(product_ids)
                    qty = random.choices([1, 2, 3, 4], weights=[0.60, 0.25, 0.10, 0.05], k=1)[0]
                    u_price = product_prices[pid]
                    order_total += qty * u_price
                    itm_batch.append([
                        item_id,
                        oid,
                        pid,
                        qty,
                        u_price,
                    ])
                    item_id += 1

                # Añadir hora aleatoria dentro del día seleccionado
                base_dt = batch_dates[idx].replace(
                    hour=random.randint(0, 23),
                    minute=random.randint(0, 59),
                    second=random.randint(0, 59),
                    microsecond=0,
                )

                ord_batch.append([
                    oid,
                    random.randint(1, NUM_CUSTOMERS),
                    base_dt.isoformat(),
                    batch_statuses[idx],
                    round(order_total, 2),
                ])

            w_ord.writerows(ord_batch)
            w_itm.writerows(itm_batch)
            print(f"Progreso órdenes: {min(start + BATCH_SIZE - 1, NUM_ORDERS)} / {NUM_ORDERS}")


def main():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    if (DATA_DIR / "raw_transactions.csv").exists():
        (DATA_DIR / "raw_transactions.csv").unlink()
    generate_customers()
    prices = generate_products()
    generate_orders_and_items(prices)
    print("Dataset relacional de 500k órdenes con estacionalidad generado con éxito.")


if __name__ == "__main__":
    main()