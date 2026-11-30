## ADDED Requirements

### Requirement: An outdated herdr integration is reported, not blocking
The dispatch-time gate SHALL distinguish a herdr integration that is not installed from one that is installed but older than the installed herdr expects. A missing integration the executor depends on SHALL stop the dispatch. An outdated one SHALL be reported as a single line with the command the user can run, and the dispatch SHALL continue. When herdr's answer cannot be interpreted, the gate SHALL say so in one line and SHALL continue.

#### Scenario: Integration outdated after a herdr update
- **WHEN** herdr reports its omp integration as outdated and everything else is in place
- **THEN** `/dispatch:omp` SHALL proceed and its report SHALL name `herdr integration install omp`

#### Scenario: Integration not installed
- **WHEN** herdr reports the integration the executor depends on as not installed
- **THEN** the dispatch SHALL stop and SHALL name the command for the user to run

## MODIFIED Requirements

### Requirement: Version drift is reported, not blocking
When an installed tool's version differs from the version the driver documentation was verified against, the skill SHALL report the difference as a single line and SHALL continue. For herdr the version of the running server SHALL be determined separately from that of the installed command, and a difference between the two SHALL be reported in the same way.

#### Scenario: Newer codex than verified
- **WHEN** the installed `codex` is newer than the verified version
- **THEN** the dispatch SHALL proceed and its report SHALL include one line naming both versions

#### Scenario: herdr updated but its server not restarted
- **WHEN** the installed herdr command is newer than the running herdr server
- **THEN** the report SHALL include one line naming both versions, and the dispatch SHALL proceed

#### Scenario: Server version cannot be read
- **WHEN** no herdr server is running or its version cannot be read
- **THEN** the server version SHALL be reported as unknown and SHALL NOT be taken from the installed command
