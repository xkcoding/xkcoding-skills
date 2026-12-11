# dispatch-lane-launch Specification

## Purpose
Turns an already-proposed OpenSpec change into a running lane: an isolated git worktree on its own branch, with an agent of the selected executor applying that change through the standard OpenSpec apply workflow.

## Requirements

### Requirement: Only planned, unfinished changes are dispatched
A change SHALL be dispatched only when OpenSpec reports that every artifact required for apply exists and at least one task remains. When invoked without a change name, the skill SHALL list the eligible changes and ask the user which to dispatch.

#### Scenario: Planning incomplete
- **WHEN** OpenSpec reports the apply state of the named change as blocked by a missing artifact
- **THEN** the change SHALL NOT be dispatched and the user SHALL be told which artifact is missing

#### Scenario: Nothing left to do
- **WHEN** OpenSpec reports all tasks of the named change complete
- **THEN** the change SHALL NOT be dispatched

#### Scenario: No change named
- **WHEN** `/dispatch:codex` or `/dispatch:omp` is invoked with no change name
- **THEN** the skill SHALL list the eligible changes and ask the user to choose

### Requirement: One lane per change
Each dispatched change SHALL get exactly one lane, consisting of one git worktree, one branch and one agent of the executor selected by the entry command. The dispatcher SHALL NOT split a single change across lanes and SHALL NOT create a second lane for a change that already has one, whichever executor that lane runs.

#### Scenario: Several changes named
- **WHEN** three eligible changes are named in one invocation
- **THEN** three lanes SHALL be created, one per change, and all agents SHALL be started before any lane is supervised

#### Scenario: Change already has a lane
- **WHEN** a worktree for the named change already exists
- **THEN** the dispatcher SHALL NOT create another lane and SHALL point the user to the status sub-command

#### Scenario: Change already has a lane run by the other executor
- **WHEN** `/dispatch:omp` names a change that already has a codex lane
- **THEN** the dispatcher SHALL NOT create another lane and SHALL tell the user which executor runs the existing lane

### Requirement: Dispatch runs from the main checkout
A dispatch SHALL run only from the main checkout of a git repository. It SHALL stop when the current directory is not in a git repository or is a linked worktree.

#### Scenario: Invoked from a linked worktree
- **WHEN** the current checkout's git directory differs from the repository's common git directory
- **THEN** the dispatcher SHALL stop and ask the user to re-run from the main checkout

### Requirement: One confirmation before anything is created
Before creating any worktree, workspace, branch or agent, the dispatcher SHALL show, per change, the lane branch, the approval posture and what will happen when the lane finishes, and SHALL ask the user once to confirm. Nothing SHALL be created before the user confirms.

#### Scenario: User declines
- **WHEN** the user does not confirm
- **THEN** no worktree, workspace, branch, commit or agent SHALL exist as a result of the invocation

### Requirement: The base branch is never written
The dispatcher SHALL NOT commit to the base branch and SHALL NOT push it. The change's planning artifacts SHALL travel on the lane branch.

#### Scenario: Change not yet committed
- **WHEN** the change directory is untracked in the main checkout
- **THEN** the lane branch SHALL be forked from the freshly fetched upstream of the base branch, the change directory SHALL become the lane branch's first commit with the message `docs(openspec): propose <change>`, the directory SHALL no longer be present in the main checkout, and the base branch's head SHALL be unchanged

#### Scenario: Change already committed on the current branch
- **WHEN** the change directory is tracked and unmodified on the current branch
- **THEN** the lane branch SHALL be forked from that branch's local head and no propose commit SHALL be created

#### Scenario: Tracked change with local modifications
- **WHEN** the change directory is tracked but has uncommitted modifications
- **THEN** that lane SHALL NOT be created and the user SHALL be asked to commit or discard the modifications first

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

### Requirement: Delivery of a prompt is established from the lane, not from the call
When a prompt call fails, times out or is interrupted, the dispatcher SHALL inspect the lane's actual state before sending anything again, and SHALL NOT re-send a goal to a lane that has already received one.

#### Scenario: Prompt call interrupted after delivery
- **WHEN** the prompt call is interrupted and the lane shows a session, new commits or task progress
- **THEN** the dispatcher SHALL treat the goal as delivered and SHALL NOT send it again

### Requirement: Lane identity follows from the change name
The lane's agent name, workspace label and branch SHALL be derived from the change name, so that a lane can be located again without stored state. Names SHALL satisfy herdr's naming limits, and a collision SHALL be resolved by a short suffix rather than by reusing an existing name.

#### Scenario: Change name exceeds the agent name limit
- **WHEN** the derived agent name would exceed herdr's limit
- **THEN** it SHALL be shortened to a valid, unused name and the mapping SHALL remain recoverable from the worktree path

### Requirement: One failed lane does not abort the others
A failure while creating or starting one lane SHALL be recorded for that lane only. The remaining lanes SHALL still be created, started and supervised, and the failure SHALL appear in the report.

#### Scenario: Second of three lanes fails to start
- **WHEN** the second lane's agent cannot be started
- **THEN** the first and third lanes SHALL run, and the report SHALL show the second as failed with its cause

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

### Requirement: A refused start command is retried at once
When herdr refuses to type an agent's start command into the lane's pane and reports that nothing was typed, the dispatcher SHALL retry the start once as soon as the pane's shell is idle, without first waiting for an interface to appear. A second refusal SHALL be reported as the lane's failure with herdr's message, and SHALL NOT be retried.

#### Scenario: Shell not ready for a long command
- **WHEN** herdr refuses the first start because the pane's shell is not yet reading its prompt, and accepts the second
- **THEN** exactly one agent SHALL be running in the lane, and the result SHALL say that the start was retried

#### Scenario: Refused twice
- **WHEN** herdr refuses the start both times
- **THEN** the launch SHALL fail with herdr's message and no agent SHALL be running in the lane
### Requirement: The confirmation states that claude lanes share the dispatcher's quota
When the selected executor is Claude Code, the confirmation SHALL state that the lanes and the dispatching session draw on the same subscription's usage limits, and SHALL name the number of lanes about to start.

#### Scenario: Three claude lanes
- **WHEN** the user invokes `/dispatch:claude` with three changes
- **THEN** the confirmation SHALL say that three lanes will share the usage limits of the session that dispatches them
