"""All MongoDB access for the inventory workers.

Collections: suppliers, products, shipments, shipment_inspections, orders,
stock_transactions (append-only ledger).
"""
import logging
from datetime import datetime, timezone

from pymongo import ReturnDocument
from pymongo.errors import DuplicateKeyError, OperationFailure

from .connection import get_database

log = logging.getLogger(__name__)


class UnknownProduct(ValueError):
    pass


class InsufficientStock(ValueError):
    pass


def now():
    return datetime.now(timezone.utc)


def ensure_indexes():
    db = get_database()
    wanted = [
        (db.products, "sku", True),
        (db.suppliers, "supplierId", False),
        (db.shipments, "shipmentID", True),
        (db.shipment_inspections, "shipmentID", True),
        (db.orders, "orderId", True),
    ]
    for coll, field, unique in wanted:
        try:
            coll.create_index(field, unique=unique)
        except OperationFailure as exc:  # e.g. pre-existing duplicate data
            log.warning("Could not create index on %s.%s: %s", coll.name, field, exc)
    try:
        db.stock_transactions.create_index(
            [("transactionType", 1), ("reference", 1), ("sku", 1)], unique=True
        )
    except OperationFailure as exc:
        log.warning("Could not create ledger index: %s", exc)


# Suppliers
def get_supplier(producer_id):
    return get_database().suppliers.find_one(
        {"$or": [{"supplierId": producer_id}, {"producerId": producer_id}]}
    )


# Products
def get_product(sku):
    return get_database().products.find_one({"sku": sku})


def set_product(sku, fields):
    result = get_database().products.update_one(
        {"sku": sku}, {"$set": {**fields, "updatedAt": now()}}
    )
    if result.matched_count == 0:
        raise UnknownProduct(f"Unknown product SKU: {sku}")


def change_stock(sku, delta, transaction_type, reference, sync_online=False):
    if not reference:
        raise ValueError("A reference (shipmentID / orderId) is required to change stock.")
    db = get_database()
    ref = f"{transaction_type}:{reference}"

    flt = {"sku": sku, "appliedRefs": {"$ne": ref}}
    if delta < 0:
        flt["quantityOnHand"] = {"$gte": -delta}
    update = {
        "$inc": {"quantityOnHand": delta},
        "$push": {"appliedRefs": {"$each": [ref], "$slice": -500}},
        "$set": {"updatedAt": now()},
    }
    product = db.products.find_one_and_update(
        flt, update, return_document=ReturnDocument.AFTER
    )
    if product is not None:
        if sync_online:
            product = db.products.find_one_and_update(
                {"sku": sku},
                {"$set": {
                    "onlineQuantity": product["quantityOnHand"],
                    "listingStatus": "active" if product["quantityOnHand"] > 0 else "out_of_stock",
                }},
                return_document=ReturnDocument.AFTER,
            )
        _log_transaction(sku, delta, transaction_type, reference, product["quantityOnHand"])
        return product, True

    existing = db.products.find_one({"sku": sku})
    if existing is None:
        raise UnknownProduct(f"Unknown product SKU: {sku}")
    if ref in existing.get("appliedRefs", []):
        return existing, False  # replay of an already-applied change
    raise InsufficientStock(
        f"Insufficient stock for {sku}: have {existing.get('quantityOnHand', 0)}, need {-delta}"
    )


def _log_transaction(sku, delta, transaction_type, reference, balance):
    try:
        get_database().stock_transactions.insert_one({
            "sku": sku, "delta": delta, "transactionType": transaction_type,
            "reference": reference, "balanceAfter": balance, "at": now(),
        })
    except DuplicateKeyError:
        pass


# Shipments
def upsert_shipment(shipment_id, fields):
    get_database().shipments.update_one(
        {"shipmentID": shipment_id},
        {"$set": {**fields, "shipmentID": shipment_id, "updatedAt": now()},
         "$setOnInsert": {"createdAt": now()}},
        upsert=True,
    )


def save_inspection(shipment_id, fields):
    get_database().shipment_inspections.update_one(
        {"shipmentID": shipment_id},
        {"$set": {**fields, "shipmentID": shipment_id, "inspectedAt": now()}},
        upsert=True,
    )


# Orders
def upsert_order(order_id, fields):
    get_database().orders.update_one(
        {"orderId": order_id},
        {"$set": {**fields, "orderId": order_id, "updatedAt": now()},
         "$setOnInsert": {"createdAt": now()}},
        upsert=True,
    )


def advance_order_status(order_id, new_status, only_from):
    """Set orderStatus only when the order is in one of `only_from`
    (the two parallel Marketplace paths must not overwrite each other)."""
    get_database().orders.update_one(
        {"orderId": order_id, "orderStatus": {"$in": list(only_from)}},
        {"$set": {"orderStatus": new_status, "updatedAt": now()}},
    )
