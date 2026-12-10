# Inventory Management – Camunda 8 + Python + MongoDB

Three pools, all executable: **Producer Stock Update**, **Inventory Management** (Marketplace) and **Customer Orders**.
16 Python job workers read/write MongoDB and publish the messages that connect the pools.

## 1. One-time setup
```bash
python -m venv .venv && source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
python -m pytest -q                                       
```

```bash
python seed_db.py
python check_connection.py 
```

## 2. Deploy the model
```bash
python deploy.py           # BPMN + both forms, with the prefix applied
```

## 3. Run the workers (leave running)
```bash
python main.py             # "16 workers registered … Waiting for jobs"
```

## 4. Test every path
| Step | Do this | You should see |
|---|---|---|
| Stock in | Tasklist → **Processes** → *Producer Stock Update* → fill form: `SUP-001`, `SKU-APPLE-001`, `20`, `kg`, tick organic, cert `ORG-UK-1001` | Operate: Marketplace "Stock is updated" instance runs to *Stock listed*; Producer waits at nothing (movers run automatically) |
| Warehouse | Tasklist → task **Stock is inspected** → tick boxes → Record inspection | Mongo: `shipment_inspections` row; `products.SKU-APPLE-001.quantityOnHand` **+20 (once)**; shipment `received` |
| Order | `python start_instance.py order --sku SKU-EGGS-001 --qty 4` | Customer instance → Marketplace order instance; stock −4; Customer reaches *Customer receives order*; `orders` status `dispatched`, `confirmed: true` |
| Bad data | Producer form with `SUP-003` (inactive) or an unknown SKU | Incident on *Inventory system updates* with the validation message (fix data → *Retry* in Operate) |
| Too much | Order 999 of `SKU-HONEY-001` | Incident on *Stock levels updated*: "Insufficient stock" |

`python start_instance.py producer` starts a Producer instance from the command line (then use Tasklist for the form).

## 5. How the pieces connect
```
Producer: form → farmerInventoryUpdate → publishStockToMarketplace --stockUpdated--▶ Marketplace (listing/certification)
          → sendStockToMovers -shipmentOrder→ (movers) → shipmentSent --stockShipment--▶ Marketplace warehouse
Warehouse: Stock is inspected (form) → recordInspection → stored → recordReceivedStock  (adds stock once)
Customer:  orderSent --orderPlaced--▶ Marketplace: orderSend ∥ deductOrderStock → deliverySent -DeliverySentMessage▶ Customer
                                                    confirmOrder -orderConfirmed▶ Customer ("Awaiting confirmation")
```
Correlation keys are `shipmentID` (stock) and `orderId` (orders). Message *start* events also get a unique key
per shipment/order, otherwise Zeebe would refuse to start a second instance while the first is still running.

## 6. Troubleshooting
| Symptom | Cause / fix |
|---|---|
| Jobs never picked up | `CAMUNDA_PREFIX` differs between what was deployed and `main.py`; or API client lacks cluster scopes |
| Deploy rejected: message start name already exists | Another group/old model uses the same start-message name → use a unique `CAMUNDA_PREFIX` |
| Incident "form not found" | Forms weren't deployed with the BPMN (`python deploy.py` includes them) |
| Incident on a gateway | A variable is missing/not boolean – check the variables tab in Operate |
| 401/403 | Wrong client id/secret, or client created for another cluster |
| `ServerSelectionTimeoutError` | `MONGODB_URI` not reachable from this machine (uni VPN / IP allow-list) |

## Notes
* Stock changes are atomic and idempotent (`products.appliedRefs`), so Camunda job retries never double-count.
* The producer step does **not** add stock; only the warehouse receipt does. A failed inspection never blocks the shipment.
* Layout: `services.py` = business logic, `workers.py` = Camunda glue, `database/` = Mongo, `tests/` = pytest.
