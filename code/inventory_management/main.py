import asyncio
import logging
import os

from dotenv import load_dotenv

load_dotenv()  # Run before Camunda

from camunda_orchestration_sdk import CamundaAsyncClient  # noqa: E402

from database.repositories import ensure_indexes  # noqa: E402
from workers import prefix, register_workers  # noqa: E402

logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO"),
    format="%(asctime)s %(levelname)-7s %(name)s: %(message)s",
)


async def main():
    ensure_indexes()
    async with CamundaAsyncClient() as client:
        types = register_workers(client)
        print(f"{len(types)} workers registered (prefix={prefix()!r}). "
              "Waiting for jobs - Ctrl+C to stop.")
        await client.run_workers()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
