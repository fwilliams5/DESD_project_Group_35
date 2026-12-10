import asyncio
import json
import re
from pathlib import Path
from types import SimpleNamespace

import pytest

import services
import workers
from bpmn_tools import SRC, apply_prefix

ROOT = Path(__file__).resolve().parents[1]
XML = SRC.read_text(encoding="utf-8")


def test_every_job_type_in_bpmn_has_a_worker_and_vice_versa():
    in_bpmn = set(re.findall(r'<zeebe:taskDefinition type="([^"]+)"', XML))
    assert in_bpmn == set(services.HANDLERS), (in_bpmn ^ set(services.HANDLERS))


def test_every_published_message_exists_in_bpmn():
    declared = set(re.findall(r'<bpmn:message id="[^"]+" name="([^"]+)"', XML))
    published = {services.STOCK_UPDATED, services.SHIPMENT_ORDER, services.STOCK_SHIPMENT,
                 services.ORDER_PLACED, services.ORDER_CONFIRMED, services.DELIVERY_SENT}
    assert published <= declared, published - declared


def test_forms_ids_match_bpmn_and_keys_match_code():
    ids = set(re.findall(r'formId="([^"]+)"', XML))
    forms = {json.loads(p.read_text())["id"]: json.loads(p.read_text())
             for p in (ROOT / "forms").glob("*.form")}
    assert ids == set(forms)
    keys = {c["key"] for c in forms["Form_0n9u02y"]["components"] if "key" in c}
    assert {"producerId", "productSku", "quantityAvailable", "unit",
            "organicCertified", "certificateNumber"} <= keys
    ikeys = {c["key"] for c in forms["stock-is-inspected-00n3nrl"]["components"] if "key" in c}
    assert {"weightChecked", "productsChecked", "originChecked", "destinationChecked",
            "organicCertificateChecked", "stockMatchesOrder", "additionalNotes"} <= ikeys


def test_prefix_applies_to_jobs_and_messages_only():
    out = apply_prefix(XML, "g35-inv-")
    assert out.count('type="g35-inv-') == len(re.findall(r'<zeebe:taskDefinition', XML))
    assert 'name="g35-inv-stockUpdated"' in out and 'name="g35-inv-orderPlaced"' in out
    assert 'id="Process_0qzpv24"' in out
    assert apply_prefix(out, "g35-inv-") == out          # idempotent
    assert apply_prefix(XML, "") == XML


def test_correlation_keys_are_modelled_for_catch_events():
    for name, key in [("shipmentOrder", "=shipmentID"), ("orderConfirmed", "=orderId"),
                      ("DeliverySentMessage", "=orderId")]:
        m = re.search(rf'<bpmn:message id="[^"]+" name="{name}">.*?correlationKey="([^"]+)"', XML, re.S)
        assert m and m.group(1) == key, name


class FakeClient:
    def __init__(self, raise_conflict=False):
        self.sent, self.raise_conflict = [], raise_conflict

    async def publish_message(self, *, data):
        self.sent.append(data)
        if self.raise_conflict:
            from camunda_orchestration_sdk.errors import ConflictError
            raise ConflictError(status_code=409, content=b"dup")


def fake_job(variables, client):
    return SimpleNamespace(variables=SimpleNamespace(to_dict=lambda: variables),
                           process_instance_key="PI-1", job_key="J-1", client=client)


def test_worker_wrapper_completes_with_outputs_and_publishes_prefixed_message(monkeypatch):
    monkeypatch.setenv("CAMUNDA_PREFIX", "g35-inv-")
    client = FakeClient()
    job = fake_job({"producerId": "SUP-001", "productSku": "SKU-APPLE-001",
                    "quantityAvailable": 3, "unit": "kg", "organicCertified": False}, client)
    handler = workers._make_handler("farmerInventoryUpdate", services.HANDLERS["farmerInventoryUpdate"])
    outputs = asyncio.run(handler(job))
    assert outputs["shipmentID"] and outputs["quantity"] == 3

    job2 = fake_job(outputs, client)
    asyncio.run(workers._make_handler("shipmentSent", services.HANDLERS["shipmentSent"])(job2))
    req = client.sent[0]
    assert req.name == "g35-inv-stockShipment" and req.correlation_key == outputs["shipmentID"]
    assert req.message_id == f"g35-inv-stockShipment:{outputs['shipmentID']}"
    assert req.variables.to_dict()["productSku"] == "SKU-APPLE-001"


def test_duplicate_publish_conflict_is_ignored():
    client = FakeClient(raise_conflict=True)
    asyncio.run(workers.publish(fake_job({}, client), services.Msg("orderPlaced", "O-1", {"a": 1})))
    assert len(client.sent) == 1                          # tried once, no exception raised
