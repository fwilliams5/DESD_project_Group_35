from datetime import datetime, timezone, timedelta

from pymongo import ASCENDING, DESCENDING

from database.connection import get_database, close_connection


def create_collections(db):
    """create the required marketplace collections."""

    collections = [
        "producers",
        "products",
        "certifications",
        "audit_logs"
    ]

    existing = db.list_collection_names()

    for name in collections:
        if name not in existing:
            db.create_collection(name)
            print(f"Created collection: {name}")
        else:
            print(f"Collection already exists: {name}")


def create_indexes(db):
    """create indexes for uniqueness and efficient queries."""

    db.producers.create_index(
        [("producerID", ASCENDING)],
        unique=True
    )

    db.products.create_index(
        [("listingID", ASCENDING)],
        unique=True
    )

    db.products.create_index(
        [("producerID", ASCENDING)]
    )

    db.products.create_index(
        [("productName", ASCENDING)]
    )

    db.certifications.create_index(
        [("producerID", ASCENDING)],
        unique=True
    )

    db.audit_logs.create_index(
        [
            ("listingID", ASCENDING),
            ("timestamp", DESCENDING)
        ]
    )

    print("Database indexes created successfully.")


def seed_producers(db):
    """Insert synthetic producers for workflow testing."""

    producers = [
        {
            "producerID": "P001",
            "producerName": "Bristol Organic Farm",
            "active": True
        },
        {
            "producerID": "P002",
            "producerName": "Avon Valley Produce",
            "active": True
        },
        {
            "producerID": "P003",
            "producerName": "South Gloucestershire Farm",
            "active": True
        },
        {
            "producerID": "P004",
            "producerName": "Inactive Test Producer",
            "active": False
        }
    ]

    for producer in producers:
        db.producers.update_one(
            {"producerID": producer["producerID"]},
            {"$setOnInsert": producer},
            upsert=True
        )

    print("Sample producers created successfully.")


def seed_certifications(db):
    """insert simulated organic certification records."""

    now = datetime.now(timezone.utc)

    certifications = [
        {
            "producerID": "P001",
            "certificateID": "CERT001",
            "valid": True,
            "expiryDate": now + timedelta(days=365),
            "simulated": True
        },
        {
            "producerID": "P002",
            "certificateID": "CERT002",
            "valid": False,
            "expiryDate": now + timedelta(days=365),
            "simulated": True
        },
        {
            "producerID": "P003",
            "certificateID": "CERT003",
            "valid": True,
            "expiryDate": now - timedelta(days=30),
            "simulated": True
        }
    ]

    for certification in certifications:
        db.certifications.update_one(
            {"producerID": certification["producerID"]},
            {"$setOnInsert": certification},
            upsert=True
        )

    print("Sample certifications created successfully.")

#USE OF AI HERE TO HELP GUIDE ON GENERATING DB - UNDERSTOOD CODE - COMMENTS HERE

def setup_database():
    """initialise the marketplace database."""

    db = get_database() # retrieve the connection to the mongoDB marketplace database

    create_collections(db)
    create_indexes(db) #create indexes to improve query performance and prevent duplicate IDs
    seed_producers(db)  #populate the database with sample producer accounts for testing
    seed_certifications(db)

    print("\nDatabase setup complete.") #ensure evidence of db setup
    print(f"Database: {db.name}")
    print(f"Producers: {db.producers.count_documents({})}") #producer count setup
    print(f"Products: {db.products.count_documents({})}")
    print(f"Certifications: {db.certifications.count_documents({})}")
    print(f"Audit logs: {db.audit_logs.count_documents({})}") #audit log count


if __name__ == "__main__":
    try:
        setup_database()
    finally: #always close the mongoDB connection - even if an error occurs
        # during database setup - to release connection resource
        close_connection()