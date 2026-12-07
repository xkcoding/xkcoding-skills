# Spec Delta

## MODIFIED Requirements

### Requirement: The accent marks what the figure is about
The accent (orange unless the set of figures has switched hue) SHALL be placed on what the figure is about, decided from the context of the request, on the flow being described, or on a state that needs attention. When a figure has no single subject, such as a neutral overview, no node SHALL be in the accent colour; the accent SHALL instead go to the headings of its groups or layers, and the figure SHALL NOT be left without colour.

#### Scenario: Figure about one component
- **WHEN** a figure explains how the scheduler works
- **THEN** the scheduler SHALL be the only orange node

#### Scenario: Neutral overview
- **WHEN** a figure lays out the layers of a system without singling one out
- **THEN** no node SHALL be orange and the layer headings SHALL be orange
