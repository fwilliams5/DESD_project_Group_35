from database.repositories import get_product, get_supplier


class ValidationError(ValueError):
    pass


def first(v, *names):
    for n in names:
        value = v.get(n)
        if value is not None and value != "":
            return value
    return None


def to_number(value):
    if isinstance(value, bool):
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    if number != number or number in (float("inf"), float("-inf")):
        return None
    return int(number) if number.is_integer() else number


def normalise_stock_vars(v):
    return {
        "producerId": first(v, "producerId", "supplierId"),
        "productSku": first(v, "productSku", "sku", "productId"),
        "quantity": to_number(first(v, "quantityAvailable", "quantity")),
        "unit": first(v, "unit"),
        "organicCert": bool(first(v, "organicCertified", "organicCert") or False),
        "certificateNumber": first(v, "certificateNumber"),
        "shipmentID": first(v, "shipmentID", "shipmentId"),
    }


def validate_stock_update(v):
    n = normalise_stock_vars(v)
    errors = []
    if not n["producerId"]:
        errors.append("Producer ID is required.")
    elif get_supplier(n["producerId"]) is None:
        errors.append(f"Unknown producer: {n['producerId']}")
    elif get_supplier(n["producerId"]).get("active") is False:
        errors.append(f"Producer {n['producerId']} is inactive.")

    if not n["productSku"]:
        errors.append("Product SKU is required.")
    elif get_product(n["productSku"]) is None:
        errors.append(f"Unknown product SKU: {n['productSku']}")

    if n["quantity"] is None:
        errors.append("Quantity must be a number.")
    elif n["quantity"] <= 0:
        errors.append("Quantity must be greater than zero.")

    if n["organicCert"] and not n["certificateNumber"]:
        errors.append("A certificate number is required when organic certified is ticked.")

    return {"stockUpdateValid": not errors, "validationErrors": errors}
