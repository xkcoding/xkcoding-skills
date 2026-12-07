# Spec Delta

## MODIFIED Requirements

### Requirement: Animation adds no colours
Every frame SHALL be coloured only through the stylesheet classes of the figure. When the figure's stylesheet lacks a class that animation needs, the class SHALL be supplied with the values from the skill's own template, translated to the figure's own accent, so figures drawn from an older template or with a switched accent still animate without bringing in another accent.

#### Scenario: Figure drawn before the dot class existed
- **WHEN** a figure whose stylesheet has no `.dot` class is animated with dot packets
- **THEN** the dots SHALL render in the template's accent colour and no colour SHALL be written on elements

#### Scenario: Slate-blue figure without the dot class
- **WHEN** a figure whose accent was switched to slate blue and whose stylesheet has no `.dot` class is animated with dot packets
- **THEN** the dots SHALL render in slate blue and no frame SHALL contain an orange-family value
