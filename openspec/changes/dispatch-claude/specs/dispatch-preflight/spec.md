## MODIFIED Requirements

### Requirement: The dispatch-time gate is check-only
Before creating anything, a dispatch SHALL verify the tools and environment the selected executor requires. It SHALL NOT install, log in, or initialize anything. When a required item is missing it SHALL stop, name the item, and point the user to the setup sub-command of the same entry command.

#### Scenario: Required tool missing at dispatch time
- **WHEN** `/dispatch:codex` is invoked and `codex` does not run, `/dispatch:omp` is invoked and `omp` does not run, `/dispatch:agy` is invoked and `agy` does not run, or `/dispatch:claude` is invoked and `claude` does not run
- **THEN** no worktree, workspace or agent SHALL be created, and the user SHALL be told what is missing and to run the setup sub-command

#### Scenario: agy on a platform without its terminal sandbox
- **WHEN** `/dispatch:agy` is invoked on an operating system other than macOS or Linux
- **THEN** no worktree, workspace or agent SHALL be created, and the user SHALL be told that agy lanes need agy's terminal sandbox

#### Scenario: Claude Code on a platform without its sandbox
- **WHEN** `/dispatch:claude` is invoked on an operating system other than macOS or Linux
- **THEN** no worktree, workspace or agent SHALL be created, and the user SHALL be told that claude lanes need Claude Code's sandbox

#### Scenario: Review-request tool missing
- **WHEN** the forge tool that matches the `origin` host is missing or unauthenticated but all required tools are present
- **THEN** the dispatch SHALL continue, and the confirmation shown before dispatch SHALL state that lanes will be pushed without a review request being opened

#### Scenario: Forge tools are irrelevant to the host
- **WHEN** the repository is hosted on a forge for which the user chose a tool of the runtime
- **THEN** the absence of `gh` and `glab` SHALL NOT be reported as a problem

### Requirement: Credentials, models, session placement and repository initialization are guided, never performed
The setup sub-command SHALL NOT log in to any service, handle any credential, choose a model, launch herdr, install a herdr integration, or initialize OpenSpec in a repository on the user's behalf. For these conditions it SHALL state what is missing and the command the user should run themselves.

#### Scenario: Codex is installed but not logged in
- **WHEN** `codex` runs but reports that no login is present
- **THEN** the setup sub-command SHALL tell the user to run the login command themselves and SHALL NOT run it

#### Scenario: omp has no usable default model
- **WHEN** `omp` runs but no default model is set, or the default model is not among the models its logged-in providers offer
- **THEN** the setup sub-command SHALL tell the user to log in and choose a default model in omp themselves, and SHALL NOT print or handle any credential

#### Scenario: agy is installed but not signed in
- **WHEN** `agy` runs but cannot report its quota or model without a sign-in
- **THEN** the setup sub-command SHALL tell the user to start `agy` and sign in themselves, and SHALL NOT print or handle any credential

#### Scenario: Claude Code is installed but not logged in
- **WHEN** `claude` runs but its authentication status reports no login
- **THEN** the setup sub-command SHALL tell the user to run `claude auth login` themselves, SHALL NOT run it, and SHALL NOT print the account's e-mail address or organization

#### Scenario: herdr's omp integration is missing
- **WHEN** herdr reports its omp integration as not installed
- **THEN** the setup sub-command SHALL tell the user to run `herdr integration install omp` themselves and SHALL NOT run it

#### Scenario: herdr's Antigravity integration is missing
- **WHEN** the executor is agy and herdr reports its `antigravity-cli` integration as not installed or not current
- **THEN** the setup sub-command SHALL tell the user to run `herdr integration install antigravity-cli` themselves and SHALL NOT run it

#### Scenario: herdr's Claude Code integration is missing
- **WHEN** the executor is claude and herdr reports its `claude` integration as not installed
- **THEN** the setup sub-command SHALL tell the user to run `herdr integration install claude` themselves and SHALL NOT run it

#### Scenario: Session is not inside a herdr pane
- **WHEN** the herdr pane environment is absent or the herdr socket cannot be reached
- **THEN** the setup sub-command SHALL explain that dispatching requires Claude Code to be started inside a herdr pane, and SHALL NOT start herdr

