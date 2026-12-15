# Step 5 · Rotate, Zoom, Separate

> **You'll build:** drag with the mouse to turn the model all the way round, scroll to zoom, and a **Separate** button that smoothly pulls the parts apart and puts them back. Plus **Reset view**.
> **Time:** about 60–90 minutes
> **Starts from:** your step 4 project
> **Reference in the finished app:** `airlab_scene.py` (`rotation`, `translation`, `Scene.matrix`, `Scene.tick`, `reset_pose`) and `airlab_app.py` (`mouse`, and `explode`/`reset` in `activate`)

## 1. Learn the idea

To move a 3D model, we never change its thousands of vertices. Instead, we give the GPU one small grid of 16 numbers, a **matrix**, and the GPU applies it to every vertex for us. One matrix can **move** (translate), **turn** (rotate) and **grow** (scale) a whole part at once.

The really useful trick is that matrices can be **combined by multiplying them**. AirLab builds each part's matrix like this:

```
part matrix = rotation(yaw, pitch) × zoom × translation(center + spread × explode)
              └─ turn the whole model ─┘     └─ where this part sits ─────────────┘
```

Read it from right to left. First, the part is moved to its place in the model. Then everything is turned and zoomed together. Because the turn comes *after* the move, the parts turn as one model around its middle, instead of each spinning on the spot.

- **Yaw** is turning left and right (shaking your head "no").
- **Pitch** is tipping up and down (nodding "yes").

**Separate** uses the same idea. Every part has a `spread` direction. A number called `explode` goes from 0 (together) to 1 (fully apart), and each part moves by `spread × explode`.

To make Separate *smooth*, we don't jump `explode` straight to 1. We set a **target**, and every frame `explode` moves part of the way there. This is called **easing**. It uses `dt`, so it looks the same at any frame rate.

### Try it without a computer

**Book robot (pairs, 10 minutes).**

1. Put a book on the table. Your partner gives instructions using only: "move right 10 cm" and "turn 90° clockwise".
2. Try "move right 10 cm, *then* turn 90°" with the book. Then reset and try "turn 90°, *then* move right 10 cm". Do you end up in the same place? (No! Order matters, just like matrix multiplication.)
3. Now stack three books like parts of a model. Move them apart along arrows drawn on paper, a little each turn, then a lot. That's `explode` growing from 0 to 1.

## 2. Design it in your own words

Write your answers before you open the agent.

1. Which mouse movement should change yaw, and which should change pitch? How many radians per pixel feels good?
2. Should pitch be allowed to go all the way over the top? What might go wrong if it does?
3. What's the smallest and largest zoom that makes sense? Why have limits at all?
4. Describe in words how Separate should animate, and what "target" means here.
5. What should Reset view reset, and what should it *keep*?

**Turning it into a prompt.** Use your answers as the main part of your prompt. Tell the agent you're on step 5 and describe the behaviour, not the code. A good prompt for this step mentions:

- `rotation(yaw, pitch)` and `translation(p)` functions that return 4 × 4 matrices
- each part's matrix: rotate and zoom the whole model, after moving the part to `center + spread × explode`
- mouse drag to rotate, with pitch clamped; mouse wheel to zoom, with limits
- a Separate button that sets a target, with `explode` easing towards it using `dt`
- a Reset view button
- "Explain why the order of the matrices matters."

## 3. Build it with your coding agent

These are the files that should be new or changed compared with step 4:

| File | New or changed | What it does |
|---|---|---|
| `airlab_scene.py` | Changed | `rotation`, `translation`, `Scene.matrix`, `Scene.tick` (easing), `reset_pose` |
| `airlab_app.py` | Changed | `mouse()` handles drag and wheel; Separate and Reset view buttons |
| `airlab.py` | Changed | Connects the mouse to the app with `cv2.setMouseCallback` |

**Run it.** You should see:

- dragging left and right spins the cell all the way round
- dragging up and down tips it, but it stops before flipping over
- the wheel zooms in and out, and stops at sensible limits
- Separate smoothly floats the organelles apart, and pressing it again brings them back
- Reset view puts everything back to the start

