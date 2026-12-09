import asyncio
import logging
import os

from camunda_orchestration_sdk import CamundaAsyncClient

from database.connection import (
    test_connection,
    close_connection
)

from local_python_code.workers import (
    register_workers,
    WORKER_HANDLERS
)


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)

logger = logging.getLogger(__name__)


def validate_environment():
    """Ensure required Camunda configuration is available."""

    required_variables = [
        "CAMUNDA_REST_ADDRESS",
        "CAMUNDA_CLIENT_ID",
        "CAMUNDA_CLIENT_SECRET",
        "CAMUNDA_AUTH_STRATEGY"
    ]

    missing = [
        name for name in required_variables
        if not os.getenv(name)
    ]

    if missing:
        raise RuntimeError(
            f"Missing environment variables: {', '.join(missing)}"
        )


async def main():
    """Initialise and run the product listing application."""

    logger.info("Starting DESD Product Listing application.")

    validate_environment()

    try:
        # vvrify MongoDB connectivity
        await asyncio.to_thread(test_connection)

        logger.info("MongoDB connection successful.")

        # initialise the Camunda client.
        client = CamundaAsyncClient()

        logger.info("Camunda client initialised.")

        # register all product listing workers
        register_workers(client)

        logger.info(
            "%s Camunda workers registered.",
            len(WORKER_HANDLERS)
        )

        logger.info("Starting Camunda job workers.")

        # keep workers running
        await client.run_workers()

    finally:
        close_connection()
        logger.info("MongoDB connection closed.")


if __name__ == "__main__":
    try:
        asyncio.run(main())

    except KeyboardInterrupt:
        logger.info("Product Listing application stopped.")