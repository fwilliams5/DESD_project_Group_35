
# Product Listing – Deployment

## Environment
- Camunda 8 SaaS – UWE Frenchay 2026.
- Python 3.14.2 and Camunda Orchestration SDK 9.0.6.
- MongoDB Atlas – desd_marketplace.

## Deployed Resources
- product_listing.bpmn
- product_listing.form
- organic_certification.form

## Execution
- Configure credentials and activate the virtual environment.
- Run `python main.py` to initialise all ten workers.
- Start the Producer process and submit the product listing form.
- Monitor execution through Camunda Operate and MongoDB Atlas.

## Outcome
Deployment, API connectivity and end-to-end publication verified.
