# editorial-diagram-animation Specification

## Purpose

Turns a finished editorial-diagram figure into a seamlessly looping animation that shows what the figure means — which component acts, what data moves where, how stored records and states change — driven by a declarative timeline that the agent writes and a script that renders it deterministically.

## Requirements

### Requirement: The format is chosen with the user, with a recommendation
When a request does not say whether a figure should be static or animated, the agent SHALL ask once before drawing, offering a static figure and an animated figure (which also delivers the static one). The option the agent recommends SHALL come first and SHALL state the reason drawn from the context: what the figure depicts, where it will be published, and the cost of animating. When the request already states the format, the agent SHALL NOT ask.

#### Scenario: Process figure with no stated format
- **WHEN** the user asks for a figure of a flow whose steps happen one after another over time, without saying static or animated
- **THEN** the agent SHALL ask once, with the animated option first, marked as recommended, and the reason naming the step-by-step flow

#### Scenario: Structure figure with no stated format
- **WHEN** the user asks for a figure of a single component's structure or a set of options, without saying static or animated
- **THEN** the agent SHALL ask once, with the static option first, marked as recommended, and the reason naming that nothing in it happens over time

#### Scenario: Destination that cannot play animation
- **WHEN** the context says the figure goes into a PDF or print
- **THEN** the static option SHALL be recommended and the reason SHALL say that only the first frame of an animation would show there

#### Scenario: Animation tools missing
- **WHEN** the first-run check has reported `ffmpeg` missing and the agent offers the animated option
- **THEN** that option SHALL say that `ffmpeg` would have to be installed first

#### Scenario: Format already stated
- **WHEN** the user asks for "一张动图" or "一张静态图"
- **THEN** the agent SHALL proceed in that format without asking

### Requirement: Several figures are decided in one question
When one request needs several figures and their format is not stated, the agent SHALL ask a single question that lists each planned figure with its recommended format and reason, and SHALL let the user pick which figures to animate.

#### Scenario: Illustrating an article
- **WHEN** the user asks for figures for an article and the agent plans four figures, two of them depicting flows over time
- **THEN** one question SHALL list all four figures, mark the two flows as recommended for animation, and let the user choose any subset

### Requirement: An animation starts from a finished static figure
An animation SHALL be produced only from a static figure that has already been drawn, rendered and inspected under the existing editorial-diagram rules. The static SVG and its @2x PNG SHALL remain deliverables in their own right and SHALL NOT be altered by animating. Elements that the timeline acts on SHALL be addressed by `id` attributes in that SVG.

#### Scenario: Animating an existing figure
- **WHEN** the user asks for an animated version of a figure
- **THEN** the static SVG and PNG SHALL be finished first and delivered unchanged alongside the animation

#### Scenario: Adding ids to a figure
- **WHEN** `id` attributes are added to an existing figure so that it can be animated
- **THEN** its static rendering SHALL be pixel-identical to the rendering before the ids were added

### Requirement: Every beat states what it shows
A timeline SHALL be a sequence of beats, and every beat SHALL carry a one-sentence note saying what that moment of the figure's process shows. A timeline with a beat lacking a note SHALL be refused.

#### Scenario: Beat without a note
- **WHEN** a timeline contains a beat with no note
- **THEN** validation SHALL fail and name that beat

### Requirement: Timelines are validated before any frame is drawn
Before rendering, the timeline SHALL be checked: every action SHALL be one of the supported actions, every referenced element SHALL exist in the SVG, every path an action follows SHALL be one the tool can trace, and timings SHALL fit inside their beat. All problems found SHALL be reported together, each naming the beat and action, and nothing SHALL be rendered while any remains.

#### Scenario: Unknown element and unknown action
- **WHEN** a timeline refers to an id that is not in the SVG and uses an action name that is not supported
- **THEN** validation SHALL report both problems in one result and SHALL render nothing

#### Scenario: Path with unsupported commands
- **WHEN** a packet is asked to follow a path that uses elliptical arcs
- **THEN** validation SHALL refuse it and say which path and command