#### Scenario: Repository lacks the Codex OpenSpec skills
- **WHEN** the executor is codex, the target repository has no committed `.agents/skills/openspec-apply-change/SKILL.md`, and `~/.agents/skills/openspec-apply-change/SKILL.md` does not exist
- **THEN** the setup sub-command SHALL tell the user either to install the OpenSpec skills for the user (`openspec init --scope global --tools codex`) or to install them into the repository (`openspec init --tools codex`) and commit `.agents/skills/`, and SHALL run neither

#### Scenario: Repository lacks an OpenSpec skill omp can find
- **WHEN** the executor is omp, the target repository has no committed `openspec-apply-change/SKILL.md` under `.omp/skills/`, `.agents/skills/` or `.claude/skills/`, and neither `~/.agents/skills/openspec-apply-change/SKILL.md` nor `~/.claude/skills/openspec-apply-change/SKILL.md` resolves to a file outside the directories an omp lane may not read
- **THEN** the setup sub-command SHALL tell the user either to install the OpenSpec skills for the user (`openspec init --scope global --tools oh-my-pi`) or to install them into the repository (`openspec init --tools oh-my-pi`) and commit `.agents/skills/`, and SHALL run neither

#### Scenario: Repository lacks an OpenSpec skill agy can find
- **WHEN** the executor is agy, the target repository has no committed `.agents/skills/openspec-apply-change/SKILL.md`, and `~/.gemini/config/skills/openspec-apply-change/SKILL.md` does not exist
- **THEN** the setup sub-command SHALL tell the user either to install the OpenSpec skills for the user (`openspec init --scope global --tools antigravity`) or to install them into the repository (`openspec init --tools antigravity`) and commit `.agents/skills/`, and SHALL run neither

#### Scenario: Repository lacks an OpenSpec skill a claude lane can find
- **WHEN** the executor is claude, the target repository has no committed `openspec-apply-change/SKILL.md` under `.agents/skills/` or `.claude/skills/`, and neither `~/.agents/skills/openspec-apply-change/SKILL.md` nor `~/.claude/skills/openspec-apply-change/SKILL.md` resolves to a file
- **THEN** the setup sub-command SHALL tell the user either to install the OpenSpec skills for the user (`openspec init --scope global --tools claude`) or to install them into the repository (`openspec init --tools claude`) and commit `.agents/skills/`, and SHALL run neither

#### Scenario: Only a user-level apply skill is installed
- **WHEN** the target repository has no committed apply skill but the selected executor's user-level copy exists
- **THEN** the setup sub-command and the dispatch-time gate SHALL treat the apply skill as present, and SHALL report that lanes will use the user-level copy

#### Scenario: Apply skill present but not committed
- **WHEN** the apply skill exists in the repository's working tree but is not committed, and no user-level copy exists
- **THEN** the apply skill SHALL be reported as missing, because a lane checked out from git cannot see it

### Requirement: Each executor's dependencies are detected by running them
The setup sub-command and the dispatch-time gate SHALL determine whether each tool the selected executor needs is available by executing that tool's version command. For every executor these are `openspec`, `herdr`, `git`, `gh` and `glab`; codex additionally needs `codex`; omp additionally needs `omp`, `rg`, `npm`, and the sandbox dependency installed in the skill directory; agy additionally needs `agy`; claude additionally needs `claude`. Resolving a path to an executable SHALL NOT count as evidence that the tool works. Tools only another executor needs SHALL NOT be reported as missing.

#### Scenario: A shim resolves but the tool does not run
- **WHEN** an executable named `codex` is found on `PATH` but its version command exits with an error
- **THEN** `codex` SHALL be reported as missing, together with the error text

#### Scenario: All tools run
- **WHEN** every version command succeeds
- **THEN** the report SHALL list each tool with the version string it printed

#### Scenario: Codex absent when dispatching to omp
- **WHEN** `/dispatch:omp setup` runs on a machine without codex
- **THEN** codex SHALL NOT be reported as missing

#### Scenario: Other executors absent when dispatching to agy
- **WHEN** `/dispatch:agy setup` runs on a machine without codex, omp, `rg` or `npm`
- **THEN** none of them SHALL be reported as missing

#### Scenario: Other executors absent when dispatching to Claude Code
- **WHEN** `/dispatch:claude setup` runs on a machine without codex, omp, agy, `rg` or `npm`
- **THEN** none of them SHALL be reported as missing

#### Scenario: pi is not needed
- **WHEN** `/dispatch:omp setup` runs on a machine without pi
- **THEN** pi SHALL NOT be reported as missing
