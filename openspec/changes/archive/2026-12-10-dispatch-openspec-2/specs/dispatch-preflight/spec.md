## MODIFIED Requirements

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

#### Scenario: herdr's omp integration is missing
- **WHEN** herdr reports its omp integration as not installed
- **THEN** the setup sub-command SHALL tell the user to run `herdr integration install omp` themselves and SHALL NOT run it

#### Scenario: herdr's Antigravity integration is missing
- **WHEN** the executor is agy and herdr reports its `antigravity-cli` integration as not installed or not current
- **THEN** the setup sub-command SHALL tell the user to run `herdr integration install antigravity-cli` themselves and SHALL NOT run it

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

#### Scenario: Only a user-level apply skill is installed
- **WHEN** the target repository has no committed apply skill but the selected executor's user-level copy exists
- **THEN** the setup sub-command and the dispatch-time gate SHALL treat the apply skill as present, and SHALL report that lanes will use the user-level copy

#### Scenario: Apply skill present but not committed
- **WHEN** the apply skill exists in the repository's working tree but is not committed, and no user-level copy exists
- **THEN** the apply skill SHALL be reported as missing, because a lane checked out from git cannot see it
