import sys

from dotenv import load_dotenv

load_dotenv()

from database.connection import get_database  # noqa: E402
from database.repositories import ensure_indexes, now  # noqa: E402

SUPPLIERS = [
    {"supplierId": "SUP-001", "name": "Green Valley Farm", "active": True, "certificateNumber": "ORG-UK-1001"},
    {"supplierId": "SUP-002", "name": "Hillside Growers", "active": True},
    {"supplierId": "SUP-003", "name": "Closed Orchard Ltd", "active": False},
]
PRODUCTS = [
    ("SKU-APPLE-001", "Organic Apples", "kg", "SUP-001", 2.50, 50),
    ("SKU-CARROT-001", "Carrots", "kg", "SUP-002", 1.20, 80),
    ("SKU-EGGS-001", "Free-range Eggs (box of 12)", "unit", "SUP-001", 3.10, 30),
    ("SKU-MILK-001", "Whole Milk", "l", "SUP-002", 1.05, 120),
    ("SKU-POTATO-001", "Potatoes", "kg", "SUP-002", 0.90, 200),
    ("SKU-HONEY-001", "Local Honey", "unit", "SUP-001", 5.75, 15),
]
COLLECTIONS = ["suppliers", "products", "shipments", "shipment_inspections", "orders", "stock_transactions"]


def main():
    db = get_database()
    if "--reset" in sys.argv:
        for name in COLLECTIONS:
            db[name].drop()
        print("Dropped:", ", ".join(COLLECTIONS))
    ensure_indexes()
    for s in SUPPLIERS:
        db.suppliers.update_one({"supplierId": s["supplierId"]}, {"$setOnInsert": s}, upsert=True)
    for sku, name, unit, supplier, price, qty in PRODUCTS:
        db.products.update_one({"sku": sku}, {"$setOnInsert": {
            "sku": sku, "name": name, "unit": unit, "supplierId": supplier, "price": price,
            "quantityOnHand": qty, "onlineQuantity": qty, "listingStatus": "active",
            "organicCert": False, "appliedRefs": [], "updatedAt": now(),
        }}, upsert=True)
    print(f"Seeded database '{db.name}': {db.suppliers.count_documents({})} suppliers, "
          f"{db.products.count_documents({})} products")


if __name__ == "__main__":
    main()
