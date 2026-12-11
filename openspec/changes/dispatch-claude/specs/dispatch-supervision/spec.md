## MODIFIED Requirements

### Requirement: A parked goal is resumed only when nobody parked it deliberately
When the lane's executor reports its goal as limited by usage, the supervisor SHALL resume it at most once per sweep. When the goal is paused and the supervisor has no record of pausing it, or when the goal is blocked or limited by a budget, the supervisor SHALL escalate and SHALL NOT resume it. Goal states that an executor does not report SHALL NOT be inferred from the pane.

#### Scenario: Usage limit hit
- **WHEN** a lane's goal is reported as usage-limited
- **THEN** the supervisor SHALL send one resume in that sweep and re-evaluate on the next sweep

#### Scenario: Goal paused by an unknown hand
- **WHEN** a lane's goal is paused and no pause is recorded for it
- **THEN** the supervisor SHALL NOT resume it and SHALL report the lane as waiting on the user

#### Scenario: omp goal blocked
- **WHEN** an omp lane's goal is reported as blocked
- **THEN** the supervisor SHALL escalate the lane with the recorded reason and SHALL NOT resume it

#### Scenario: agy lane stopped with tasks left
- **WHEN** an agy lane, whose executor reports no goal state, is idle with tasks remaining
- **THEN** the supervisor SHALL NOT send a goal resume, and SHALL handle the lane as a stopped lane: read the pane, surface a question or blocker, or otherwise send one continuation prompt

#### Scenario: claude lane stopped with tasks left
- **WHEN** a claude lane is idle with tasks remaining, whatever goal state its session records
- **THEN** the supervisor SHALL NOT send a goal resume, because Claude Code has no command to resume a goal, and SHALL handle the lane as a stopped lane

## ADDED Requirements

### Requirement: A claude lane's goal state is read from its session record
For a claude lane, the goal state SHALL be taken from the latest goal evaluation Claude Code recorded in the lane's session transcript: active while the latest evaluation says the condition is not met, complete once it says the condition is met. When the transcript cannot be found or holds no goal evaluation, the goal state SHALL be reported as unavailable with the reason. The pane SHALL NOT be opened or read to obtain it.

#### Scenario: Goal still being worked on
- **WHEN** a claude lane's latest recorded goal evaluation says the condition is not met
- **THEN** the overview SHALL report the lane's goal as active

#### Scenario: Goal met
- **WHEN** a claude lane's latest recorded goal evaluation says the condition is met
- **THEN** the overview SHALL report the lane's goal as complete, and completion of the lane SHALL still be judged from its tasks and working tree

#### Scenario: Session not yet primed
- **WHEN** a claude lane's session has no goal evaluation recorded
- **THEN** the goal state SHALL be reported as unavailable and no goal state SHALL be inferred
