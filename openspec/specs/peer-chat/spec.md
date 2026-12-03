# peer-chat Specification

## Purpose
Lets Claude consult codex, agy and omp in informal work — reviewing a technical design, discussing a plan, reviewing a blog post, illustrating a document — and bring back opinions or images, without OpenSpec, worktrees or pull requests, while the peers never change the user's repository.

## Requirements

### Requirement: Calls cannot write the target repository
Every peer call SHALL run in a posture where the peer can read the target repository and an operating-system sandbox denies writes to it, including its git metadata. For agy and omp the sandbox SHALL cover the whole agent process, so that the agent's own extensions and its requests to leave its own sandbox stay inside it, and the client SHALL NOT perform writes or run commands on the agent's behalf outside it. When that sandbox cannot be applied, the call SHALL be refused. The deliverable SHALL always be written by Claude, never by the peer.

#### Scenario: A peer tries to write during a review
- **WHEN** agy or omp, with all its permission requests approved, tries to write a file in the repository through its editing tool and through the shell
- **THEN** both writes SHALL fail and neither file SHALL appear on disk

#### Scenario: Reading the repository
- **WHEN** a peer reads files or runs read-only git and search commands in the repository
- **THEN** those reads SHALL succeed

#### Scenario: Sandbox unavailable
- **WHEN** the operating-system sandbox for agy or omp is not available
- **THEN** that peer SHALL NOT be started and the result SHALL say why, while codex SHALL still be usable

### Requirement: Repository changes during a call are reported
The state of the target repository SHALL be captured before and after every call. Paths whose state differs SHALL be reported as changed during the call, without claiming who changed them. Nothing SHALL be deleted or restored.

#### Scenario: A file appears during a call
- **WHEN** the user creates a file in the repository while a call is running
- **THEN** the path SHALL be reported and the file SHALL be left as it is

#### Scenario: Already modified file changes again
- **WHEN** a file with uncommitted changes is changed again during the call
- **THEN** the path SHALL be reported and its content SHALL be left as it is

#### Scenario: Pre-existing uncommitted work
- **WHEN** the repository had uncommitted changes before the call and nothing changed during it
- **THEN** nothing SHALL be reported

### Requirement: Peers are briefed, not assumed to share context
Every call SHALL carry a brief that states the task, the material (inline or as absolute paths), the expected shape and length of the answer, and that the peer must not modify files. A peer's answer SHALL be treated as an opinion: Claude SHALL tell the user which points it adopted and which it did not, and why.

#### Scenario: Asking for a review
- **WHEN** the user asks for codex's opinion on a design document
- **THEN** the brief sent to codex SHALL name the document by absolute path or include it, and SHALL state what kind of feedback is wanted

### Requirement: A conversation can continue
agy and omp SHALL be addressable by a named conversation, and codex by its most recent conversation in that repository within the current Claude session. A follow-up SHALL reach the same peer session with its earlier context, without resending the original brief.

#### Scenario: Follow-up question
- **WHEN** Claude sends a follow-up to an existing named conversation with agy
- **THEN** agy SHALL answer with knowledge of the earlier brief

#### Scenario: Continuing codex
- **WHEN** Claude sends a follow-up to codex in a repository where codex was asked about a design earlier in the same Claude session
- **THEN** codex SHALL answer within that most recent conversation

### Requirement: One brief can go to several peers
The same brief SHALL be sendable to several peers at once. Claude SHALL wait for all of them, SHALL attribute every point to the peer that made it, and SHALL report a peer that failed or returned no text instead of omitting it.

#### Scenario: One peer returns nothing
- **WHEN** a brief goes to codex, agy and omp and agy ends its turn without any text
- **THEN** the summary SHALL include codex's and omp's points and SHALL state that agy returned nothing and why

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

### Requirement: Generated images come back through Claude
An image call SHALL run with a scratch directory outside the repository as the peer's working directory. Claude SHALL accept only an image file created during that call, inside the scratch directory or the peer's own image directory, and SHALL copy it into the document's assets location itself.

#### Scenario: Image delivered
- **WHEN** codex finishes an illustration call
- **THEN** Claude SHALL locate the image produced by that call, copy it next to the document, and reference it from the document

#### Scenario: Peer reports a path that was not produced by the call
- **WHEN** the only image paths a peer's reply names do not exist or predate the call
- **THEN** the call SHALL be treated as failed and no such file SHALL be copied

### Requirement: Environment check before first use
The skill SHALL offer a check that reports, for each peer, whether its runtime is installed, signed in and runnable, with versions, and whether open-artifact is available to Claude. Anything missing SHALL be reported with the user-run command that fixes it; the check SHALL NOT install or sign in anything itself.

#### Scenario: acpx missing
- **WHEN** acpx is not installed
- **THEN** the check SHALL report agy and omp as unavailable and SHALL show the install command, while codex SHALL still be reported on its own
