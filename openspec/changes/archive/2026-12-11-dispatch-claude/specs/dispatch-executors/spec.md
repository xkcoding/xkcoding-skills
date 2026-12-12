## MODIFIED Requirements

### Requirement: Any entry command supervises every lane by that lane's executor
The `status` sub-command of any entry command SHALL report every lane of the repository, and SHALL interpret each lane's pane, goal state and readiness by the rules of that lane's own executor. For an executor that does not report a goal state, no goal state SHALL be shown or inferred for its lanes.

#### Scenario: Mixed lanes
- **WHEN** a repository has one codex lane and one omp lane and the user runs `/dispatch:codex status`
- **THEN** both lanes SHALL appear in the overview with their executor named, and the omp lane's verdict SHALL be derived from omp's goal state and pane

#### Scenario: agy lane supervised from another entry command
- **WHEN** a repository has a codex lane and an agy lane and the user runs `/dispatch:omp status`
- **THEN** both lanes SHALL appear with their executor named, and the agy lane's verdict SHALL be derived from its tasks, working tree, agent status and pane, with no goal state

#### Scenario: claude lane supervised from another entry command
- **WHEN** a repository has an agy lane and a claude lane and the user runs `/dispatch:codex status`
- **THEN** both lanes SHALL appear with their executor named, and the claude lane's goal state SHALL be the one recorded in its Claude Code session

### Requirement: Every entry command runs the same engine
The lane mechanics shipped in the `codex`, `omp`, `agy` and `claude` skill directories SHALL be identical copies, so that the entry commands cannot disagree about lane state. The repository SHALL provide a check that fails when any copy differs.

#### Scenario: One copy edited alone
- **WHEN** the lane mechanics in one skill directory are changed without the others
- **THEN** the repository's sync check SHALL fail and name the files that differ

### Requirement: The entry command selects the executor
`/dispatch:codex` SHALL dispatch changes to codex, `/dispatch:omp` SHALL dispatch changes to omp (oh-my-pi), `/dispatch:agy` SHALL dispatch changes to agy (the Antigravity CLI), and `/dispatch:claude` SHALL dispatch changes to Claude Code. Every entry command SHALL accept the same sub-commands (`status`, `setup`, or change names) and the flags `--ready`, `--no-pr` and `--no-loop`; `/dispatch:codex`, `/dispatch:omp` and `/dispatch:claude` SHALL also accept `--strict`, and `/dispatch:agy` SHALL refuse it. A single invocation SHALL dispatch all of its named changes to one executor. No entry command SHALL dispatch to pi.

#### Scenario: Dispatch to omp
- **WHEN** the user invokes `/dispatch:omp add-owner-filter`
- **THEN** the lane for `add-owner-filter` SHALL be started with an omp agent, and the confirmation SHALL name omp as the executor

#### Scenario: Dispatch to agy
- **WHEN** the user invokes `/dispatch:agy add-owner-filter`
- **THEN** the lane for `add-owner-filter` SHALL be started with an agy agent, and the confirmation SHALL name agy as the executor

#### Scenario: Dispatch to Claude Code
- **WHEN** the user invokes `/dispatch:claude add-owner-filter`
- **THEN** the lane for `add-owner-filter` SHALL be started with a Claude Code agent, and the confirmation SHALL name Claude Code as the executor

#### Scenario: Same change name, different executors in one repository
- **WHEN** one change was dispatched with `/dispatch:codex` and another with `/dispatch:agy` in the same repository
- **THEN** each lane SHALL run its own executor and neither dispatch SHALL alter the other lane

#### Scenario: Text left in the box
- **WHEN** the input box holds text directly after its prompt sign
- **THEN** the pane SHALL be read as holding typed text and a prompt SHALL be refused

## ADDED Requirements

### Requirement: A claude lane does not load the user's Claude Code configuration
A claude lane SHALL be started without the user-level Claude Code settings source, so that the user's plugins, user-level skills, user-level MCP servers and hooks are not loaded in the lane. The lane SHALL still report its session to herdr through a hook that the dispatcher supplies for that session only.

#### Scenario: dispatch is not available inside the lane
- **WHEN** a claude lane lists the skills it can use
- **THEN** no `dispatch:*` skill and no other skill from the user's plugins SHALL be among them

#### Scenario: herdr sees the session
- **WHEN** a claude lane has started
- **THEN** herdr SHALL report a Claude Code session id for the lane's agent before the first prompt

### Requirement: A claude lane's shell runs inside Claude Code's sandbox
A claude lane SHALL run its shell commands inside Claude Code's sandbox, with the sandbox required to be available and with commands never allowed to run outside it. Shell writes SHALL be limited to the lane's worktree, the parts of the common git directory a commit writes, the lane's own worktree admin directory without the files that point git elsewhere, the temporary directory and package-manager caches.

#### Scenario: Commit from the lane
- **WHEN** a claude lane commits a completed task
- **THEN** the commit SHALL land on the lane branch without waiting for a human

#### Scenario: Shell writes outside the lane
- **WHEN** a claude lane's shell command writes to the main checkout, to the common git directory's hooks or config, or to the lane's own `gitdir` pointer
- **THEN** the write SHALL fail and no file SHALL change

