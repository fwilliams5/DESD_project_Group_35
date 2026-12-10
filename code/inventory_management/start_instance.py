import argparse
import asyncio
import uuid

from dotenv import load_dotenv

load_dotenv()

from camunda_orchestration_sdk import CamundaAsyncClient, ProcessCreationById  # noqa: E402
from camunda_orchestration_sdk.models.process_instance_creation_instruction_by_id_variables import (  # noqa: E402,E501
    ProcessInstanceCreationInstructionByIdVariables,
)

PRODUCER_PROCESS = "Process_0cx8hdc"
CUSTOMER_PROCESS = "Process_0lx2ob3"


async def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="what", required=True)
    sub.add_parser("producer")
    o = sub.add_parser("order")
    o.add_argument("--sku", required=True)
    o.add_argument("--qty", type=float, required=True)
    o.add_argument("--customer", default="CUST-001")
    o.add_argument("--order-id", default=None)
    args = ap.parse_args()

    if args.what == "producer":
        process_id, variables = PRODUCER_PROCESS, {}
    else:
        qty = int(args.qty) if args.qty.is_integer() else args.qty
        process_id = CUSTOMER_PROCESS
        variables = {"orderId": args.order_id or f"ORD-{uuid.uuid4().hex[:8].upper()}",
                     "productSku": args.sku, "quantity": qty, "customerId": args.customer}

    async with CamundaAsyncClient() as client:
        result = await client.create_process_instance(data=ProcessCreationById(
            process_definition_id=process_id,
            variables=ProcessInstanceCreationInstructionByIdVariables.from_dict(variables),
        ))
    print("Started", process_id, "instance", result.process_instance_key, variables or "")


if __name__ == "__main__":
    asyncio.run(main())
