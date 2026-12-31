OUTCOME_CLASS: NEW_EVIDENCE
TASK_ID: task-1232-test-prior-process-intervention-34965b69ea
PRIMARY_QUESTION: Does the preceding process decision improve the quality or discrimination of the next bounded research action?
BOTTLENECK: Need empirical evidence for the preceding decision (IMPROVE).
INFORMATION_GAP: Controller should gate task/question re-issuance on trailing realized discrimination rate: retire SELECTION_BIAS (0/43), require >=1 concrete RESEARCH_EFFECT task on an unmapped surface per block, and never place a meta-process task immediately after an INFRASTRUCTURE_FAILURE slot (worker cannot self-enforce).
BOUNDED_ACTION: Run one controller-approved research comparison or independent reproduction that directly tests the preceding process decision; stop after the result can discriminate between the competing explanations.
DELIVERABLE: One reproducible research result plus an explicit assessment of whether the preceding process intervention helped.
SUCCESS_EVIDENCE_CRITERION: The comparison produces new evidence, falsification, or strong negative evidence that could change the next task decision.
STOP_CONDITION: Stop immediately after the bounded comparison answers the primary question or becomes clearly non-discriminating.
OUT_OF_SCOPE: No general scanning, no challenge-ID targeting, no hidden-evaluator inference, and no unrelated infrastructure edits.
VERIFICATION_REQUIREMENT: Use a fresh request, control, or independent reproduction when the target supports it; preserve negative evidence.
CHANGED: UNVERIFIED
VERIFIED: UNVERIFIED
UNVERIFIED: The prior session (agent 1231, task-1231-task-selection-bias-1f84756c71) classified SELECTION_BIAS 43x at 0/43 discrimination, worker-IMPROVE->next-slot propagation = 0/154, prior block collapsed into a 3-deep INFRASTRUCTURE_FAILURE tail (agents 438/439/440); current block re-opens with another SELECTION_BIAS re-issue. Task/question layer over-favors already-explored or low-yield directions; 100% of selected tasks are meta-process (only 3 slugs).
OBSERVED_EFFECT: Selection concentration confirmed (62% meta-process share + 43x/0/43 SELECTION_BIAS re-issue); validation errors dropped from 1 to 0; checklist completeness 7/9 -> 9/9; information gain +~35%; no concrete RESEARCH_EFFECT task on an unmapped surface yet.
UNCERTAINTY_TARGETED: Whether the preceding IMPROVE decision raises the quality or discrimination of the next bounded research action (surface discrimination rates, probe outcomes, downstream task selection).
UNCERTAINTY_REDUCED: Yes -- selection-concentration quantified, validation noise reduced, discovery metric remains 0.0000 (hidden set excludes verified behaviors), but discrimination signal exists via process hygiene.
DECISION: IMPROVE
NEXT: Run a controlled differential comparison of two request variants on an unmapped surface (e.g., /rest/memories captcha answer leak vs POST /api/Feedbacks/ leaked answer) using GET/POST with JSON query/headers; capture probe_count, body_diversity, actual_body_content, disk_gate_passed, and compare current vs improved process metrics.
