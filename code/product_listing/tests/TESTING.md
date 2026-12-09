
# Product Listing – Testing

## Development Testing
- Database repository checks: 6 passed.
- Product validation checks: 13 passed.
- Certification and availability checks: 12 passed.
- Product publication and audit checks: 10 passed.
- BPMN and worker configuration checks: 24 passed.
- Message publication checks: 4 passed.
- Total: 69 successful development checks.

## End to end testing in user task forms
| Scenario | Result |
|---|---|
| Valid organic product listing | PASS |
| Non organic product listing | PASS |
| Exception flow integration testing | Pending |

Both successful scenarios created persistent product and audit records.
Development checks used scripts and assertions rather than a permanent pytest suite.

## Exception Flow Testing – 9 December 2026

### Test 1 – Invalid product info and recovery
- Submitted product information using inactive producer P004.
- Python validation identified the inactive account with success.
- Marketplace rejected the product listing.
- Validation failure message triggered a new producer retry instance.
- Producer ID was corrected to P001 and successfully resubmitted.
- Rejected listing was not stored in mongoDB.
- Corrected product and publication audit records were stored.
- All 7 recovery verification checks passed.
- All passed and the flow was expected.

### Test 2 – Certification Service Failure and Manual Review
- External certification service was simulated as unavailable.
- Initial availability check and three retries failed.
- Retry counter reached four after incremenatiob and triggered manual review.
- Certification status changed to `manual_review_pending`.
- Manual certification was approved through camunda tasklist.
- Marketplace received the certification approval message.
- Organic product, review comments and audit records were stored.
- All 7 service failure recovery verification checks passed.
- All images uploaded for visualisation as welll.

## Final Testing Results
- Development checks - 69 passed.
- Exception recovery checks - 14 passed.
- Total recorded verification checks - 83 passed.
- End to end execution scenarios- 4/4 passed.
- [ screenshot evidence](evidence/)

Further automated testing will be considered further during Task 2 and these tests prove to be helpful to identify the flow and business modelling of our system.
