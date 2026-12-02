## ADDED Requirements

### Requirement: Unreadable progress is not unfinished work
When OpenSpec's apply status cannot be obtained for a lane whose agent is not in the middle of a turn, the sweep SHALL report the lane's progress as unreadable together with the reason, SHALL NOT classify the lane as unfinished or as claiming completion, and SHALL NOT nudge it. A continuation prompt SHALL be refused while the lane's progress is unreadable. An unreadable lane SHALL NOT count as settled. A verdict that does not depend on progress — published, verified, pushed by the lane, blocked, no agent, unknown executor, ambiguous agent, or a parked goal — SHALL be reported as before.

#### Scenario: OpenSpec times out on a finished lane
- **WHEN** a lane has finished its tasks, its agent is idle, and the apply status call times out
- **THEN** the sweep SHALL report unreadable progress with the timeout as the reason, and no continuation prompt SHALL be sent

#### Scenario: The next sweep can read it
- **WHEN** a later sweep obtains the apply status of that lane
- **THEN** the lane SHALL be classified from it as usual, and the unreadable sweep SHALL NOT have counted as a nudge

#### Scenario: Lane still working
- **WHEN** the apply status cannot be obtained while the lane's agent is working
- **THEN** the lane SHALL be reported as working

#### Scenario: OpenSpec reports an error
- **WHEN** OpenSpec answers with an error message instead of the apply status of an idle lane
- **THEN** the sweep SHALL report unreadable progress with that message as the reason
