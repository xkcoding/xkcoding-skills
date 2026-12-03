# Spec Delta

## MODIFIED Requirements

### Requirement: Images are routed by kind
Every image need SHALL go through open-artifact (formerly baoyu-design), except figures drawn with editorial-diagram. Diagrams whose labels must be exact or editable SHALL be drawn by Claude itself: with editorial-diagram when an explanatory editorial figure fits, else with open-artifact. Illustrations and covers SHALL go to codex, and to agy only when codex is unavailable or the user asks. A missing tool SHALL be explained, never installed.

#### Scenario: Architecture diagram for a design document
- **WHEN** a technical design needs an architecture diagram with Chinese labels and open-artifact is available to Claude
- **THEN** Claude SHALL produce it itself and SHALL NOT call a peer

#### Scenario: Explanatory figure in the editorial style
- **WHEN** a blog post needs a figure explaining how one mechanism works, in the warm editorial style, and editorial-diagram is available
- **THEN** Claude SHALL draw it with editorial-diagram and SHALL NOT call a peer

#### Scenario: Blog cover
- **WHEN** a blog post needs a cover illustration
- **THEN** the image SHALL be requested from codex

#### Scenario: Generation quota exhausted
- **WHEN** agy reports that its image quota is exhausted
- **THEN** Claude SHALL tell the user, SHALL NOT substitute an HTML or SVG drawing for the illustration, and SHALL offer codex instead
