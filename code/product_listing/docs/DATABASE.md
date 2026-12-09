
# Database Architecture – Product Listing

## Overview

MongoDB Atlas was chosen as it has persistent storage.
Python communicates with MongoDB using PyMongo, separating database operations from business logic.

## Database Configuration

- Database: `desd_marketplace`
- Authentication: MongoDB Atlas credentials
- Configuration: Local `.env` file
- Connection management: Reusable MongoClient

## Collections

| Collection | Purpose | Main Fields |
|---|---|---|
| producers | Producer identity and account status | producerID, active |
| products | Published product listings | listingID, producerID, productName, price, stockQuantity, isOrganic, listingStatus |
| certifications | Simulated organic certification records | producerID, certificateID, valid, expiryDate |
| audit_logs | Product publication traceability | listingID, producerID, action, timestamp, details |

## Database Implementation

- `connection.py` – Establishes and manages MongoDB connectivity.
- `setup_database.py` – Creates collections, indexes and synthetic test records.
- `repositories.py` – Provides database retrieval, publication and audit functions.

## Data Integrity

- Unique indexes on producerID, listingID and certification producerID in their respective collections.
- Compound index on listingID and timestamp for audit retrieval.
- Decimal128 storage for accurate monetary values.
- Product and producer validation before publication.
- Upsert operations prevent duplicate product records during retries.
- Deterministic audit identifiers prevent duplicate publication events.

## Development Test Data

| Producer | Account Status | Certification |
|---|---|---|
| P001 | Active | Valid |
| P002 | Active | Invalid |
| P003 | Active | Expired |
| P004 | Inactive | None |

## Security, Testing and Limitations

Database connectivity, CRUD operations and live organic and non-organic publication have been verified.
Certification records are simulated - schema validation and atomic product or audit transactions are not implemented.
