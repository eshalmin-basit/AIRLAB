# Step 4 · A Model Is Parts

> **You'll build:** a full plant cell with 11 named, coloured organelles, a **Structures** list, a **Part inspector** that describes the selected part, and buttons to switch to an animal cell.
> **Time:** about 60–90 minutes
> **Starts from:** your step 3 project
> **Reference in the finished app:** `airlab_models.py` (`Part`, `Model`, `cell`, `build_models`) and `airlab_app.py` (`rebuild_buttons`, `select`, the inspector in `frame`)

## 1. Learn the idea

A pile of shapes isn't a science model yet. A plant cell is a *collection* of structures, and each one has a **name**, a **job** and a **place**. So instead of a loose list of meshes, AirLab stores a **data model**: a careful description of what each thing *is*.

AirLab uses two kinds of record:

```
Part                                   Model
├── id           "nucleus"             ├── id         "plant"
├── name         "Nucleus"             ├── name       "Plant cell"
├── description  "Houses most of..."   ├── subtitle   "Organelles / structure & function"
├── color        (0.61, 0.43, 0.88)    ├── question   "Find the organelle that..."
├── center       where it sits         ├── answer     "mitochondria"
├── spread       which way it moves    └── parts      [Part, Part, Part, ...]
│                when separated
├── mesh         its triangles
└── shell        is it an outer layer?
```

The **id** is for the computer (short, never changes). The **name** is for people. Keeping them apart means you could translate every name into another language without breaking anything.

Once the data is organised like this, lots of features almost write themselves. The Structures list just loops over `model.parts`. The inspector just shows the selected part's `name` and `description`. A challenge just compares the part you picked with `model.answer`. Good data makes simple code.

### Try it without a computer

**Cell cards (groups of 3, 15 minutes).**

1. Each group gets a printed cell diagram. Make one index card per organelle.
2. On each card, write: an **id** (lowercase, no spaces), a **name**, a one-sentence **job**, a **colour**, and roughly **where** it sits (left/right, up/down).
3. Swap your cards with another group. Can they draw your cell using only your cards?
4. Which information was missing or confusing? Add it to your cards. That's designing a data model.

## 2. Design it in your own words

Write your answers before you open the agent.

1. List the information each part needs. Which is for the computer, and which is for people?
2. What does a whole model need besides its list of parts?
3. Which organelles does a plant cell have that an animal cell doesn't, and the other way round? How could one function build both?
4. What should happen when you click a name in the Structures list?
5. Where should part descriptions come from, so they're scientifically correct? (Look at the OpenStax links in the main README.)

**Turning it into a prompt.** Use your answers as the main part of your prompt. Tell the agent you're on step 4 and describe the behaviour, not the code. A good prompt for this step mentions:

- `Part` and `Model` dataclasses with the fields you designed
- one `cell(plant)` function that builds a plant or an animal cell, using your shapes from step 2
- one short, accurate sentence describing each organelle's job
- a Structures list on the left, built by looping over the parts, with a colour dot for each
- selecting a part highlights it in 3D and shows its name and description on the right
- buttons at the top to switch between models
- "Explain how the list buttons are built from the data."

## 3. Build it with your coding agent

These are the files that should be new or changed compared with step 3:

| File | New or changed | What it does |
|---|---|---|
| `airlab_models.py` | Changed | Adds `Part`, `Model`, `mitochondrion`, `cell(plant)` and `build_models()` |
| `airlab_scene.py` | Changed | A `Scene` that knows the current model and selected part; the shader brightens the selected part |
| `airlab_app.py` | Changed | Builds model and part buttons from the data; `select()`; draws the inspector |

**Run it.** You should see:

- a plant cell with a wall, membrane, vacuole, nucleus, chloroplasts and more
- every part listed on the left with a matching colour dot
- clicking a name lights that part up and shows its description on the right
- a button that switches to the animal cell, with a different list of parts

> **Stuck?** Compare with `cell()` in `airlab_models.py`. Notice the small `add()` helper inside it: it saves a lot of repeated typing.

