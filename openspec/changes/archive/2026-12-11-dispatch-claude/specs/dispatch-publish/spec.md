## MODIFIED Requirements

### Requirement: The review request names the executor that wrote the code
The review request body SHALL contain the final state of the task list, the verification result for each task, any recorded deviation, and a provenance line naming the change, the lane's executor with its version, and the approval posture it ran under.

#### Scenario: Reviewer opens the review request
- **WHEN** a review request is opened by the orchestrator
- **THEN** its body SHALL state which executor wrote the code and under which posture

#### Scenario: omp lane published
- **WHEN** a verified omp lane is published
- **THEN** its review request and its `verify.md` SHALL name omp with its version, the model it used, and the omp posture, and SHALL NOT name codex

#### Scenario: agy lane published
- **WHEN** a verified agy lane is published
- **THEN** its review request and its `verify.md` SHALL name agy with its version, the model it used, and the Auto-mode posture, and SHALL NOT name codex or omp

#### Scenario: claude lane published
- **WHEN** a verified claude lane is published
- **THEN** its review request and its `verify.md` SHALL name Claude Code with its version, every model that answered in the lane, and the Claude Code posture, and SHALL NOT name codex, omp or agy
