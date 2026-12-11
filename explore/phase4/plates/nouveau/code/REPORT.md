# Automatic Art Nouveau composer (phase 4)

This is the agent's hand-off, saved by the lead session; the agent's Write call was refused. All
numbers are measured in software: the shared harness at the 1.5 mm level. Nothing is
bench-tested.

At the time of writing, validation covered only the four phase 3 pictures and two hand-written
fixtures. The plant and landscape code had not run on real subjects.

## Deliverables

- `auto.py <id> [--out DIR] [--force]`: the generic programme. Support files: `place.py`,
  `motifs.py`, `colour.py` and `nv.py`.
- `run_all.sh [--force]`: runs every manifest id that has `subjects/<id>/nouveau.json` and skips
  finished plates. It writes a failure record if a process dies.
- `fixtures/make_fixtures.py`: builds `fixture_flower`, `fixture_landscape`, `fixture_missing` and
  `fixture_corrupt`, plus a fallback manifest for the phase 3 ids.
- `compare.png`: the source, the phase 3 hand-tuned plate and the automatic plate side by side.
- `val/<id>/`: the validation plates.

## How it works

Nothing in the code names a picture. The only value derived from the id is an rng seed, which sets
the phase of the contour rhythm.

### Frame family

Chosen from the subject box's aspect (height over width):

| Aspect | Frame |
|---|---|
| Tall | Round arch, or a lancet for plants or h/w of 1.7 or more |
| Round | Circle |
| Wide | Wide oval |
| Very wide | Rounded rectangle |

- A frieze needs a flat base, so wide becomes a rounded rectangle and round becomes an arch.
- Landscapes use the picture's aspect.

### Placement

A scored search of about 2,000 candidates on a 1 mm raster, taking about 2 s.

There are two halo modes:
- **whole**: an ellipse around the subject. It may leave out the thinnest 8% of outline points, so
  a beak or tail tip can break the halo, but the head must be inside.
- **head**: a disc around the head box.

The search scores five things: subject area and long-side share, ring room, empty field, halo fill
(target 0.42), and balance. One hard rule: the subject stays inside the opening.

### Ring style

Set by family: segments for felids and canids; a sun of outward petals for rodents and songbirds; a
half crown for waders and raptors.

### Support

- **Branch**: a three-band whiplash fitted to the scene's support axis. It is anchored on the
  contact point and ends in a spiral on the tail side. The spiral's extent, side and radius are
  searched.
- **Log**: a broad band, with moss in forest, wetland and garden habitats.
- **Ground or water**: a habitat band at the feet.
- **Fallback**: a line under the feet.

### Habitat

There are 10 habitat values. The habitat sets:
- the palette: two alternatives, choosing the one closer to the scene's colours;
- the border style;
- the corner fans;
- the base band;
- the tendril leaf.

### Other elements

- **Secondary animals**: a frieze only when the importance list keeps them and there are at least
  two. The figures face the centre, vary in height, and one is grazing. An unknown label gets a
  palmette instead.
- **Tendrils**: up to three spiral arms, placed in the largest empty circles and anchored on an
  edge.

### Subject drawing

| Kind | How it is drawn |
|---|---|
| Animal | Features painted by fill role, with a budget that drops small ones first. Feature boxes become regions. Birds get a feather lattice on the wing; fur gets a lighter inner tone. A thick-thin contour strip is added. |
| Plant | Tapered stem bands, leaf and petal cells with a midrib stroke, and a mandorla or bloom halo. The plant is anchored to the bottom of the opening. |
| Landscape | Layers drawn back to front, each at least 10 L* darker toward the viewer. Sky and water are banded; a sun gets a halo; leaf fans frame the view. |

### Colour

- Source colours are clamped into jewel tones.
- Greys take the subject's hue.
- At most 10 colours; the closest are merged first.

### Checks

All are logged in `plate.json`:

| Check | Rule |
|---|---|
| Halo disc colour | Chosen from 6 candidates to maximise the worst L* gap to the subject (gate at least 25) |
| Subject against field | L* gap enforced only where the body leaves the halo |
| Wire count | 90 to 250, through a five-step density ladder and up to three composes |
| Colours | 6 to 10 |
| Tendrils | Anchor and turns |
| Subject | Inside the opening |

## Results on the phase 3 pictures

| id | Frame and halo | Wires | Cells under 6 mm² | Wires under 10 mm | Largest cell | Halo L* gap | Time |
|---|---|---|---|---|---|---|---|
| leopard | Rounded rectangle, whole; branch whiplash and spiral; frieze of 4 | 247 | 1 | 49 | 0.14 | 44 | 28 s |
| squirrel | Circle, whole; diagonal log with moss | 164 | 0 | 9 | 0.29 | 41 | 15 s |
| heron | Arch, whole; water at the feet; 2 spiral vines | 193 | 4 | 65 | 0.21 | 44 | 15 s |
| fox | Circle, whole; grass band | 194 | 7 | 45 | 0.31 | 27 | 14 s |

## Gained and lost against phase 3

### Gained

- The frames and palettes now vary by rule.
- Supports follow the scene's own axis.
- The frieze figures vary.
- The border leaf varies by habitat.
- Checks and a budget loop.
- About 15 s per plate.

### Lost

- The phase 3 heron's reeds, cattails, lotus and petal crown.
- The fox's head halo, vine and fur bands.
- The squirrel's nested tail bands.
- The hand-picked palettes. Several plates are duller, and the squirrel and fox grounds are dark
  olive.
- The halo is the largest cell on the squirrel and fox, at 29 to 31% of the panel.
- The squirrel and fox share the same circle and whole-halo structure.

## Known weaknesses

- The subject drawings limit everything.
- The **head** halo mode never won, so it is untested.
- There is no rosette or stripe generator.
- The plant and landscape paths are tried only on fixtures. Dense plants may exceed the budget.
- Only one main subject is handled.
- The largest-cell share and the number of cells under 6 mm² are logged but do not drive the
  search.
