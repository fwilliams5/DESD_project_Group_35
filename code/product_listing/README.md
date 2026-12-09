
# Product Listing – DESD Group 35

## Overview

The Product listing functionality implements an executable business process for a local producer marketplace.
Producers can submit product info, validate their details and claim an organic certification and publish these to a linked MongoDB database.

The implementation integrates Camunda 8 SaaS with local Python job
workers and MongoDB Atlas.

## Implemented Functionality

- Product listing submission through user task forms.
- Product information and producer validation.
- Organic certification verification.
- Non organic product publication.
- Organic product publication.
- Cross process message communication.
- Service availability checking.
- Retry handling and manual certification review.
- Protection against duplicate products during job retries.

## Tech

| Stack | Purpose |
|---|---|
| Python 3.14.2 | Business logic and job workers |
| Camunda 8 SaaS | Business processes |
| BPMN 2.0 | Executable operational process modelling |
| FEEL | Gateway conditions and process expressions |
| Camunda Forms | Producer input|
| MongoDB Atlas | database storage |
| PyMongo | Python database integration |
| Camunda Orchestration SDK | Camunda API and job worker integration |

## System Architecture

The implementation consists of three executable BPMN processes:

1. Producer – submits product information.
2. Marketplace – validates and publishes product listings.
3. External Certification – verifies organic certification.

The external certification service is simulated using MongoDB
certification records and configurable service availability behaviour.

Camunda creates the processes and delegates service and send
tasks to local Python workers. Python then implements the business logic,
communicates with MongoDB and publishes messages between processes.

A unique listingID is used to correlate messages and associate
product records with their audit records.

## Project Structure

```text
product_listing/
├── database/
│   ├── __init__.py
│   ├── connection.py
│   ├── repositories.py
│   └── setup_database.py
├── local_python_code/
│   ├── __init__.py
│   ├── certification.py
│   ├── product_service.py
│   ├── validation.py
│   └── workers.py
├── main.py
├── requirements.txt
├── requirements-test.txt
├── .env.example
└── README.md
```

The executable BPMN model and Camunda forms are located in
`models/executables/` at the repo root.

## Installation

Navigate to the Product Listing directory from the repository root:

```bash
cd code/product_listing
```

Create and activate a Python virtual environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Install the required dependencies:

```bash
python -m pip install -r requirements.txt
```

Verify the dependencies:

```bash
python -m pip check
```

## MongoDB Config

create a local environment file if one does not already exist:

```bash
cp -n .env.example .env
```

Configure the following variables in `.env` using authorised
MongoDB Atlas credentials:

- MONGODB_URI
- MONGODB_DATABASE

The database used during development is `desd_marketplace`.

the MongoDB Atlas network access configuration must permit the
IP address of the machine running the application.

Test the database connection:

```bash
python -m database.connection
```

Initialise the development database:

```bash
python -m database.setup_database
```

The setup script creates the required collections, indexes and
synthetic producer and certification records.

Only run the setup script against an authorised development database.

## Camunda Configuration

An authorised Camunda SaaS API client with Orchestration Cluster API
access is required.

Download the environment credentials from Camunda Console and save
them locally as `credentials-env.sh`.

Load the credentials:

```bash
source ./credentials-env.sh

export CAMUNDA_REST_ADDRESS="${ZEEBE_REST_ADDRESS:?REST address missing}"

export CAMUNDA_CLIENT_ID="${CAMUNDA_CLIENT_ID:-${ZEEBE_CLIENT_ID:?Client ID missing}}"

export CAMUNDA_CLIENT_SECRET="${CAMUNDA_CLIENT_SECRET:-${ZEEBE_CLIENT_SECRET:?Client secret missing}}"

export CAMUNDA_AUTH_STRATEGY=OAUTH
```

The BPMN model and both Camunda forms must be deployed to the
same authorised Camunda cluster.

## Running the App

After configuring MongoDB and Camunda credentials, execute:

```bash
python main.py
```

The application establishes the database connection and registers
ten asynchronous Camunda job workers.

the application continuously polls Camunda for available jobs - instances
It must remain running while process instances require Python
service or send task execution.

, press Control + C to end.

## Camunda Job Workers

All Product Listing job types use the `g35-pl-` naming to reduce
the risk of conflicts with other applications on the shared cluster.

| Job Type | Responsibility |
|---|---|
| g35-pl-send-product-listing | Submit product information to Marketplace |
| g35-pl-validate-product-information | Validate listing and producer information |
| g35-pl-send-validation-failure | Return rejected information for resubmission |
| g35-pl-request-organic-certification | Request certification verification |
| g35-pl-check-service-availability | Check simulated service availability |
| g35-pl-check-organic-certification | Verify certification records |
| g35-pl-send-organic-approval | Return an approved certification result |
| g35-pl-send-non-organic-approval | Return a non-organic result |
| g35-pl-upload-organic-product | Publish an organic product |
| g35-pl-upload-non-organic-product | Publish a non-organic product |

## Database Collections

| Collection | Purpose |
|---|---|
| producers | Producer identity and account status |
| products | Published product listings |
| certifications | Simulated organic certification records |
| audit_logs | Product publication audit records |

## Testing and Verification

The implementation has been tested through individual business logic
checks, database connectivity checks, worker registration checks,
message publication checks and live camunda process execution.

The following end to end scenarios have been successfully verified:

- Valid organic product listing.
- Non-organic product listing.

Both scenarios successfully executed the relevant BPMN processes,
invoked local Python workers and created persistent product and
audit records in MongoDB Atlas.

More is to be tested but these will be limitation cases and rejected services.


## Security

Sensitive credentials - dont commit to GIT

The following local resources are excluded through `.gitignore`:

- .env
- credentials-env.sh
- .venv/
- Python cache files

The committed `.env.example` contains configuration placeholders
only.

## Current Limitations

- External certification is simulated rather than connected to a
  real certification authority.
- Producer and certification records are synthetic development data.
- The retry timer is configured for accelerated development testing
  and must be reviewed before final submission.
- Product publication and audit logging are separate database writes
  rather than a single atomic transaction.