#### Scenario: Asking to leave the sandbox
- **WHEN** a claude lane retries a failed command with the request to run it outside the sandbox
- **THEN** the command SHALL still run inside the sandbox

#### Scenario: Reading credentials
- **WHEN** a claude lane's shell command or file-reading tool reads `~/.ssh/config`
- **THEN** the read SHALL be refused

### Requirement: A claude lane reaches only package registries over the network
A claude lane's sandboxed commands SHALL reach only public package registries and the registries the user configured for npm, pip, Go, Maven and Cargo, read outside the lane when it is launched.

#### Scenario: Installing from a public registry
- **WHEN** a claude lane fetches from `registry.npmjs.org`
- **THEN** the request SHALL succeed

#### Scenario: Any other host
- **WHEN** a claude lane's command connects to a host that is not an allowed registry
- **THEN** the connection SHALL be refused

### Requirement: A claude lane's file tools write only inside its worktree
Claude Code's file-writing tools are not covered by its sandbox. In a claude lane they SHALL be allowed to write only inside the lane's worktree, judged by the target's resolved path. In the default posture an out-of-bounds write SHALL be refused and the reason returned to the model; under `--strict` it SHALL be sent to a human for approval.

#### Scenario: New file in the main checkout
- **WHEN** a claude lane's file-writing tool creates a file in the main checkout in the default posture
- **THEN** the write SHALL be refused, no file SHALL be created, and the model SHALL receive the reason

#### Scenario: Through a symbolic link
- **WHEN** a claude lane writes through a symbolic link inside its worktree that points outside it
- **THEN** the write SHALL be judged by the link's target and refused

#### Scenario: Out-of-bounds write under strict
- **WHEN** a claude lane started with `--strict` targets a file outside its worktree
- **THEN** the lane SHALL stop for a human's decision and the supervisor SHALL surface the request

### Requirement: A claude lane's session policy is confirmed before its goal is sent
After starting a claude lane's agent, the dispatcher SHALL confirm that the session took up its policy: herdr reports a session id for the agent, which only the session's own hook supplies, and the pane shows no warning about settings that were ignored or rules that never match. When either check fails, the dispatcher SHALL stop the agent, send no goal, and report the lane as failed with what it saw.

#### Scenario: Policy file not read
- **WHEN** a claude lane's agent reaches its input box but herdr reports no session id for it within the start-up wait
- **THEN** the agent SHALL be stopped, no goal SHALL be sent, and the lane SHALL be reported as failed

#### Scenario: A rule that never matches
- **WHEN** Claude Code warns at start-up that one of the lane's permission rules never matches
- **THEN** the agent SHALL be stopped and the warning SHALL be reported

### Requirement: A lane that changed Claude Code's project configuration is not restarted on its own
Claude Code loads settings, hooks, skills, subagents and MCP configuration from the project in its own process, outside the sandbox. Launching a claude lane whose own commits or worktree files, ignored ones included and compared case-insensitively, touch `.claude/` or `.mcp.json` SHALL be refused with the list of files; after a human reviewed them, launching with `--reviewed-config` SHALL proceed.

#### Scenario: Relaunch after the lane wrote project settings
- **WHEN** a claude lane created `.claude/settings.json` and its agent is launched again
- **THEN** the launch SHALL be refused, naming `.claude/settings.json`, and no agent SHALL start

#### Scenario: Human reviewed the files
- **WHEN** the user reviewed the listed files and the lane is launched with `--reviewed-config`
- **THEN** the launch SHALL proceed

#### Scenario: Claude Code's own bookkeeping
- **WHEN** the only files under `.claude/` in the lane are ones Claude Code itself keeps there for its own bookkeeping
- **THEN** the launch SHALL proceed

### Requirement: A claude lane changes nothing in the user's Claude Code configuration
Starting a claude lane SHALL NOT write settings, permission rules, hooks, plugins or MCP servers to the user's Claude Code configuration. The lane SHALL use the model Claude Code is configured to use, and the models the lane actually ran on SHALL be recorded for it. Claude Code's session transcripts and per-project state are not configuration and are outside this requirement.

#### Scenario: Lane finished
- **WHEN** a claude lane has finished
- **THEN** the user's `~/.claude/settings.json` SHALL be identical to before the lane started

#### Scenario: Model switched during the lane
- **WHEN** Claude Code answered part of a claude lane's work with a different model than it started with
- **THEN** every model that answered SHALL be recorded for the lane

### Requirement: A lane cannot dispatch further lanes
Every claude lane SHALL carry a marker in its environment that names its change. While that marker is present, the lane mechanics SHALL refuse every sub-command that creates, starts, prompts or publishes a lane, and SHALL still answer read-only sub-commands.

#### Scenario: Lane runs the lane mechanics
- **WHEN** a claude lane's shell runs the lane mechanics' `create` or `launch` sub-command
- **THEN** the command SHALL fail with a reason naming the marker, and no worktree, workspace or agent SHALL be created

#### Scenario: Lane reads the overview
- **WHEN** a claude lane's shell runs the lane mechanics' `list` sub-command
- **THEN** the overview SHALL be printed as usual
