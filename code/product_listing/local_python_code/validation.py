from decimal import Decimal, InvalidOperation

from database.repositories import get_producer


def validate_product_information(data):
    """validate product information before certification."""

    errors = []

    product_name = data.get("productName")
    description = data.get("productDescription")
    price = data.get("price")
    stock_quantity = data.get("stockQuantity")
    producer_id = data.get("producerID")
    organic_claimed = data.get("organicClaimed")
    wants_certification = data.get(
        "wantsOrganicCertification"
    )

    # validate product name.
    if not isinstance(product_name, str) or not product_name.strip():
        errors.append("Product name is required.")

    # validate product description.
    if not isinstance(description, str) or not description.strip():
        errors.append("Product description is required.")

    # validate product price.
    try:
        if isinstance(price, bool) or not isinstance(
            price, (int, float, Decimal)
        ):
            raise ValueError

        decimal_price = Decimal(str(price))

        if not decimal_price.is_finite() or decimal_price <= 0:
            raise ValueError

        if decimal_price != decimal_price.quantize(
            Decimal("0.01")
        ):
            errors.append(
                "price must have no more than two decimal places."
            )

    except (InvalidOperation, ValueError, TypeError):
        errors.append("Price must be a positive number.")

    # Validate stock quantity.
    if (
        type(stock_quantity) is not int
        or stock_quantity < 0
    ):
        errors.append(
            "stock quantity must be a non-negative whole number."
        )

    # Validate producer identity and account status.
    if not isinstance(producer_id, str) or not producer_id.strip():
        errors.append("Producer ID is required.")

    else:
        producer = get_producer(producer_id)

        if producer is None:
            errors.append("Producer does not exist.")

        elif producer.get("active") is not True:
            errors.append("Producer account is inactive.")

    # Validate organic certification choices.
    if not isinstance(organic_claimed, bool):
        errors.append("organic claimed must be Boolean.")

    if not isinstance(wants_certification, bool):
        errors.append(
            "organic certification request must be Boolean."
        )

    # Return process variables for Camunda.
    return {
        "informationValid": len(errors) == 0,
        "validationErrors": errors
    }