### Requirement: Transient actions end with their window
The actions that show momentary activity — highlighting the current component, marking a connector as transmitting, moving a packet, scanning records, and marking something as waiting — SHALL affect the figure only during their time window and SHALL leave no trace afterwards.

#### Scenario: Highlight after its beat
- **WHEN** a component was highlighted during one beat and the next beat highlights another
- **THEN** the first component SHALL be back to its static appearance once its window has ended

### Requirement: Persistent actions keep their result until the loop resets
The actions that change the figure's data — an element appearing or disappearing, a text or state changing, a counter advancing, a size or position changing, a connector being drawn — SHALL keep their resulting state after their window ends, until the loop resets.

#### Scenario: State flip persists
- **WHEN** a status flips from 待合并 to 已合并 in one beat
- **THEN** it SHALL read 已合并 in every later frame until the reset at the end of the loop

### Requirement: The loop is seamless
At the end of every loop all persistent changes SHALL return to the initial state over a reset period, so that the last frame and the first frame are identical and the animation loops without a jump. The tool SHALL verify this and fail if they differ.

#### Scenario: Looping playback
- **WHEN** the rendered animation reaches its last frame and loops
- **THEN** the last frame SHALL be identical to the first frame

### Requirement: The current step is emphasised
When a beat declares which step of the figure it belongs to, that step is current for the beat. While a step is current, the labels belonging to it SHALL keep their static appearance and the labels of other steps SHALL be dimmed without changing colour. When no step is current, all labels SHALL keep their static appearance.

#### Scenario: Moving to the next step
- **WHEN** the timeline moves from step 1 to step 2
- **THEN** step 2's labels SHALL be shown as in the static figure and step 1's labels SHALL be dimmed

### Requirement: Packets show what moves and where
A packet SHALL travel along a connector in the figure or along a route declared in the timeline, in the direction of the data. A packet SHALL be either a labelled pill carrying its content or a plain dot, and SHALL fade in after leaving its source and fade out on arrival rather than overlapping the source or target component.

#### Scenario: Labelled packet
- **WHEN** a packet labelled "PR #512" travels from the source node into the queue
- **THEN** the pill SHALL show "PR #512" and move along the declared path from source to destination

### Requirement: Packets do not hide step labels
While a packet overlaps a step label, that label SHALL be faded so the packet stays readable. Other overlaps — a packet over a component or over non-label text — and connectors too short to carry a labelled packet SHALL be reported as warnings that name the elements and the time range, without blocking rendering.

#### Scenario: Packet passes a label
- **WHEN** a packet's pill passes over the label "3. squash-merge"
- **THEN** that label SHALL be faded for the frames in which they overlap and SHALL return afterwards

#### Scenario: Connector too short
- **WHEN** a labelled packet is placed on a connector shorter than its pill
- **THEN** the check SHALL warn about that connector and suggest a dot instead

### Requirement: Animation adds no colours
Every frame SHALL be coloured only through the stylesheet classes of the figure. When the figure's stylesheet lacks a class that animation needs, the class SHALL be supplied with the values from the skill's own template, translated to the figure's own accent, so figures drawn from an older template or with a switched accent still animate without bringing in another accent.

#### Scenario: Figure drawn before the dot class existed
- **WHEN** a figure whose stylesheet has no `.dot` class is animated with dot packets
- **THEN** the dots SHALL render in the template's accent colour and no colour SHALL be written on elements

#### Scenario: Slate-blue figure without the dot class
- **WHEN** a figure whose accent was switched to slate blue and whose stylesheet has no `.dot` class is animated with dot packets
- **THEN** the dots SHALL render in slate blue and no frame SHALL contain an orange-family value

### Requirement: Keyframes can be inspected before encoding
The tool SHALL produce a keyframe sheet with one frame per beat, each captioned with its beat number, time and note, and SHALL render single frames at requested times. The agent SHALL open the sheet before delivering an animation and fix overlaps, text overflowing boxes, or motion that contradicts the figure.

