## ADDED Requirements

### Requirement: A refused start command is retried at once
When herdr refuses to type an agent's start command into the lane's pane and reports that nothing was typed, the dispatcher SHALL retry the start once as soon as the pane's shell is idle, without first waiting for an interface to appear. A second refusal SHALL be reported as the lane's failure with herdr's message, and SHALL NOT be retried.

#### Scenario: Shell not ready for a long command
- **WHEN** herdr refuses the first start because the pane's shell is not yet reading its prompt, and accepts the second
- **THEN** exactly one agent SHALL be running in the lane, and the result SHALL say that the start was retried

#### Scenario: Refused twice
- **WHEN** herdr refuses the start both times
- **THEN** the launch SHALL fail with herdr's message and no agent SHALL be running in the lane
