import asyncio

from dotenv import load_dotenv

load_dotenv()

from camunda_orchestration_sdk import CamundaAsyncClient  # noqa: E402

from database.connection import get_database  # noqa: E402


async def main():
    db = get_database()
    db.command("ping")
    print(f"MongoDB OK  (database: {db.name})")
    async with CamundaAsyncClient() as client:
        topology = await client.get_topology()
        print("Camunda OK  (cluster version:", getattr(topology, "gateway_version", "?"), ")")


if __name__ == "__main__":
    asyncio.run(main())