#### Scenario: Previewing a timeline
- **WHEN** the agent previews a three-beat timeline
- **THEN** a sheet with three captioned frames SHALL be written and its path reported

#### Scenario: Inspecting a warning
- **WHEN** a check reports an overlap at 4.2 s
- **THEN** the agent SHALL be able to render the frame at 4.2 s on its own to look at it

### Requirement: Durations follow how viewers attend to the figure
The check SHALL warn when an action is shorter than its minimum duration, when a beat holds more changes than a viewer can attend to in its time, when more than two packets move at once, and when the final state is not held long enough to scan the figure. The minimums SHALL come from the time a viewer needs to move their gaze to a new place, notice the change and read transient text.

#### Scenario: Packet shorter than the gaze needs
- **WHEN** a packet on a short connector lasts 0.35 seconds
- **THEN** the check SHALL warn that it ends before the viewer's gaze arrives and name the minimum

#### Scenario: Crowded beat
- **WHEN** six changes in different places happen within the first second of a beat
- **THEN** the check SHALL warn that the beat is too short and give a suggested length

### Requirement: Durations can be allocated automatically
A retime command SHALL rewrite a timeline so that every action meets its minimum and every beat gives the viewer time to attend to each change. It SHALL delay only the changes the viewer could not yet attend to, keep gaps that were already wide enough, and raise packets and state changes only to their minimum. It SHALL only lengthen, and checking its output SHALL report no timing warnings.

#### Scenario: Retiming a timeline written at the original article's pace
- **WHEN** a timeline written at the original article's pace is retimed
- **THEN** beats with few changes SHALL stay short, crowded beats SHALL grow, and checking the result SHALL report no timing warnings

### Requirement: The pace of a whole timeline can be scaled
A timeline SHALL accept a pace factor that multiplies every duration in it — beats, action offsets and lengths, hold and reset — so that the whole animation can be slowed down or sped up by changing one number. The default SHALL be 1.

#### Scenario: Slowing an animation down
- **WHEN** a six-second timeline is given a pace of 1.5
- **THEN** the loop SHALL last nine seconds, every action SHALL keep its place relative to its beat, and the first and last frames SHALL still be identical

### Requirement: The user can be highlighted like a component
Highlighting the current participant SHALL also work on the user glyph: the glyph SHALL change to the accent tone sampled from the original figures and its name SHALL turn to the accent colour, without a halo.

#### Scenario: Message reaches the user
- **WHEN** a beat highlights the user group after a message is delivered to the user
- **THEN** the glyph SHALL fade to the user-highlight colour and its name to the accent colour, then fade back after the window

### Requirement: Output formats and frame rate
The animation SHALL be encoded as a looping GIF and, on request, as an MP4. The frame rate SHALL be 20 or 25 frames per second, because GIF frame delays are whole hundredths of a second; other rates SHALL be refused. The result SHALL report frame count, duration, pixel size and file size of every output.

#### Scenario: Unsupported frame rate
- **WHEN** a timeline asks for 30 frames per second
- **THEN** validation SHALL refuse it and name the supported rates

#### Scenario: Encoding both formats
- **WHEN** both GIF and MP4 are requested
- **THEN** both files SHALL be written and their frame count, duration, dimensions and size reported

### Requirement: Rendering is deterministic
Rendering the same SVG with the same timeline and options SHALL produce identical frames.

#### Scenario: Rendering twice
- **WHEN** the same animation is rendered twice
- **THEN** the frames of both runs SHALL be identical

### Requirement: Animation dependencies are checked, not installed
The first-run check SHALL report whether `ffmpeg` is available. Missing `ffmpeg` SHALL affect only encoding: static figures, timeline checks and keyframe previews SHALL keep working, and the user SHALL be asked before anything is installed.

#### Scenario: No ffmpeg
- **WHEN** `ffmpeg` is not installed and the user asks for an animated figure
- **THEN** the check SHALL report it missing, the agent SHALL ask whether to install it, and the static figure and keyframe preview SHALL still be produced
