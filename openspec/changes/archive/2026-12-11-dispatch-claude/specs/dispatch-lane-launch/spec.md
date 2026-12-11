## MODIFIED Requirements

### Requirement: Approval posture defaults to automatic review and never switches review or sandbox off
Every lane SHALL run inside a sandbox that confines writes to the lane, and every operation that leaves the lane's sandbox SHALL either be blocked or be judged one by one by the executor's own review or by a human; the dispatcher SHALL NOT launch a lane with approvals and sandbox bypassed, or with the executor's review switched off. For codex, the default posture SHALL be codex's automatic approval review inside a workspace-write sandbox, and `--strict` SHALL select the workspace-write sandbox explicitly with approvals requested from a human. For omp, the default posture SHALL block out-of-bounds operations and return the reason to the model, and `--strict` SHALL send out-of-bounds file writes to a human for approval; in both omp postures shell commands SHALL stay inside the operating-system sandbox and the lane's tools SHALL stay limited to its allowlist. For agy, the only posture SHALL be agy's Auto mode with its terminal sandbox enabled, in which a command that leaves the sandbox runs only after agy's reviewer approves it; `--strict` SHALL be refused for agy before anything is created, because every git command of an agy lane leaves the sandbox and would wait for a human. For Claude Code, the default posture SHALL be Claude Code's auto permission mode, in which its classifier judges actions that are not pre-approved and out-of-bounds file writes are blocked with the reason returned to the model; `--strict` SHALL select the mode that approves only edits inside the lane and sends every other action that needs approval, out-of-bounds file writes included, to a human; in both Claude Code postures shell commands SHALL stay inside Claude Code's sandbox. The confirmation SHALL name the posture in the terms of the selected executor.

#### Scenario: Default posture
- **WHEN** no posture flag is given
- **THEN** a codex lane SHALL start under automatic approval review, an omp lane SHALL start with out-of-bounds operations blocked, an agy lane SHALL start in Auto mode with its sandbox enabled, a claude lane SHALL start in auto permission mode with its sandbox enabled, and the confirmation SHALL have named that posture

#### Scenario: Strict posture
- **WHEN** `--strict` is given to `/dispatch:codex` or `/dispatch:omp`
- **THEN** a codex lane SHALL start with the workspace-write sandbox selected explicitly rather than inherited from defaults, and an omp lane SHALL start with out-of-bounds file writes routed to human approval

#### Scenario: Strict posture for Claude Code
- **WHEN** `--strict` is given to `/dispatch:claude`
- **THEN** the claude lane SHALL start in the mode that approves only edits inside the lane, with its sandbox enabled and out-of-bounds file writes routed to human approval

#### Scenario: Strict posture requested for agy
- **WHEN** `/dispatch:agy` is invoked with `--strict`
- **THEN** no worktree, workspace, branch or agent SHALL be created, and the user SHALL be told that agy is dispatched only in Auto mode and why

#### Scenario: Bypass requested
- **WHEN** the user asks for a lane with approvals and sandbox bypassed, or with the executor's review switched off
- **THEN** the dispatcher SHALL decline and explain that this posture is not offered

### Requirement: A lane is primed once with a goal and its boundaries
Each lane SHALL be primed exactly once with a goal, through the executor's goal facility, that applies the change through the OpenSpec apply skill and states the lane boundaries: work only in this checkout, tick each task when it is complete, make one Conventional Commits commit per task, never push, never merge, never open a pull request, and finish when every task is ticked and the working tree is clean. The skill SHALL be named in the form the executor understands. A codex, agy or claude lane SHALL be primed after its input box is visible; an omp lane SHALL be primed as part of starting the agent.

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

#### Scenario: claude lane primed
- **WHEN** a claude lane's input box is visible, its session policy has been confirmed, and the lane has not been primed
- **THEN** the dispatcher SHALL send the goal once through Claude Code's `/goal` command, naming the OpenSpec apply skill by the path of its `SKILL.md`

#### Scenario: No apply skill a claude lane can read
- **WHEN** a claude lane is about to be primed and no OpenSpec apply skill is committed in the lane or installed at the user level
- **THEN** no goal SHALL be sent and the lane SHALL be reported as failed with a pointer to the setup sub-command

### Requirement: Startup dialogs and notices are read, never answered by default
Before sending any input to a lane, the dispatcher SHALL read the lane's pane. When a selection list or dialog is present it SHALL NOT submit the highlighted default. It SHALL choose an option that changes nothing on the user's machine and persists no preference, and it SHALL ask the user before accepting a dialog that persists a setting. Notices that do not take input SHALL NOT be treated as dialogs.

#### Scenario: Update prompt at startup
- **WHEN** codex shows an update prompt whose default option upgrades codex
- **THEN** the dispatcher SHALL select the option that skips the update for this launch only, and codex SHALL NOT be upgraded

#### Scenario: Directory trust prompt
- **WHEN** codex asks whether to trust the repository
- **THEN** the dispatcher SHALL ask the user before accepting, because acceptance is recorded in the user's codex configuration

#### Scenario: Claude Code asks about trust or external imports
- **WHEN** a claude lane's agent asks whether to trust the repository, or whether to allow external imports in CLAUDE.md
- **THEN** the dispatcher SHALL ask the user which option to choose, because either answer is recorded for the repository in the user's Claude Code state, and SHALL send no goal until the question is answered

#### Scenario: Banner and tips in omp
- **WHEN** omp draws its startup banner, a tip, or an update notice
- **THEN** the dispatcher SHALL judge the lane by its input box and status line, and omp SHALL NOT be updated

#### Scenario: Agent exits during startup
- **WHEN** the agent process exits before becoming ready
- **THEN** the dispatcher SHALL read the pane for the actual error, record that lane as failed with that error, and continue launching the other lanes

## ADDED Requirements

### Requirement: The confirmation states that claude lanes share the dispatcher's quota
When the selected executor is Claude Code, the confirmation SHALL state that the lanes and the dispatching session draw on the same subscription's usage limits, and SHALL name the number of lanes about to start.

#### Scenario: Three claude lanes
- **WHEN** the user invokes `/dispatch:claude` with three changes
- **THEN** the confirmation SHALL say that three lanes will share the usage limits of the session that dispatches them
