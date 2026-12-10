# Inventory Management – Testing

## Development Testing
- Producer form validation checks: 7 passed.
- Stock-in flow and idempotent receipt checks: 2 passed.
- Customer order flow and stock deduction checks: 4 passed.
- BPMN, form and worker configuration checks: 5 passed.
- Message publication and retry checks: 2 passed.
- Total: 20 successful development checks.

Development checks use a permanent pytest suite (`tests/`) with a mock MongoDB and fake Camunda jobs, so no cluster is needed.

## BPMN Integrity Checks
The model was checked with a script and deployed to the cluster (3 processes at v4, 2 forms at v3).
- XML is well formed and all 220 element IDs are unique.
- Three executable processes: Inventory Management (24 nodes), Producer Stock Update (13), Customer Orders (8).
- Every node is reachable from a start event, there are no dead ends and no dangling sequence flows.
- No implicit splits or joins; the exclusive gateway with two outgoing flows has a default flow.
- All 16 job types in the model match the 16 Python workers.
- Both user tasks are linked to forms with matching IDs (`Form_0n9u02y`, `stock-is-inspected-00n3nrl`).
- Every message catch event and receive task has a correlation key (`shipmentID` or `orderId`).
- All 5 message flows connect valid elements and every element has a diagram shape.
- Two declared messages (`waitStockUpdateInfo`, `orderId`) are unused and harmless.

## End to end testing in user task forms
| Scenario | Result |
|---|---|
| Producer stock update through to warehouse inspection form | PASS |
| Customer order deducts stock in MongoDB | PASS |
| Warehouse receipt adds stock once in MongoDB | Pending |
| Exception flow integration testing | Pending |

## Test Runs – 9th of December 2026

### Test 1 – Producer form to warehouse inspection
- Submitted the producer form in Tasklist: SUP-001, SKU-APPLE-001, 20 kg, organic certified, certificate ORG-UK-1001.
- Python validation accepted the form and registered the shipment.
- Stock update and shipment messages started a new Inventory Management instance (version 5).
- Marketplace created the *Stock is inspected* task and the inspection form was completed in Tasklist.

### Test 2 – Customer order and stock deduction
- Placed an order for 4 units of SKU-APPLE-001 with `start_instance.py` (order ORD-CE2D3549).
- Stock before the order: 50 on hand, 50 online.
- Workers lost their connection to the cluster for a short time and resumed polling once it returned.
- The waiting order completed and stock after the order was 46 on hand, 46 online.

## Issues Found During Testing
| Issue | Cause | Resolution |
|---|---|---|
| Incident: form not found (`stock-is-inspected-00n3nrl`) | Forms were not deployed with the BPMN | Deployed the BPMN and both forms with `deploy.py`, then retried |
| Incident: `shipmentID` missing on *Record Warehouse Inspection* | Old test instance started before the new workers | Cancelled the old instance and started a fresh run |
| Workers: "All connection attempts failed" | Temporary network loss to the cluster | Connection returned, jobs stayed on the cluster and ran |

## Final Testing Results
- Development checks - 20 passed.
- BPMN integrity checks - 10 passed.
- Total recorded verification checks - 30 passed.
- End to end execution scenarios - 2/4 passed, 2 pending.
- [ screenshot evidence](tests/Screenshots/)

Remaining scenarios (stock receipt in MongoDB and exception flows) will be recorded here once run.
