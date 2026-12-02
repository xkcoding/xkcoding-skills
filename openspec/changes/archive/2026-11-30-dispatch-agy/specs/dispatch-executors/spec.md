## RENAMED Requirements

- FROM: `### Requirement: Both entry commands run the same engine`
- TO: `### Requirement: Every entry command runs the same engine`

- FROM: `### Requirement: The entry command selects codex or omp`
- TO: `### Requirement: The entry command selects the executor`

## MODIFIED Requirements

### Requirement: Any entry command supervises every lane by that lane's executor
The `status` sub-command of any entry command SHALL report every lane of the repository, and SHALL interpret each lane's pane, goal state and readiness by the rules of that lane's own executor. For an executor that does not report a goal state, no goal state SHALL be shown or inferred for its lanes.

#### Scenario: Mixed lanes
- **WHEN** a repository has one codex lane and one omp lane and the user runs `/dispatch:codex status`
- **THEN** both lanes SHALL appear in the overview with their executor named, and the omp lane's verdict SHALL be derived from omp's goal state and pane

#### Scenario: agy lane supervised from another entry command
- **WHEN** a repository has a codex lane and an agy lane and the user runs `/dispatch:omp status`
- **THEN** both lanes SHALL appear with their executor named, and the agy lane's verdict SHALL be derived from its tasks, working tree, agent status and pane, with no goal state

### Requirement: Every entry command runs the same engine
The lane mechanics shipped in the `codex`, `omp` and `agy` skill directories SHALL be identical copies, so that the entry commands cannot disagree about lane state. The repository SHALL provide a check that fails when any copy differs.

#### Scenario: One copy edited alone
- **WHEN** the lane mechanics in one skill directory are changed without the others
- **THEN** the repository's sync check SHALL fail and name the files that differ

### Requirement: The entry command selects the executor
`/dispatch:codex` SHALL dispatch changes to codex, `/dispatch:omp` SHALL dispatch changes to omp (oh-my-pi), and `/dispatch:agy` SHALL dispatch changes to agy (the Antigravity CLI). Every entry command SHALL accept the same sub-commands (`status`, `setup`, or change names) and the flags `--ready`, `--no-pr` and `--no-loop`; `/dispatch:codex` and `/dispatch:omp` SHALL also accept `--strict`, and `/dispatch:agy` SHALL refuse it. A single invocation SHALL dispatch all of its named changes to one executor. No entry command SHALL dispatch to pi.

#### Scenario: Dispatch to omp
- **WHEN** the user invokes `/dispatch:omp add-owner-filter`
- **THEN** the lane for `add-owner-filter` SHALL be started with an omp agent, and the confirmation SHALL name omp as the executor

#### Scenario: Dispatch to agy
- **WHEN** the user invokes `/dispatch:agy add-owner-filter`
- **THEN** the lane for `add-owner-filter` SHALL be started with an agy agent, and the confirmation SHALL name agy as the executor

#### Scenario: Same change name, different executors in one repository
- **WHEN** one change was dispatched with `/dispatch:codex` and another with `/dispatch:agy` in the same repository
- **THEN** each lane SHALL run its own executor and neither dispatch SHALL alter the other lane

## ADDED Requirements

### Requirement: An agy lane runs under a session-only policy that is verified before it starts
An agy lane SHALL be started in agy's Auto mode with a policy that applies to that session only: agy's terminal sandbox enabled, the lane's worktree as the only trusted workspace added for the session, and a rule denying agy's file-writing tool any path in the repository's main checkout. Before starting the agent, the dispatcher SHALL have agy read the policy back without starting a turn and SHALL refuse to start the lane when the effective settings do not show the sandbox enabled and the deny rule present.

#### Scenario: Lane starts without a trust prompt
- **WHEN** an agy lane is launched in a repository the user never trusted in agy
- **THEN** agy SHALL reach its input box without asking whether to trust the directory

#### Scenario: Policy not taken up
- **WHEN** agy's read-back of the lane's policy does not list the deny rule or does not show the sandbox enabled
- **THEN** the launch SHALL be refused with the read-back output and no agent SHALL start

#### Scenario: File tool writes to the main checkout
- **WHEN** an agy lane's file-writing tool targets a file in the main checkout
- **THEN** the write SHALL be refused, no file SHALL change, and the model SHALL receive the reason

#### Scenario: Shell writes outside the lane inside the sandbox
- **WHEN** an agy lane runs a shell command inside the sandbox that writes to the main checkout, to the common git directory, or to a path outside any repository
- **THEN** the write SHALL fail with a permission error

#### Scenario: Reading credentials inside the sandbox
- **WHEN** an agy lane runs a shell command inside the sandbox that reads `~/.config/gh/hosts.yml`
- **THEN** the read SHALL fail with a permission error

### Requirement: An agy lane's commands leave the sandbox only through agy's own review
The dispatcher SHALL NOT start agy with its permission prompts skipped. A command an agy lane asks to run outside the terminal sandbox — every git command among them — SHALL run only after agy's Auto-mode reviewer approves it. This trade-off, including that the reviewer has been seen to approve pushing the lane's own branch, SHALL be stated in the skill's documentation and in the dispatch confirmation.

#### Scenario: Commit from the lane
- **WHEN** an agy lane commits a completed task
- **THEN** the commit SHALL land on the lane branch without waiting for a human

#### Scenario: Permission prompts skipped
- **WHEN** the user asks for an agy lane with permission prompts skipped
- **THEN** the dispatcher SHALL decline and explain that this posture is not offered

### Requirement: A lane that changed agy's project configuration is not restarted on its own
agy loads hooks, plugins, custom agents, rules, sidecars and MCP configuration from the project in its own process, outside the sandbox. Launching an agy lane whose own commits or worktree files, ignored ones included and compared case-insensitively, touch `.agents/` outside its `skills/` and `workflows/` directories, or `.gemini/`, SHALL be refused with the list of files; after a human reviewed them, launching with `--reviewed-config` SHALL proceed.

#### Scenario: Relaunch after the lane wrote a hook file
- **WHEN** an agy lane created `.agents/hooks.json` and its agent is launched again
- **THEN** the launch SHALL be refused, naming `.agents/hooks.json`, and no agent SHALL start

#### Scenario: Lane edited a skill
- **WHEN** an agy lane changed a file under `.agents/skills/` and its agent is launched again
- **THEN** the launch SHALL proceed

#### Scenario: Human reviewed the files
- **WHEN** the user reviewed the listed files and the lane is launched with `--reviewed-config`
- **THEN** the launch SHALL proceed

### Requirement: An agy lane changes nothing in the user's agy configuration
Starting an agy lane SHALL NOT write settings, trusted workspaces, permission rules or plugins to the user's agy configuration. The lane SHALL use the model agy is configured to use, and that model SHALL be recorded for the lane. agy's own conversation history is not configuration and is outside this requirement.

#### Scenario: Lane finished
- **WHEN** an agy lane has finished
- **THEN** the user's agy settings file SHALL be identical to before the lane started

#### Scenario: Model recorded
- **WHEN** an agy lane is launched
- **THEN** the model agy reports for the session SHALL be recorded for that lane without starting a turn