> **Stuck?** Compare with `Scene.matrix` and `Scene.tick` in `airlab_scene.py`. They're only a few lines each.

## 4. Read and explain

Answer these in writing, using the finished app's code.

1. Write out what `Scene.matrix(part)` multiplies together, in order. Where does zoom come in?
2. The plant nucleus has `center=(-.65,.22,.18)` and `spread=(-.46,.3,.35)`. Where is it when `explode` is 0? When it is 1?
3. In `tick()`, `explode` moves by `(target − explode) × (1 − exp(−dt × 9))`. At 24 frames a second, what fraction of the remaining distance does it move each frame?
4. Why use `exp(−dt × 9)` instead of just moving by a fixed `0.1` each frame?
5. In `mouse()`, dragging 100 pixels sideways changes yaw by how much? About how many degrees is that?
6. Pitch is clamped to ±1.35 radians. About how many degrees is that, and why stop short of 90°?
7. The wheel multiplies zoom by 1.1 and clamps it between `.55` and `2.2`. Starting at 1.0, how many wheel notches does it take to reach the maximum?

## 5. Tinker

Change one thing at a time. **Predict** what will happen, write your prediction down, then test it. Change it back afterwards.

1. In `tick()`, change `9` to `1`. Then try `60`.
2. In `matrix()`, swap the order so the translation comes first: `translation(...) @ global_m`. Rotate the model and press Separate.
3. Change the yaw sensitivity `.008` to `.03`.
4. Remove the clamp on pitch and drag far up. What happens to "up"?

## 6. Checkpoint ✓

- [ ] Dragging rotates the whole model as one object
- [ ] Pitch stops before the model flips over
- [ ] Zoom works and has limits
- [ ] Separate eases parts apart and back, at the same speed on any computer
- [ ] Reset view restores the starting pose
- [ ] I can explain why matrix order matters

**Next step:** you'll click directly on a part in 3D to select it, and use Cutaway to see inside.

## Words to know

- **Matrix:** a grid of numbers that can move, turn and scale points all at once.
- **Translate / rotate / scale:** move, turn, resize.
- **Yaw:** turning left and right. **Pitch:** tipping up and down.
- **Radian:** a unit for angles. π radians = 180°, so 1 radian ≈ 57°.
- **Clamp:** keep a number between a minimum and a maximum.
- **Easing:** moving smoothly towards a target, slowing down as you arrive.

<details>
<summary>Answer key (for teachers)</summary>

**Section 4**

1. `rotation(yaw, pitch)` with its 3 × 3 turning part multiplied by `zoom`, then `@ translation(center + spread × explode)`. Zoom scales the rotation part of the matrix, so the whole model grows around its middle.
2. At 0: `(-0.65, 0.22, 0.18)`, its normal place. At 1: `center + spread = (-1.11, 0.52, 0.53)`, further left, up and towards you.
3. `1 − e^(−9/24) = 1 − e^(−0.375) ≈ 0.31`, so it covers about **31%** of the remaining gap each frame. It's halfway there in about `ln 2 / 9 ≈ 0.077` seconds.
4. A fixed step per frame would animate twice as fast on a computer running twice as many frames. Using `dt` makes it take the same real time everywhere, and the formula never overshoots.
5. `100 × 0.008 = 0.8` radians, which is about **46°**.
6. `1.35 × 57.3 ≈ 77°`. At exactly 90° the model is seen from straight above, and past it "up" and "down" swap, so dragging would suddenly feel backwards. Stopping short keeps it predictable.
7. `1.1^n = 2.2` gives `n ≈ 8.3`, so it takes **9 notches** (8 notches gives about 2.14; the 9th is clamped to 2.2).

**Section 5**

1. With `1`, separating takes a few slow seconds. With `60`, it's almost instant.
2. Each part now spins around its own spot instead of the model turning as one. When separated, the parts swing in odd directions. Order matters.
3. A small drag spins the model a lot, making it hard to control.
4. The model goes over the top and upside down, and dragging starts to feel reversed. That's why the clamp is there.
</details>
