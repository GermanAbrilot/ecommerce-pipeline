import csv
import random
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
    products = {}
    with open(file_path, mode="w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["product_id", "product_name", "category", "unit_price"])
        for i in range(1, NUM_PRODUCTS + 1):
            pid = f"PROD-{i:04d}"
            price = round(random.uniform(5.0, 500.0), 2)
            products[pid] = price
            writer.writerow([
                pid,
                f"Producto {fake.ean8()}",
                random.choice(categories),
                price,
            ])
    print(f"Generados {NUM_PRODUCTS} productos.")
    return products


def generate_orders_and_items(product_prices):
    orders_path = DATA_DIR / "raw_orders.csv"
    items_path = DATA_DIR / "raw_order_items.csv"
    statuses = ["COMPLETED", "PENDING", "CANCELLED", "REFUNDED"]
    product_ids = list(product_prices.keys())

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
            for oid in range(start, min(start + BATCH_SIZE, NUM_ORDERS + 1)):
                order_total = 0.0
                for _ in range(random.randint(1, 3)):
                    pid = random.choice(product_ids)
                    qty = random.randint(1, 5)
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

                ord_batch.append([
                    oid,
                    random.randint(1, NUM_CUSTOMERS),
                    fake.date_time_between(start_date="-1y", end_date="now").isoformat(),
                    random.choice(statuses),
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
    print("Dataset relacional de 500k órdenes generado con éxito.")


if __name__ == "__main__":
    main()