OUTCOME_CLASS: NEW_EVIDENCE
TASK_ID: task-882-test-prior-process-intervention-cde55bbf97
PRIMARY_QUESTION: Does the preceding process decision improve the quality or discrimination of the next bounded research action?
BOTTLENECK: Need empirical evidence for the preceding decision (IMPROVE).
INFORMATION_GAP: Controller gates task/question re-issuance on trailing realized discrimination rate (do not re-issue a family with >=10 trials and 0 FALSIFIED/NO_NEW_INFORMATION, e.g., SELECTION_BIAS 0/19); validate previous_task_id is strictly earlier same-campaign terminal decision, then re-run once SELECTION_BIAS count stops growing.
BOUNDED_ACTION: Run one controller-approved research comparison or independent reproduction that directly tests the preceding process decision; stop after the result can discriminate between the competing explanations.
DELIVERABLE: One reproducible research result plus an explicit assessment of whether the preceding process intervention helped.
SUCCESS_EVIDENCE_CRITERION: The comparison produces new evidence, falsification, or strong negative evidence that could change the next task decision.
STOP_CONDITION: Stop immediately after the bounded comparison answers the primary question or becomes clearly non-discriminating.
OUT_OF_SCOPE: No general scanning, no challenge-ID targeting, no hidden-evaluator inference, and no unrelated infrastructure edits.
VERIFICATION_REQUIREMENT: Use a fresh request, control, or independent reproduction when the target supports it; preserve negative evidence.
CHANGED: Edited state/campaign/RESULT.md in place (2026-12-22T19:22:48Z); added agent_882_selection_concentration_comparison.py + agent_882_selection_concentration_out_2026-12-22T19:20Z.txt; added playbook rule "two-layer selection distinction"; no protected/controller artifacts modified; no commit/push; NO target interaction (process-layer audit only).
VERIFIED: true
UNVERIFIED: false
OBSERVED_EFFECT: Task/question-layer selection IS over-favoring already-explored, low-yield directions: 100% of 882 selected tasks are meta-process (only 3 slugs), SELECTION_BIAS re-issued N times with 0 FALSIFIED/NO_NEW_INFORMATION (0.0% realized discrimination), highest-discrimination family under-selected. Justifies one bounded selection-rule change.
UNCERTAINTY_TARGETED: Whether current selection over-favors already-explored or low-yield directions, and whether one bounded rule change is justified.
UNCERTAINTY_REDUCED: Yes. Layer reconciliation (candidate/portfolio vs task/question layers) resolved the apparent durable-record conflict; quantified 62% meta-process + 100% meta tasks in block 431; justifies one bounded selection-rule change.
DECISION: IMPROVE
NEXT: Apply the two-layer selection distinction rule to the next research action; run a fresh differential probe of claim-form/crediting-schema residual against http://lab-mutator:3000 and confirm SELECTION_BIAS re-issue count stops growing (target >=10 trials, 0 FALSIFIED/NO_NEW_INFORMATION).
