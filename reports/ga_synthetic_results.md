# GA synthetic development component

Run `4b70c3bb4bebcc1fa89a`. 512/512 scheduled prediction records present. Four development families, 32 questions per answer type.

These are development results, not a matched three-method result or a frozen test release. Invalid answers remain incorrect. Missing/failed runs are retained in end-to-end denominators.

| Condition | Category correct / 32 | Full value correct / 32 | Resource completed / 64 |
|---|---:|---:|---:|
| B | 0 | 0 | 64 |
| M0 | 0 | 0 | 64 |
| P | 0 | 0 | 64 |
| W | 0 | 0 | 64 |
| C | 26 | 26 | 64 |
| O | 2 | 24 | 64 |
| R | 14 | 15 | 64 |
| H | 23 | 16 | 64 |

B: plain question-only reader; M0: wrapper without source memory; P: correct memory; W: wrong-source memory; C: full context; O: oracle evidence; R: retrieved evidence; H: memory plus the same retrieved evidence.

| Paired contrast | Answer type | Change (percentage points) | 95% family-bootstrap interval |
|---|---|---:|---|
| P-M0 | category | 0.0 | [0.0, 0.0] |
| P-M0 | value | 0.0 | [0.0, 0.0] |
| P-W | category | 0.0 | [0.0, 0.0] |
| P-W | value | 0.0 | [0.0, 0.0] |
| H-R | category | 28.1 | [12.5, 50.0] |
| H-R | value | 3.1 | [0.0, 9.4] |

Intervals use 10,000 paired resamples of the four source families. The small development sample does not support broad method claims. Timing/profiling and forced-choice/NLL diagnostics remain separate follow-up work.
