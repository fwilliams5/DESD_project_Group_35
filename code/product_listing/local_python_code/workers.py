import asyncio
import logging
from uuid import uuid5, NAMESPACE_URL

from camunda_orchestration_sdk import (
    CamundaAsyncClient,
    ConnectedJobContext,
    WorkerConfig,
    MessagePublicationRequest,
    MessagePublicationRequestVariables
)

from local_python_code.validation import (
    validate_product_information
)

from local_python_code.certification import (
    check_service_availability,
    check_organic_certification
)

from local_python_code.product_service import (
    publish_product
)


logger = logging.getLogger(__name__)




async def publish_message(job, message_name, data):
    """Publish a message to another Camunda process."""

    listing_id = data["listingID"]

    message_id = f"{message_name}:{listing_id}"

    await job.client.publish_message(
        data=MessagePublicationRequest(
            name=f"g35-pl-{message_name}",
            correlation_key=listing_id,
            message_id=message_id,
            time_to_live=60000,
            variables=(
                MessagePublicationRequestVariables.from_dict(
                    data
                )
            )
        )
    )

    logger.info(
        "Published message %s for listing %s",
        message_name,
        listing_id
    )



# Worker 1: Submit product listing


async def send_product_listing(job: ConnectedJobContext):
    """Send product information to the Marketplace process."""

    data = job.variables.to_dict()


    listing_id = str(
        uuid5(NAMESPACE_URL, f"product-listing:{job.job_key}")
    )

    data["listingID"] = listing_id

    data.setdefault("organicClaimed", False)
    data.setdefault("wantsOrganicCertification", False)
    data.setdefault("serviceSimulationMode", "available")

    await publish_message(
        job,
        "product-listing-submitted",
        data
    )

    return {
        "listingID": listing_id,
        "listingStatus": "submitted"
    }



# Worker 2: Validate product information


async def validate_product(job: ConnectedJobContext):
    """Execute product information validation."""

    data = job.variables.to_dict()

    result = await asyncio.to_thread(
        validate_product_information,
        data
    )

    logger.info(
        "Validation result: %s",
        result["informationValid"]
    )

    return result



# Worker 3: Send validation failure


async def send_validation_failure(job: ConnectedJobContext):
    """Return validation errors to the Producer process."""

    data = job.variables.to_dict()

    data["listingStatus"] = "rejected"

    await publish_message(
        job,
        "product-listing-validation-failed",
        data
    )

    return {
        "listingStatus": "rejected"
    }



# Worker 4: Request organic certification


async def request_organic_certification(
    job: ConnectedJobContext
):
    """Start the External Certification process."""

    data = job.variables.to_dict()

    await publish_message(
        job,
        "organic-certification-requested",
        data
    )

    return {
        "certificationRequested": True
    }



# Worker 5: Check service availability


async def check_availability(job: ConnectedJobContext):
    """Determine simulated certification service availability."""

    data = job.variables.to_dict()

    result = check_service_availability(data)

    logger.info(
        "Service available: %s",
        result["serviceAvailable"]
    )

    return result


# Worker 6: Check organic certification


async def verify_certification(job: ConnectedJobContext):
    """Verify a producer's organic certification."""

    data = job.variables.to_dict()

    result = await asyncio.to_thread(
        check_organic_certification,
        data["producerID"]
    )

    logger.info(
        "Certification valid: %s",
        result["certificationValid"]
    )

    return result



# Worker 7: Send organic approval


async def send_organic_approval(job: ConnectedJobContext):
    """Return successful certification to the Marketplace."""

    data = job.variables.to_dict()

    if data.get("certificationValid") is not True:
        raise ValueError(
            "Cannot approve an unverified certification."
        )

    result = {
        "listingID": data["listingID"],
        "certificationValid": True,
        "certificationStatus": "verified"
    }

    if "reviewComments" in data:
        result["reviewComments"] = data["reviewComments"]

    if "certificateID" in data:
        result["certificateID"] = data["certificateID"]

    await publish_message(
        job,
        "certification-result",
        result
    )

    return result


# Worker 8: Send non-organic approval


async def send_non_organic_approval(
    job: ConnectedJobContext
):
    """Return an unsuccessful or unclaimed certification."""

    data = job.variables.to_dict()

    if (
        data.get("organicClaimed")
        or data.get("wantsOrganicCertification")
    ):
        status = "not_verified"
    else:
        status = "not_claimed"

    result = {
        "listingID": data["listingID"],
        "certificationValid": False,
        "certificationStatus": status
    }

    if "reviewComments" in data:
        result["reviewComments"] = data["reviewComments"]

    await publish_message(
        job,
        "certification-result",
        result
    )

    return result


# Worker 9: Upload organic product


async def upload_organic_product(job: ConnectedJobContext):
    """Publish a verified organic product to MongoDB."""

    data = job.variables.to_dict()

    result = await asyncio.to_thread(
        publish_product,
        data,
        True
    )

    logger.info(
        "Organic product published: %s",
        result["listingID"]
    )

    return result



# Worker 10: Upload non-organic product


async def upload_non_organic_product(
    job: ConnectedJobContext
):
    """Publish a non-organic product to MongoDB."""

    data = job.variables.to_dict()

    result = await asyncio.to_thread(
        publish_product,
        data,
        False
    )

    logger.info(
        "Non-organic product published: %s",
        result["listingID"]
    )

    return result


# --------------------------------------------------
# Worker registration
# --------------------------------------------------

WORKER_HANDLERS = {
    "send-product-listing": send_product_listing,
    "validate-product-information": validate_product,
    "send-validation-failure": send_validation_failure,
    "request-organic-certification": request_organic_certification,
    "check-service-availability": check_availability,
    "check-organic-certification": verify_certification,
    "send-organic-approval": send_organic_approval,
    "send-non-organic-approval": send_non_organic_approval,
    "upload-organic-product": upload_organic_product,
    "upload-non-organic-product": upload_non_organic_product
}


def register_workers(client: CamundaAsyncClient):
    """Register all product listing workers with Camunda."""

    for job_type, handler in WORKER_HANDLERS.items():

        client.create_job_worker(
            config=WorkerConfig(
                job_type=f"g35-pl-{job_type}",
                job_timeout_milliseconds=30000,
                max_concurrent_jobs=5,
                worker_name=f"product-listing-{job_type}"
            ),
            callback=handler,
            execution_strategy="async"
        )

        logger.info("Registered worker: %s", job_type)