## 4. Read and explain

Answer these in writing, using the finished app's code.

1. In `airlab_models.py`, list every field of `Part`. Which field would you change to recolour the nucleus?
2. How many parts does `cell(True)` make? And `cell(False)`? Which parts appear only in the plant cell, and which only in the animal cell?
3. The chloroplasts part has `center=(0,0,0)`, yet chloroplasts appear in three different places. How? (Hint: look at how its mesh is built.)
4. The ribosomes use `np.random.default_rng(14)`. Why give the random generator a fixed number (a **seed**)?
5. In `airlab_app.py`, part buttons are placed at `(35,193+i*31,203,27)`. What is the top edge (y) of the 5th part's button?
6. When the colour dot is drawn, the code uses `part.color[::-1]`. Why reverse it? (Remember step 1.)
7. Find `select()`. What message appears when you select a part normally? What changes when a challenge is running?

## 5. Tinker

Change one thing at a time. **Predict** what will happen, write your prediction down, then test it. Change it back afterwards.

1. Change the nucleus colour to `(1., 1., 0.)`.
2. Change the ribosome seed from `14` to `15`. Run it twice. Then change `range(22)` to `range(80)`.
3. Change the vacuole's `description` to something wrong, then select it. Why does it matter who writes descriptions in a science app?
4. Add a new part of your own to the animal cell, for example a second lysosome or a centriole made of tubes.

## 6. Checkpoint ✓

- [ ] The plant cell has 11 named parts and the animal cell has 9
- [ ] The Structures list is built from `model.parts`, not typed by hand
- [ ] Clicking a name highlights the part and shows its description
- [ ] Switching models updates the list and the 3D view
- [ ] I can explain the difference between a part's `id` and its `name`

**Next step:** you'll rotate, zoom and pull the cell apart, using matrices.

## Words to know

- **Data model:** a careful description of what information something has.
- **Dataclass:** a Python shortcut for making a record with named fields.
- **id:** a short, fixed name the computer uses. **name:** the name people read.
- **Organelle:** a structure inside a cell with its own job.
- **Seed:** a starting number that makes "random" results the same every run.
- **Inspector:** a panel that shows details of whatever is selected.

<details>
<summary>Answer key (for teachers)</summary>

**Section 4**

1. `id`, `name`, `description`, `color`, `center`, `spread`, `mesh`, `shell`. Change `color` to recolour it.
2. Plant: **11** (wall, membrane, cytoplasm, vacuole, nucleus, nucleolus, mitochondria, chloroplasts, golgi, er, ribosomes). Animal: **9**. Plant only: cell wall, central vacuole, chloroplasts. Animal only: lysosome. Both cells have mitochondria. That's a common misconception, and the chloroplast description says so.
3. Its mesh is several small meshes joined with `combine`, each one `shifted` to a different place, at `(-1.02,-.2,.2)`, `(.86,.7,.15)` and `(.95,-.75,.18)`. One part can be many pieces.
4. So the ribosomes land in the same places every time the app runs. Otherwise the model would look different each launch, notes attached to it would be harder to compare, and tests couldn't check it.
5. `193 + 4 × 31 = 317` (the 5th part has `i = 4`).
6. `part.color` is stored as R, G, B (the usual order), but OpenCV draws in B, G, R. Reversing the tuple converts it.
7. Normally: "Selected *name*. Choose Write to attach notes." In a challenge, it checks `part == model.answer` and says "Correct! Explain how its structure helps its function." or "Not yet. Read the part description and try again."

**Section 5**

1. The nucleus turns bright yellow, in 3D and as the dot in the list, because both read the same `color` field.
2. A different seed scatters the ribosomes in different places, but the same places every run. 80 ribosomes look crowded and slightly slower to draw.
3. The app shows wrong information with total confidence. Students trust what's on screen, so science content needs a reliable source and checking. (AirLab checked its descriptions against OpenStax.)
4. A new entry appears in the list automatically, because the list is built from the data.
</details>
