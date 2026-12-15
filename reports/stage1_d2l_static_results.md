# Stage 1 d2l_static: eight development sources

These are development measurements. The three-method comparison is complete only after every method finishes.

| Dataset | Answer | Variant | Condition | Metric | N | Score | Failed |
|---|---|---|---|---|---:|---:|---:|
| multifieldqa | natural | generation | S | answer_f1 | 2 | 0.2233 | 0 |
| qasper | natural | generation | S | answer_f1 | 7 | 0.0410 | 0 |
| synthetic | category | choice | S | choice_accuracy | 32 | 0.0000 | 0 |
| synthetic | category | generation | S | exact_match | 32 | 0.0000 | 0 |
| synthetic | value | choice | S | choice_accuracy | 32 | 0.0000 | 0 |
| synthetic | value | generation | S | exact_match | 32 | 0.0000 | 0 |
