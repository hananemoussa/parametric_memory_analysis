# Failure modes

17124 incremental paired contrast rows are recorded in [diagnostic_contrasts.csv](diagnostic_contrasts.csv).

## Controlled order reversal

- Base returned the later value in both orders for 0/8 paired conflicts.
- EntiGraph-sequential returned the later value in both orders for 0/1 paired conflicts.
- EntiGraph-standalone-first returned the later value in both orders for 0/1 paired conflicts.
- EntiGraph-standalone-last returned the later value in both orders for 0/1 paired conflicts.
- GA-TIES returned the later value in both orders for 0/8 paired conflicts.
- GA-current returned the later value in both orders for 0/8 paired conflicts.
- GA-frozen returned the later value in both orders for 0/8 paired conflicts.
- GA-joint-text returned the later value in both orders for 0/8 paired conflicts.
- GA-mean returned the later value in both orders for 0/8 paired conflicts.
- GA-standalone-first returned the later value in both orders for 0/8 paired conflicts.
- GA-standalone-last returned the later value in both orders for 0/8 paired conflicts.
- GA-sum returned the later value in both orders for 0/8 paired conflicts.
- ICL returned the later value in both orders for 1/8 paired conflicts.
- LIFT-TIES returned the later value in both orders for 0/8 paired conflicts.
- LIFT-mean returned the later value in both orders for 0/8 paired conflicts.
- LIFT-pooled returned the later value in both orders for 0/8 paired conflicts.
- LIFT-sequential returned the later value in both orders for 8/8 paired conflicts.
- LIFT-standalone-first returned the later value in both orders for 0/8 paired conflicts.
- LIFT-standalone-last returned the later value in both orders for 6/8 paired conflicts.
- LIFT-sum returned the later value in both orders for 0/8 paired conflicts.

The two-world estimate is descriptive. The ordered ICL and order-blind controls help distinguish readout difficulty from a response that follows arrival order.

## Evidence and composition diagnostics

T7 partitions use complete aligned readouts. D2 is populated when the same-state and Base evidence controls land. Remaining diagnostics are tracked by their execution status.

- GA-current, chain, memory joint correct at 0/16.
- GA-current, chain, evidence present failure at 0/16.
- GA-current, chain, constituent access failure at 7/16.
- GA-current, chain, joint use gap at 0/16.
- GA-current, intersection, memory joint correct at 0/16.
- GA-current, intersection, evidence present failure at 0/16.
- GA-current, intersection, constituent access failure at 0/16.
- GA-current, intersection, joint use gap at 0/16.
