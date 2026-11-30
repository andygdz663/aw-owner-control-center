# Automated testing acceptance criteria

Status: planned; no application certification implied.

Use synthetic fixtures and isolated environments only. Keep proprietary test implementations and application code outside this public repository.

| Suite | Acceptance criterion |
|---|---|
| Unit | All required assertions pass |
| Integration | Expected API responses and failure handling pass |
| Authorization | No unauthorized access succeeds |
| Pairing | Exactly one successful consumption of a single-use token |
| Regression | Previously passing tests remain passing |
| Recovery | Restored synthetic records match expected state |
| Load | Sustained 600-second run; record throughput, errors and p95 latency |

Record source revision, environment, test command, timestamps, results and limitations for each run. Do not mark gates complete without evidence. Never use production credentials or customer records.
