import uuid
from dataclasses import dataclass, field

from database import repositories as repo
from validation import (ValidationError, first, normalise_stock_vars, to_number,
                        validate_stock_update)

# Message names as modelled in the BPMN
STOCK_UPDATED = "stockUpdated"            # Producer -> Marketplace (message start)
SHIPMENT_ORDER = "shipmentOrder"          # Producer: send stock to movers -> movers
STOCK_SHIPMENT = "stockShipment"          # Producer -> Marketplace warehouse (message start)
ORDER_PLACED = "orderPlaced"              # Customer -> Marketplace (message start)
ORDER_CONFIRMED = "orderConfirmed"        # Marketplace -> Customer receive task
DELIVERY_SENT = "DeliverySentMessage"     # Marketplace -> Customer catch event


@dataclass
class Msg:
    name: str
    key: str
    variables: dict = field(default_factory=dict)


@dataclass
class Ctx:
    process_instance_key: str = "local"
    job_key: str = "local"


def _clean(d):
    return {k: val for k, val in d.items() if val is not None}


def _shipment_vars(v):
    n = normalise_stock_vars(v)
    return _clean({
        "shipmentID": n["shipmentID"], "producerId": n["producerId"],
        "productSku": n["productSku"], "quantity": n["quantity"],
        "quantityAvailable": n["quantity"], "unit": n["unit"],
        "organicCert": n["organicCert"], "certificateNumber": n["certificateNumber"],
    })


def _require_shipment_id(v):
    sid = normalise_stock_vars(v)["shipmentID"]
    if not sid:
        raise ValueError("shipmentID is missing from the process variables.")
    return str(sid)


def _require_product(v):
    sku = normalise_stock_vars(v)["productSku"]
    if not sku or repo.get_product(sku) is None:
        raise repo.UnknownProduct(f"Unknown product SKU: {sku}")
    return sku


# Producer process 
def farmer_inventory_update(v, ctx):
    """Validate the producer form and register the shipment. Stock is NOT added
    yet - it is added once, when the warehouse has received it."""
    check = validate_stock_update(v)
    if not check["stockUpdateValid"]:
        raise ValidationError("; ".join(check["validationErrors"]))
    n = normalise_stock_vars(v)
    # Deterministic: a retried job gets the same shipmentID, never a duplicate.
    shipment_id = n["shipmentID"] or str(
        uuid.uuid5(uuid.NAMESPACE_URL, f"shipment:{ctx.process_instance_key}"))
    repo.upsert_shipment(shipment_id, {
        "producerId": n["producerId"], "productSku": n["productSku"],
        "quantity": n["quantity"], "unit": n["unit"], "organicCert": n["organicCert"],
        "certificateNumber": n["certificateNumber"],
        "shipmentStatus": "submitted", "processInstanceKey": str(ctx.process_instance_key),
    })
    return _clean({
        "shipmentID": shipment_id, "producerId": n["producerId"],
        "productSku": n["productSku"], "quantity": n["quantity"],
        "quantityAvailable": n["quantity"], "unit": n["unit"],
        "organicCert": n["organicCert"], "certificateNumber": n["certificateNumber"],
        "inventorySubmissionValid": True,
    }), []


def publish_stock_to_marketplace(v, ctx):
    sid = _require_shipment_id(v)
    return {"stockUpdatePublished": True}, [Msg(STOCK_UPDATED, sid, _shipment_vars(v))]


def send_stock_to_movers(v, ctx):
    """Order the movers: releases the 'Shipment order received' catch event."""
    sid = _require_shipment_id(v)
    repo.upsert_shipment(sid, {"shipmentStatus": "movers_notified"})
    return {"moversNotified": True}, [Msg(SHIPMENT_ORDER, sid, {"shipmentID": sid})]


def shipment_sent(v, ctx):
    """Movers have loaded the shipment: start the Marketplace warehouse process."""
    sid = _require_shipment_id(v)
    repo.upsert_shipment(sid, {"shipmentStatus": "in_transit"})
    return {"shipmentSent": True}, [Msg(STOCK_SHIPMENT, sid, _shipment_vars(v))]


# Marketplace process
def record_inspection(v, ctx):
    """Store the warehouse inspection form. A mismatch is informational only."""
    sid = _require_shipment_id(v)
    match = bool(first(v, "stockMatchesOrder", "stockMatchOrder") or False)
    repo.save_inspection(sid, {
        "weightChecked": bool(v.get("weightChecked", False)),
        "productsChecked": bool(v.get("productsChecked", False)),
        "originChecked": bool(v.get("originChecked", False)),
        "destinationChecked": bool(v.get("destinationChecked", False)),
        "organicCertificateChecked": bool(v.get("organicCertificateChecked", False)),
        "stockMatchOrder": match,
        "additionalNotes": v.get("additionalNotes") or "",
    })
    repo.upsert_shipment(sid, {"shipmentStatus": "inspected"})
    return {"inspectionRecorded": True, "stockMatchOrder": match}, []


