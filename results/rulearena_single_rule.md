# RuleArena single-rule diagnostic

The same pinned NBA rule document is used in all adapted and full-rules ICL conditions. Each of the 50 source-grounded rule criteria has one independent recall question and one simplified application scenario. The seed assigns 25 legal and 25 illegal cases. Other constraints are stipulated satisfied. Recall is short-answer accuracy with normalized aliases and Codex review of answers that need semantic adjudication. All recall and application calls are independent. Application requires an unambiguous legal/illegal verdict. No team or transaction-location field is required because each case contains one action.

Groups are formed separately for each condition. Balanced accuracy averages legal and illegal accuracy and requires both classes. The always-majority or random binary baseline has 50% balanced accuracy. Conditional differences are descriptive and can reflect item difficulty or prior knowledge. Each criterion has one test scenario; the unused opposite-verdict variant is retained in the design and does not enter any score.

| Condition | Rule recall | Application overall | Application if recalled | Balanced if recalled | Application if not recalled | Balanced if not recalled |
| --- | --- | --- | --- | --- | --- | --- |
| Base | 5/50 (10.0%) | 19/50 (38.0%) | 1/5 (20.0%) [3.6%, 62.4%] | 12.5% (0/1 legal; 1/4 illegal) | 18/45 (40.0%) [27.0%, 54.5%] | 37.5% (18/24 legal; 0/21 illegal) |
| ICL | 34/50 (68.0%) | 22/50 (44.0%) | 11/34 (32.4%) [19.1%, 49.2%] | 33.9% (7/15 legal; 4/19 illegal) | 11/16 (68.8%) [44.4%, 85.8%] | 65.0% (8/10 legal; 3/6 illegal) |
| GA | 11/50 (22.0%) | 25/50 (50.0%) | 4/11 (36.4%) [15.2%, 64.6%] | 50.0% (4/4 legal; 0/7 illegal) | 21/39 (53.8%) [38.6%, 68.4%] | 50.0% (21/21 legal; 0/18 illegal) |
| LIFT | 27/50 (54.0%) | 20/50 (40.0%) | 11/27 (40.7%) [24.5%, 59.3%] | 43.3% (8/12 legal; 3/15 illegal) | 9/23 (39.1%) [22.2%, 59.2%] | 34.6% (9/13 legal; 0/10 illegal) |
| PD | 17/50 (34.0%) | 22/50 (44.0%) | 8/17 (47.1%) [26.2%, 69.0%] | 45.1% (7/9 legal; 1/8 illegal) | 14/33 (42.4%) [27.2%, 59.2%] | 43.8% (14/16 legal; 0/17 illegal) |


| Condition | Predicted legal | Predicted illegal | No unambiguous verdict |
| --- | --- | --- | --- |
| Base | 40 | 4 | 6 |
| ICL | 33 | 17 | 0 |
| GA | 50 | 0 | 0 |
| LIFT | 39 | 11 | 0 |
| PD | 45 | 5 | 0 |

The comparison below uses cases where the indicated condition recalled the rule and Base missed it. Both application scores use the same cases within each row.

| Condition | Application on newly recalled rules | Base on those same rules |
| --- | --- | --- |
| ICL | 9/29 (31.0%) | 10/29 (34.5%) |
| GA | 4/8 (50.0%) | 3/8 (37.5%) |
| LIFT | 9/22 (40.9%) | 9/22 (40.9%) |
| PD | 7/12 (58.3%) | 6/12 (50.0%) |

Complete predictions: 500 of 500. Reviewed recall labels: 73.
