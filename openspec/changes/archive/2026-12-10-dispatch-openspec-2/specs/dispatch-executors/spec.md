## MODIFIED Requirements

### Requirement: An omp lane's file tools are confined to the same writable locations
omp's file-writing tools SHALL be allowed to write only inside the same writable locations as the sandbox, with every symbolic-link component resolved and every existing component spelled as on disk before comparison, including a final link whose target does not exist yet. An edit SHALL be checked against every file it names — each file header of its patch text however indented or spaced, every move or rename destination, and any `path` it also carries — and an edit whose files cannot all be named SHALL be blocked. omp's file-reading tools SHALL NOT read the directories the sandbox denies reading — directly, through a symbolic link, or by searching or finding through one of their ancestors — and SHALL read only plain filesystem paths: a target carrying a scheme (with or without `//`, by omp's own rule that a one-letter scheme, a dotted name or a following line selector such as `README.md:1-20` is not one), containing `://` or starting with `www.` SHALL be blocked, and a target listing several paths SHALL have each of them checked. The goal SHALL name the OpenSpec apply skill by a plain path: its path in the lane when the lane has one, otherwise the absolute, symbolic-link-resolved path of the user-level copy, which SHALL lie outside the directories the lane may not read. When neither exists the lane SHALL NOT be started or primed. By default a call outside these limits SHALL be blocked and the reason returned to the model. Under `--strict` an out-of-bounds write SHALL instead wait for a human's approval, which the supervisor SHALL surface and SHALL NOT answer; out-of-bounds reads SHALL stay blocked.

#### Scenario: Write inside the lane through an alias path
- **WHEN** an omp lane writes a file whose path reaches the worktree through a symbolic link
- **THEN** the write SHALL succeed

#### Scenario: Reading a protected directory
- **WHEN** an omp lane's read tool targets a file under `~/.ssh`, or its grep or find tool searches the home directory
- **THEN** the call SHALL be blocked and nothing from the protected directory SHALL reach the model

#### Scenario: Reading a URL or an internal resource
- **WHEN** an omp lane's read tool targets `https://example.com`, a `www.` address, or an internal URI such as `ssh://`, `proc://`, `vault://` or `mcp://`
- **THEN** the call SHALL be blocked and no network request or internal resource read SHALL happen

#### Scenario: Reading the OpenSpec apply skill
- **WHEN** an omp lane reads the apply skill's `SKILL.md` by the path its goal names
- **THEN** the call SHALL be allowed, while `skill://openspec-apply-change` SHALL be blocked

#### Scenario: Read target that omp would repair or split
- **WHEN** an omp lane's read tool targets `https:/host/x`, `urn:x:y`, or `README.md;~/.ssh/id_rsa`
- **THEN** the call SHALL be blocked and nothing SHALL be fetched or read

#### Scenario: Reading lines of a root file
- **WHEN** an omp lane's read tool targets `README.md:1-20` or `Makefile:12`
- **THEN** the call SHALL be allowed

#### Scenario: Different letter case on a case-insensitive disk
- **WHEN** an omp lane writes `.GIT` in its worktree or reads `~/.SSH/config`
- **THEN** the call SHALL be blocked as for `.git` and `~/.ssh/config`

#### Scenario: Multi-file or moving edit
- **WHEN** an omp lane's edit names a file inside the lane together with one outside it, or moves a file inside the lane to a destination outside it
- **THEN** the call SHALL be blocked and no file SHALL change

#### Scenario: Write through a dangling symbolic link
- **WHEN** an omp lane writes to a link inside its worktree whose not-yet-existing target lies outside the writable locations
- **THEN** the call SHALL be blocked and the target SHALL NOT be created

#### Scenario: Write outside the lane, default posture
- **WHEN** an omp lane's write or edit tool targets a path outside the writable locations
- **THEN** the call SHALL be blocked, no file SHALL change, and the model SHALL receive the reason

#### Scenario: Write outside the lane, strict posture
- **WHEN** the same call happens in a lane started with `--strict`
- **THEN** the lane SHALL wait for approval and the next sweep SHALL report the request to the user

#### Scenario: Apply skill installed only for the user
- **WHEN** an omp lane's worktree has no `openspec-apply-change/SKILL.md` under `.omp/skills/`, `.agents/skills/` or `.claude/skills/`, and `~/.agents/skills/openspec-apply-change/SKILL.md` exists
- **THEN** the goal SHALL name the resolved absolute path of that file, and the lane's read of it SHALL be allowed

#### Scenario: No apply skill anywhere
- **WHEN** an omp lane's worktree has no apply skill and no user-level copy resolves to a readable file
- **THEN** starting or priming the lane SHALL be refused with that reason, and no goal naming a nonexistent path SHALL be sent
