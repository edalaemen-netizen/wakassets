# Creative bible: original ideas, not copies

The reference reels (Maldives, Mamon Island) are **inspiration**. They taught the craft: flash bursts, drops,
white flashes, muffled underwater music, colour arcs. They are not templates to clone. Every trip deserves its own idea.
The craft is the vocabulary; the concept is the sentence you write with it.

## The creative process (do it every time)

1. **Watch the footage first, decide second.** Run `curate.py`, review the board, then run `concept_pitch.py`.
   The best concept is the one *this* footage can carry, not the one you like most in the abstract.
2. **Find the "one sentence".** What is this trip about? *"Strangers became family." "The ocean was the main
   character." "Every colour of the island." "A day we'll replay forever."* The concept must serve that sentence.
3. **Pick or invent a concept** (see below), then **one signature move** the viewer remembers, and no more than
   two. Restraint is what makes a signature feel like a signature.
4. **Write an original hook.** It's a promise the reel must keep. Avoid clichés unless you twist them.
5. **Design the sound like a story.** Each concept has a sound motif (heartbeat, tape, shutter, whoosh, silence).
   Sound tells the viewer *what kind of world* they're in before the picture does.
6. **Break one rule on purpose.** A long silent hold in a fast reel, a black-and-white moment in a colour piece, a
   reversed shot in a forward story. Contrast is what people remember.
7. **QC, then watch it once as a stranger would.** Would you stop scrolling? Would you send it to a friend?

## Concept library (built in: `--concept NAME`)

| Concept | The idea | Signature move | Sound motif | Needs |
|---|---|---|---|---|
| `colour` | The trip told through the colour wheel: deep blue → turquoise → green → gold → sunset pink | Rainbow **palette sweep** hook; cuts that **match by colour** across a gradient; colour names as chapters | Whoosh on each colour change | 3+ colour bands |
| `rewind` | Open on the ending, freeze, rewind the whole day, then live it forward and close **full circle** | **Reverse stuttered montage**, newest to oldest | Tape-stop, rewind chatter, a click back to play | Videos over a long day; a strong ending shot |
| `countdown` | 10 → 1 moments; the drop **is** number 1 | **Giant numerals** that accelerate into the beat | Heartbeat intro, the gap, impact on #1 | 5+ kinds of moment |
| `filmroll` | Act 1 is a 35 mm roll of stills; it burns out to white and the drop becomes **living footage** | Film rails, sprocket holes, **frame counter**, a shutter on every beat | Shutter clicks, a swell into the burn-out | 10–20 photos plus videos |
| `onetake` | The whole trip feels like **one continuous camera move** | Match on action in one direction; a whip-spin is the only way to turn | Whooshes only on turns; let the music breathe | 20+ moving-camera clips |
| `characters` | Introduce **the crew** with freeze-frame name cards, then everyone together | **Freeze + name** (cast `char:NAME` in review) | A camera click on each freeze | 3–6 people with good face shots |
| `pulse` | Learned from reel 1: themed flash bursts, then a drop | Burst → hero hold | Riser → impact, the gap | 6+ shots for each of 3 themes |
| `day` | Learned from reel 2: a day in order, an underwater muffle opening into the drop | White-flash chapters, time-of-day grade | Muffle → filter opening | Morning to sunset, people |

## Invent new concepts (the vocabulary)

**Story devices** (structure):
- Countdown
- Rewind / full circle
- Before and after
- Expectation vs reality
- A letter to someone
- "If this place were a song"
- Seasons / elements (water, earth, air, sun)
- A day in 24 cuts (one per hour)
- POV of an object (a camera, a boat, a shell)
- "Things I didn't expect"
- A map journey (A → B → C)
- Call and response (two people's POVs)

**Visual devices** (`build_edit.py` effects):
- Time: `reverse`, `stutter`, `freeze`, speed `ramp`
- Colour: `mono`, `dim`, the grades
- Frames: `postcard`, `filmroll`, `bars`
- Light: `leak`, `popflash`, white flash frames
- Motion: `zoomthru`, `spin`, `shake`, `punch`, `pushin`
- Glitch: `rgbsplit`
- Text: `count`, `chapter`, `name`, `counter`, `caption`, `hook`, `title`

**Sound devices** (`sound_design.py`):
- Whoosh, reverse swell, riser, impact, splash
- Shutter click, heartbeat, tape-stop, tape-rewind
- The gap (silence)
- Underwater muffle and filter opening
- J-cut natural sound

**Selection steering** (`bias` in `Pool.pick`):
- By colour (`hue_bias`), capture time, movement direction, faces, photo vs video, any tag

To add a concept:
1. Write `plan_<name>(P, music, pool, length, rng, opts)` in `concepts.py`, composing `P.add`, `P.burst`, `P.grid_cuts`, `P.ramp`, `P.white_flash`, `P.text`, `P.events` and `drop_hit`.
2. Write `fit_<name>(stats)`.
3. Register it in `CONCEPTS` with its roles, grade and pitch.
4. Run `selftest.py`, then add a hook-line set in `concept_pitch.py`.

Ideas waiting to be built:
- **postcards**: each chapter is a postcard with the place name.
- **elements**: water → earth → air → sun chapters, with sound beds for each.
- **24 hours**: one cut per hour of the timestamp span.
- **map**: chapter titles as coordinates.

## Taste rules

- **One idea per reel.** Two concepts fighting each other is worse than one done fully.
- **The concept must survive on mute.** Many people watch without sound, so the picture alone tells the story.
- **Faces beat landscapes for attachment; landscapes beat faces for desire.** Balance them for the sentence you chose.
- **Every effect must mean something.** A freeze means "remember this person". A rewind means "this mattered".
  A colour change means "a new chapter". An effect without meaning is noise.
- **End on a feeling, not a fact.**
- **Originality check:** if the edit could be mistaken for the reference reel, change the concept, the signature or the
  sound motif until it couldn't.
