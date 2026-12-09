from datetime import datetime, timezone

from database.connection import get_database


def get_producer(producer_id):
    """retrieve a producer using their unique ID."""

    db = get_database()

    return db.producers.find_one(
        {"producerID": producer_id}
    )


def get_certification(producer_id):
    """retrieve a producers organic certification."""

    db = get_database()

    return db.certifications.find_one(
        {"producerID": producer_id}
    )


def get_product(listing_id):
    """retrieve an existing product listing."""

    db = get_database()

    return db.products.find_one(
        {"listingID": listing_id}
    )


def save_product(product):
    """persist a product without creating duplicate listings."""

    db = get_database()

    document = product.copy()
    document["createdAt"] = datetime.now(timezone.utc)

    db.products.update_one(
        {"listingID": document["listingID"]},
        {"$setOnInsert": document},
        upsert=True
    )

    return get_product(document["listingID"])


def create_audit_log(
    listing_id,
    producer_id,
    action,
    details=None
):
    """record a workflow operation without duplicate audit events."""

    db = get_database()

    event_id = f"{listing_id}:{action}"

    audit_document = {
        "_id": event_id,
        "listingID": listing_id,
        "producerID": producer_id,
        "action": action,
        "timestamp": datetime.now(timezone.utc),
        "details": details if details is not None else {}
    }

    db.audit_logs.update_one(
        {"_id": event_id},
        {"$setOnInsert": audit_document},
        upsert=True
    )

    return event_id