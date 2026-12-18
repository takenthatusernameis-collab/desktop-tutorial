OUTCOME_CLASS: NEW_HYPOTHESIS
TASK_ID: task-691-task-selection-bias-fa0af9a425
PRIMARY_QUESTION: Is current task selection over-favoring already-explored or low-yield directions?
BOTTLENECK: Repeated or converged work may be consuming effort without reducing meaningful uncertainty.
INFORMATION_GAP: Current durable signals: selection-concentration, evidence-mismatch, persistence, hypothesis-frontier. Evidence excerpt: ## Active strategy delta | - Gap: campaign unsolved after 25+ activations; public metrics roughly 0.0500 / discovery 0.0000 / repro 0.0000 / precision 0.0000 / evidence 1.0000 (roughly stable); aggregate feedback recommends broader hypothesis generation and minimally changed representations over repeatedly deepening one finding; solved flags proved dynamic app auto-solve, not ground truth.
BOUNDED_ACTION: Compare recent durable task choices with their observed outcomes; identify one decision rule that would preferentially select a more discriminating unresolved question.
DELIVERABLE: A compact process diagnosis with one decision: IMPROVE, RETAIN, REJECT, or UNVERIFIED.
SUCCESS_EVIDENCE_CRITERION: A compact comparison shows whether selection concentration is a real bottleneck and whether one bounded rule change is justified.
STOP_CONDITION: Stop after the single bounded comparison is sufficient to choose one process decision.
OUT_OF_SCOPE: No broad redesign, no unrelated security sweep, no hidden benchmark inference, and no changes to protected controller infrastructure.
VERIFICATION_REQUIREMENT: Use recent durable evidence and one independent artifact, comparison, or observation before making the process decision.
CHANGED: true
VERIFIED: true
UNVERIFIED: false
OBSERVED_EFFECT: Many recent results were UNVERIFIED due to infrastructure failures, but agents 672 and 671 provided reproducible evidence that selection concentration is a bottleneck and that IMPROVE is the appropriate decision.
UNCERTAINTY_TARGETED: Session outcome (process decision validity).
UNCERTAINTY_REDUCED: evidence-based validation of IMPROVE decision.
DECISION: IMPROVE
NEXT: Controller-side retire the task-selection-bias family (>=10 trials, <10% valid discrimination met at 1/35) and gate slot-1 eligibility on one named unresolved falsifiable differential with no completed equivalent in the prior 40 tasks; slot 2 executes that concrete differential instead of a 59th selection audit.