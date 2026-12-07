# editorial-diagram-authoring Specification

## Purpose

Covers how an editorial-diagram figure is put together beyond its palette: which element carries the single accent, and how rounded orthogonal connectors are produced from waypoints instead of being hand-written.

## Requirements

### Requirement: The accent marks what the figure is about
The accent (orange unless the set of figures has switched hue) SHALL be placed on what the figure is about, decided from the context of the request, on the flow being described, or on a state that needs attention. When a figure has no single subject, such as a neutral overview, no node SHALL be in the accent colour; the accent SHALL instead go to the headings of its groups or layers, and the figure SHALL NOT be left without colour.

#### Scenario: Figure about one component
- **WHEN** a figure explains how the scheduler works
- **THEN** the scheduler SHALL be the only orange node

#### Scenario: Neutral overview
- **WHEN** a figure lays out the layers of a system without singling one out
- **THEN** no node SHALL be orange and the layer headings SHALL be orange

### Requirement: A figure that will be animated chooses its static focus for the whole figure
When a figure will also be animated, its static version SHALL put the accent on the element that best represents the whole figure, and the animation SHALL be allowed to lift that accent at its start so that its own moving focus is the only highlight.

#### Scenario: Overview with a moving highlight
- **WHEN** the static overview highlights the event inbox and its animation moves the highlight from component to component
- **THEN** the animation SHALL start with the inbox in its normal style and the static figure SHALL keep the inbox highlighted

### Requirement: Rounded orthogonal connectors are generated from waypoints
A tool SHALL turn a list of waypoints into the path data of an orthogonal connector whose corners are rounded with the style's 10px radius, shrinking the radius where a segment is too short for it, dropping repeated and collinear points, and refusing a pair of consecutive points that is neither horizontal nor vertical. The result SHALL report the path data and its length.

#### Scenario: Return connector around a lane
- **WHEN** the waypoints are (732,213), (732,316), (100,316), (100,241)
- **THEN** the path SHALL run down, turn with a 10px rounded corner, run left, turn up with a 10px rounded corner, and end at (100,241)

#### Scenario: Diagonal segment
- **WHEN** two consecutive waypoints differ in both x and y
- **THEN** the tool SHALL refuse with a message naming the two points

#### Scenario: Segment shorter than two radii
- **WHEN** a segment between two corners is 12px long
- **THEN** both corners on it SHALL use a radius of 6px so the curves do not overlap
