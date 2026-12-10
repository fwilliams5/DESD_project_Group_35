import pytest

import services
from database import repositories as repo
from validation import ValidationError

CTX = services.Ctx("PI-1", "J-1")

FORM = {"producerId": "SUP-001", "productSku": "SKU-APPLE-001", "quantityAvailable": 20,
        "unit": "kg", "organicCertified": True, "certificateNumber": "ORG-UK-1001"}


def run(job, variables, ctx=CTX):
    outputs, msgs = services.HANDLERS[job]({**variables}, ctx)
    return outputs, msgs


def test_full_stock_in_flow(db):
    start = db.products.find_one({"sku": "SKU-APPLE-001"})["quantityOnHand"]
    v = dict(FORM)
    out, _ = run("farmerInventoryUpdate", v); v.update(out)
    sid = v["shipmentID"]
    assert db.shipments.find_one({"shipmentID": sid})["shipmentStatus"] == "submitted"
    assert db.products.find_one({"sku": "SKU-APPLE-001"})["quantityOnHand"] == start  # not yet added

    _, msgs = run("publishStockToMarketplace", v)
    assert [(m.name, m.key) for m in msgs] == [("stockUpdated", sid)]
    market = dict(msgs[0].variables)                      # Marketplace "Stock is updated" instance
    assert market["organicCert"] is True
    run("markListingCertified", market); run("updateProductListing", market); run("updateOnlineStock", market)
    assert db.products.find_one({"sku": "SKU-APPLE-001"})["organicCert"] is True

    _, msgs = run("sendStockToMovers", v)
    assert [(m.name, m.key) for m in msgs] == [("shipmentOrder", sid)]
    _, msgs = run("shipmentSent", v)
    assert [(m.name, m.key) for m in msgs] == [("stockShipment", sid)]

    wh = dict(msgs[0].variables)                           # Marketplace warehouse instance
    run("recordInspection", {**wh, "weightChecked": True, "stockMatchesOrder": False,
                             "additionalNotes": "box damaged"})
    insp = db.shipment_inspections.find_one({"shipmentID": sid})
    assert insp["weightChecked"] is True and insp["stockMatchOrder"] is False
    out, _ = run("recordReceivedStock", wh)
    assert out["currentStock"] == start + 20
    out, _ = run("recordReceivedStock", wh)                # Camunda retry -> must not double count
    assert out["stockApplied"] is False and out["currentStock"] == start + 20
    p = db.products.find_one({"sku": "SKU-APPLE-001"})
    assert p["onlineQuantity"] == start + 20


def test_uncertified_path_and_shipment_id_is_stable():
    v = {**FORM, "organicCertified": False, "certificateNumber": None}
    a, _ = run("farmerInventoryUpdate", v)
    b, _ = run("farmerInventoryUpdate", v)                 # retry of same instance
    assert a["shipmentID"] == b["shipmentID"] and a["organicCert"] is False
    out, _ = run("markListingUncertified", a)
    assert out == {"organicCert": False}


@pytest.mark.parametrize("bad, text", [
    ({"producerId": "NOPE"}, "Unknown producer"),
    ({"producerId": "SUP-003"}, "inactive"),
    ({"productSku": "NOPE"}, "Unknown product"),
    ({"quantityAvailable": 0}, "greater than zero"),
    ({"quantityAvailable": "abc"}, "must be a number"),
    ({"certificateNumber": ""}, "certificate number"),
])
def test_validation_rejects(bad, text):
    with pytest.raises(ValidationError, match=text):
        run("farmerInventoryUpdate", {**FORM, **bad})


def test_form_aliases_accepted():
    out, _ = run("farmerInventoryUpdate", {"supplierId": "SUP-002", "sku": "SKU-CARROT-001",
                                           "quantity": 5, "organicCert": False})
    assert out["productSku"] == "SKU-CARROT-001" and out["quantity"] == 5


def test_full_order_flow(db):
    start = db.products.find_one({"sku": "SKU-EGGS-001"})["quantityOnHand"]
    cust = {"productSku": "SKU-EGGS-001", "quantity": 4, "customerId": "C-9"}
    out, msgs = run("orderSent", cust)
    oid = out["orderId"]
    assert [(m.name, m.key) for m in msgs] == [("orderPlaced", oid)]
    m = dict(msgs[0].variables)                            # Marketplace order instance
    assert m["orderId"] == oid and m["quantity"] == 4

    run("orderSend", m)
    out, _ = run("deductOrderStock", m)
    assert out["remainingStock"] == start - 4
    out, _ = run("deductOrderStock", m)                    # retry is idempotent
    assert out["remainingStock"] == start - 4
    _, msgs = run("deliverySent", m)
    assert [(x.name, x.key) for x in msgs] == [("DeliverySentMessage", oid)]
    _, msgs = run("confirmOrder", m)                       # runs in parallel, may finish last
    assert [(x.name, x.key) for x in msgs] == [("orderConfirmed", oid)]
    order = db.orders.find_one({"orderId": oid})
    assert order["orderStatus"] == "dispatched" and order["confirmed"] is True   # not overwritten
    out, _ = run("orderIsConfirmed", {"orderId": oid})
    assert out["orderConfirmationReceived"] is True


def test_order_for_too_much_stock_fails_visibly(db):
    with pytest.raises(repo.InsufficientStock):
        run("deductOrderStock", {"orderId": "O-1", "productSku": "SKU-HONEY-001", "quantity": 999})
    assert db.products.find_one({"sku": "SKU-HONEY-001"})["quantityOnHand"] == 15


def test_unknown_product_order_rejected_at_customer():
    with pytest.raises(repo.UnknownProduct):
        run("orderSent", {"productSku": "NOPE", "quantity": 1})


def test_order_ids_are_unique_per_instance():
    a, _ = run("orderSent", {"productSku": "SKU-MILK-001", "quantity": 1}, services.Ctx("PI-A", "1"))
    b, _ = run("orderSent", {"productSku": "SKU-MILK-001", "quantity": 1}, services.Ctx("PI-B", "1"))
    assert a["orderId"] != b["orderId"]
