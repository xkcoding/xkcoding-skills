## ADDED Requirements

### Requirement: omp's placeholder hint is not typed text
A hint that omp shows in its empty input box SHALL NOT be read as text waiting to be submitted. Text that a person or a prompt actually put in the input box SHALL still be recognised as such, and nothing SHALL be typed over it.

#### Scenario: Hint at start-up
- **WHEN** omp has drawn its interface and its empty input box shows a right-aligned hint
- **THEN** the pane SHALL be read as an empty input box, and the launch SHALL be reported as successful

#### Scenario: Hint about running agents
- **WHEN** an idle omp shows a right-aligned hint whose wording the engine has never seen
- **THEN** the pane SHALL be read as an empty input box

#### Scenario: Text left in the box
- **WHEN** the input box holds text directly after its prompt sign
- **THEN** the pane SHALL be read as holding typed text and a prompt SHALL be refused
