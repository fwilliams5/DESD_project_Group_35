import asyncio
import logging
import os

from camunda_orchestration_sdk import (
    CamundaAsyncClient,
    ConnectedJobContext,
    MessagePublicationRequest,
    MessagePublicationRequestVariables,
    WorkerConfig,
)
from camunda_orchestration_sdk.errors import ConflictError

import services

log = logging.getLogger(__name__)


def prefix():
    return os.getenv("CAMUNDA_PREFIX", "")


def message_ttl_ms():
    return int(os.getenv("MESSAGE_TTL_MS", "300000"))


async def publish(job: ConnectedJobContext, msg: services.Msg):
    name = prefix() + msg.name
    key = str(msg.key or "")
    request = MessagePublicationRequest(
        name=name,
        correlation_key=key,
        time_to_live=message_ttl_ms(),
        message_id=f"{name}:{key}",
        variables=MessagePublicationRequestVariables.from_dict(msg.variables),
    )
    try:
        await job.client.publish_message(data=request)
        log.info("Published %s (key=%s)", name, key)
    except ConflictError:
        log.info("Message %s (key=%s) was already published - ignoring duplicate", name, key)


def _make_handler(job_type, fn):
    async def handler(job: ConnectedJobContext):
        variables = job.variables.to_dict()
        ctx = services.Ctx(str(job.process_instance_key), str(job.job_key))
        # pymongo is blocking: keep it off the event loop.
        outputs, messages = await asyncio.to_thread(fn, variables, ctx)
        for msg in messages:
            await publish(job, msg)
        log.info("%s done (instance %s)", job_type, ctx.process_instance_key)
        return outputs

    handler.__name__ = f"handle_{job_type}"
    return handler


def register_workers(client: CamundaAsyncClient):
    for job_type, fn in services.HANDLERS.items():
        full_type = prefix() + job_type
        client.create_job_worker(
            config=WorkerConfig(
                job_type=full_type,
                job_timeout_milliseconds=30_000,
                max_concurrent_jobs=5,
                worker_name=f"inventory-{job_type}",
            ),
            callback=_make_handler(job_type, fn),
            execution_strategy="async",
        )
        log.info("Registered worker for job type: %s", full_type)
    return list(services.HANDLERS)