def record_received_stock(v, ctx):
    """Add the shipment quantity to stock exactly once."""
    sid = _require_shipment_id(v)
    n = normalise_stock_vars(v)
    if not n["productSku"] or n["quantity"] is None:
        raise ValueError("productSku and quantity are required to receive stock.")
    product, applied = repo.change_stock(
        n["productSku"], n["quantity"], "goods_received", sid, sync_online=True)
    repo.upsert_shipment(sid, {"shipmentStatus": "received", "stockAdded": True})
    return {"receivedStockRecorded": True, "stockApplied": applied,
            "currentStock": product["quantityOnHand"]}, []


def mark_listing_certified(v, ctx):
    sku = _require_product(v)
    n = normalise_stock_vars(v)
    repo.set_product(sku, {"organicCert": True, "certificateNumber": n["certificateNumber"]})
    return {"organicCert": True}, []


def mark_listing_uncertified(v, ctx):
    sku = _require_product(v)
    repo.set_product(sku, {"organicCert": False})
    return {"organicCert": False}, []


def update_product_listing(v, ctx):
    sku = _require_product(v)
    qty = repo.get_product(sku).get("quantityOnHand", 0)
    repo.set_product(sku, {"listingStatus": "active" if qty > 0 else "out_of_stock"})
    return {"listingUpdated": True}, []


def update_online_stock(v, ctx):
    sku = _require_product(v)
    qty = repo.get_product(sku).get("quantityOnHand", 0)
    repo.set_product(sku, {"onlineQuantity": qty})
    return {"onlineStockUpdated": True}, []


# --- customer order path (Marketplace) ---
def _order_vars(v):
    order_id = first(v, "orderId")
    n = normalise_stock_vars(v)
    if not order_id:
        raise ValueError("orderId is missing.")
    if n["productSku"] is None or n["quantity"] is None or n["quantity"] <= 0:
        raise ValueError("productSku and a positive quantity are required for an order.")
    return str(order_id), n["productSku"], n["quantity"]


def order_send(v, ctx):
    order_id, sku, qty = _order_vars(v)
    _require_product(v)
    repo.upsert_order(order_id, {
        "productSku": sku, "quantity": qty, "customerId": v.get("customerId"),
    })
    repo.advance_order_status(order_id, "sent_to_warehouse", [None, "placed"])
    return {"orderSentToWarehouse": True}, []


def deduct_order_stock(v, ctx):
    order_id, sku, qty = _order_vars(v)
    product, applied = repo.change_stock(sku, -qty, "order_deduction", order_id, sync_online=True)
    return {"stockDeducted": True, "remainingStock": product["quantityOnHand"]}, []


def delivery_sent(v, ctx):
    order_id, _, _ = _order_vars(v)
    repo.upsert_order(order_id, {"orderStatus": "dispatched"})
    return {"deliverySent": True}, [Msg(DELIVERY_SENT, order_id, {"orderId": order_id})]


def confirm_order(v, ctx):
    order_id, _, _ = _order_vars(v)
    repo.upsert_order(order_id, {"confirmed": True})
    repo.advance_order_status(order_id, "confirmed", [None, "placed", "sent_to_warehouse"])
    return {"orderConfirmed": True}, [Msg(ORDER_CONFIRMED, order_id, {"orderId": order_id})]


# Customer process
def order_sent(v, ctx):
    """Customer places an order: record it and start the Marketplace order flow."""
    order_id = first(v, "orderId") or "ORD-" + uuid.uuid5(
        uuid.NAMESPACE_URL, f"order:{ctx.process_instance_key}").hex[:8].upper()
    v = {**v, "orderId": order_id}
    _, sku, qty = _order_vars(v)
    _require_product(v)
    repo.upsert_order(str(order_id), {
        "productSku": sku, "quantity": qty, "customerId": v.get("customerId"),
        "orderStatus": "placed",
    })
    msg_vars = _clean({"orderId": str(order_id), "productSku": sku, "quantity": qty,
                       "customerId": v.get("customerId")})
    return {"orderId": str(order_id)}, [Msg(ORDER_PLACED, str(order_id), msg_vars)]


def order_is_confirmed(v, ctx):
    return {"orderConfirmationReceived": True}, []


HANDLERS = {
    # Producer pool
    "farmerInventoryUpdate": farmer_inventory_update,
    "publishStockToMarketplace": publish_stock_to_marketplace,
    "sendStockToMovers": send_stock_to_movers,
    "shipmentSent": shipment_sent,
    # Marketplace pool
    "markListingCertified": mark_listing_certified,
    "markListingUncertified": mark_listing_uncertified,
    "updateProductListing": update_product_listing,
    "updateOnlineStock": update_online_stock,
    "recordInspection": record_inspection,
    "recordReceivedStock": record_received_stock,
    "orderSend": order_send,
    "deductOrderStock": deduct_order_stock,
    "deliverySent": delivery_sent,
    "confirmOrder": confirm_order,
    # Customer pool
    "orderSent": order_sent,
    "orderIsConfirmed": order_is_confirmed,
}
