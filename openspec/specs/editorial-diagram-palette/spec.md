# editorial-diagram-palette Specification

## Purpose

Covers how colour is chosen for an editorial-diagram figure: a fixed pool of vetted colours, rules that pick from it according to the figure's structure and destination, swapping the accent as a whole set, checking a figure against those rules, and keeping a set of figures consistent.

## Requirements

### Requirement: Colours come from a fixed pool
Every colour in a figure SHALL come from the skill's stylesheet, which holds a fixed pool: one accent set at a time (orange by default, slate blue or olive as alternatives), three group tints (sage, mist, clay) each with a card stroke and a heading ink, and a four-step neutral ladder. The agent SHALL NOT invent colours or write colour values on elements.

#### Scenario: Agent wants a fourth tint
- **WHEN** a figure has a fourth group that the agent would like to colour differently
- **THEN** the agent SHALL NOT add a new colour and SHALL follow the rule for more than three parallel groups

#### Scenario: Colour written on an element
- **WHEN** a figure has `fill="#88aa66"` on a panel
- **THEN** the palette check SHALL report that element and fail

### Requirement: A figure without a subject still carries colour
A figure SHALL NOT consist only of white, beige and ink. When no element is the subject, the accent SHALL go to the headings of its groups or layers as wayfinding, and nodes and connectors SHALL stay neutral.

#### Scenario: Neutral swimlane overview
- **WHEN** a swimlane overview has three lanes and no focal component
- **THEN** the three lane headings SHALL be in the accent colour and no node SHALL be in the accent colour

### Requirement: Parallel groups are told apart by tints
When a figure has two or three groups of equal standing (lanes, business domains), each group's panel or card SHALL take a different group tint, with outlines and text staying ink. When it has more than three such groups, none of them SHALL be tinted.

#### Scenario: Three business domains
- **WHEN** a layered overview shows user, trade and content domains side by side
- **THEN** the three domain cards SHALL use sage, mist and clay tints and their service names SHALL stay in the muted ink

#### Scenario: Five business domains
- **WHEN** a layer holds five parallel domain cards
- **THEN** no domain card SHALL be tinted

### Requirement: Ordered groups are told apart by the neutral ladder
When groups have an order or a rank (layers from entry to data, stages one to three), their panels SHALL use the neutral ladder from light to dark in that order instead of hue tints. Ladder steps and group tints SHALL NOT both be used on panels in the same figure; tinted cards inside ladder panels SHALL be allowed.

#### Scenario: Four layers
- **WHEN** a layered overview stacks entry, business, middleware and data layers and is coloured by order
- **THEN** the layer panels SHALL go from the lightest to the darkest ladder step from top to bottom

#### Scenario: Ladder and tints on the same panels
- **WHEN** a figure gives its lane panels both ladder steps and tints
- **THEN** the palette check SHALL fail and name the panels

### Requirement: Headings yield the accent to a focus
When a figure puts the accent on a subject (a focal element, the main flow, or a state that needs attention), group headings SHALL NOT also be in the accent colour; they SHALL use the heading ink of their tint or plain ink. Accent headings and tint-ink headings SHALL NOT appear in the same figure.

#### Scenario: Focused figure with tinted lanes
- **WHEN** a swimlane figure highlights the event inbox and its lanes are tinted
- **THEN** the lane headings SHALL use their tints' heading inks or plain ink, and the inbox SHALL be the only accent element besides the main flow

### Requirement: The destination can change the accent hue
When the figures will be published somewhere with its own main colour, or the user asks for it, the agent SHALL switch the accent to another hue from the pool for the whole set of figures. Switching SHALL change the accent and every colour derived from it (halo, active fill, area fill, highlighted user) together, and SHALL leave everything else unchanged.

#### Scenario: Swap to slate blue
- **WHEN** the agent swaps a figure's accent from orange to slate blue
- **THEN** the figure SHALL contain no orange-family value and its neutral and tint values SHALL be identical to before

#### Scenario: Unknown accent
- **WHEN** the agent asks for an accent that is not in the pool
- **THEN** the tool SHALL refuse and list the accents in the pool

### Requirement: Print and greyscale use the ladder
When a figure will be printed, placed in a PDF, or read in greyscale, groups SHALL be told apart by the neutral ladder rather than by hue tints.

#### Scenario: Figure for a design document PDF
- **WHEN** the user says a three-lane overview goes into a PDF design document
- **THEN** the lanes SHALL use ladder steps rather than sage, mist and clay

### Requirement: A set of figures keeps one palette
For a set of figures, the accent and the mapping from group names to tints SHALL be recorded in `palette.json` next to the figures. Before drawing another figure of the set, the agent SHALL read that record and reuse it; the same group SHALL keep the same tint in every figure of the set.

#### Scenario: Second figure of a series
- **WHEN** the first figure recorded trade domain as mist and the second figure also shows the trade domain
- **THEN** the trade domain SHALL be mist in the second figure as well

#### Scenario: Figure disagrees with the record
- **WHEN** a figure gives the trade domain the sage tint while the record says mist
- **THEN** the palette check SHALL fail and name the group, the recorded tint and the tint found

### Requirement: The palette rules are checked by a tool
A tool SHALL check a figure against the palette rules and report every violation at once: colour written on elements, classes outside the pool, classes missing from the figure's own stylesheet, more than three tints, ladder and tints on the same panels, accent headings next to an accent focus, accent headings next to tint-ink headings, a tinted element without a group name, and disagreement with the set's record. The check SHALL change nothing.

#### Scenario: Clean figure
- **WHEN** the check runs on a neutral overview with three tinted lanes and accent headings
- **THEN** it SHALL report success with the accent, the tints used and the groups found

#### Scenario: Several problems
- **WHEN** a figure has a fourth tint and a tinted card without a group name
- **THEN** the check SHALL report both problems in one run and change no file

#### Scenario: First figure of a set
- **WHEN** the check is given a set's record that does not exist yet
- **THEN** it SHALL check the figure as usual and report the missing record as a warning, not a failure

#### Scenario: Older figure given a new class
- **WHEN** a figure whose stylesheet predates the tints gives a lane `panel-sage`
- **THEN** the check SHALL fail and name the class that has no rule in the figure's stylesheet

### Requirement: Existing figures keep rendering the same
Adding the pool to the stylesheet SHALL NOT change the value of any class that existed before, so a figure drawn before this change SHALL render the same with the new stylesheet.

#### Scenario: Calibration figure
- **WHEN** `examples/timers.svg` is rendered with the stylesheet after this change
- **THEN** the PNG SHALL be pixel-identical to the one rendered before the change
