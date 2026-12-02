## RENAMED Requirements

- FROM: `### Requirement: Approval posture defaults to automatic review and never bypasses the sandbox`
- TO: `### Requirement: Approval posture defaults to automatic review and never switches review or sandbox off`

## MODIFIED Requirements

### Requirement: Approval posture defaults to automatic review and never switches review or sandbox off
Every lane SHALL run inside a sandbox that confines writes to the lane, and every operation that leaves the lane's sandbox SHALL either be blocked or be judged one by one by the executor's own review or by a human; the dispatcher SHALL NOT launch a lane with approvals and sandbox bypassed, or with the executor's review switched off. For codex, the default posture SHALL be codex's automatic approval review inside a workspace-write sandbox, and `--strict` SHALL select the workspace-write sandbox explicitly with approvals requested from a human. For omp, the default posture SHALL block out-of-bounds operations and return the reason to the model, and `--strict` SHALL send out-of-bounds file writes to a human for approval; in both omp postures shell commands SHALL stay inside the operating-system sandbox and the lane's tools SHALL stay limited to its allowlist. For agy, the only posture SHALL be agy's Auto mode with its terminal sandbox enabled, in which a command that leaves the sandbox runs only after agy's reviewer approves it; `--strict` SHALL be refused for agy before anything is created, because every git command of an agy lane leaves the sandbox and would wait for a human. The confirmation SHALL name the posture in the terms of the selected executor.

#### Scenario: Default posture
- **WHEN** no posture flag is given
- **THEN** a codex lane SHALL start under automatic approval review, an omp lane SHALL start with out-of-bounds operations blocked, an agy lane SHALL start in Auto mode with its sandbox enabled, and the confirmation SHALL have named that posture

#### Scenario: Strict posture
- **WHEN** `--strict` is given to `/dispatch:codex` or `/dispatch:omp`
- **THEN** a codex lane SHALL start with the workspace-write sandbox selected explicitly rather than inherited from defaults, and an omp lane SHALL start with out-of-bounds file writes routed to human approval

#### Scenario: Strict posture requested for agy
- **WHEN** `/dispatch:agy` is invoked with `--strict`
- **THEN** no worktree, workspace, branch or agent SHALL be created, and the user SHALL be told that agy is dispatched only in Auto mode and why

#### Scenario: Bypass requested
- **WHEN** the user asks for a lane with approvals and sandbox bypassed, or with the executor's review switched off
- **THEN** the dispatcher SHALL decline and explain that this posture is not offered

### Requirement: A lane is primed once with a goal and its boundaries
Each lane SHALL be primed exactly once with a goal, through the executor's goal facility, that applies the change through the OpenSpec apply skill and states the lane boundaries: work only in this checkout, tick each task when it is complete, make one Conventional Commits commit per task, never push, never merge, never open a pull request, and finish when every task is ticked and the working tree is clean. The skill SHALL be named in the form the executor understands. A codex or agy lane SHALL be primed after its input box is visible; an omp lane SHALL be primed as part of starting the agent.

#### Scenario: Goal accepted
- **WHEN** the goal is accepted
- **THEN** the lane SHALL begin applying the change without further input

#### Scenario: Goal mode unavailable
- **WHEN** the executor rejects the goal command
- **THEN** the dispatcher SHALL send the same instructions as a plain prompt and report that lane as driven by supervision nudges

#### Scenario: Session known before the goal
- **WHEN** herdr already reports a session for a lane whose executor reports sessions before the first turn
- **THEN** the session alone SHALL NOT count as evidence that the lane was primed

#### Scenario: agy lane primed
- **WHEN** an agy lane's input box is visible and the lane has not been primed
- **THEN** the dispatcher SHALL send the goal once through agy's `/goal` command, naming the OpenSpec apply skill by its name in plain words
