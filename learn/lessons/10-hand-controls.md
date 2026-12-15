# Step 10 · Hand Controls

> **You'll build:** the whole lab controlled by your hands: pinch-drag to rotate, two pinches to zoom, two open hands to separate, point and hold to select a part, and **air writing** that draws notes on the selected part.
> **Time:** about 90 minutes, plus playtesting
> **Starts from:** your step 9 project
> **Reference in the finished app:** `airlab_app.py` (`update`, `pen`, `finish_stroke`) and `airlab_controls.py` (`SmoothZoom`)

## 1. Learn the idea

You now have gestures (step 9) and actions (steps 5–7). This step connects them. The hard part isn't any single gesture. It's that **gestures clash**:

- A pinch rotates the model, but a pinch over a button presses the button.
- Pointing selects a part, but pointing in Write mode draws.
- Two pinches zoom, but each of them is also a one-hand pinch.

So `update()` checks things in a careful **order of priority**, and the first one that matches wins:

```
1. no hands?                         → let go of everything
2. finger on a button?               → press buttons, nothing else
3. Write mode?                       → only draw
4. two pinches?                      → zoom
5. two open palms?                   → separate
6. one pinch?                        → rotate
7. pointing at the model?            → select a part (point and hold)
```

**Modes** help too. In Write mode, gestures can't rotate the model, so a writing hand can't spin the cell halfway through a word.

Every gesture calls the *same* actions as the mouse. Rotating by hand and rotating by dragging both change `yaw` and `pitch`. The rest of the app doesn't need to know which you used.

**Air writing** has its own problems. When you lift your finger to move to the next word, the pen must lift too, or you'd get a long line joining the words. So a stroke ends when your finger stops pointing, when your hand disappears for over 0.3 s, or when it reappears far away.

### Try it without a computer

**Human robot (groups of 3, 15 minutes).**

1. One student is the "computer" holding a cardboard cell model. Another is the "user" doing gestures. The third reads out the priority list above, line by line.
2. The user does gestures, and the computer only acts on the **first** matching line. Try: a pinch over a paper "button", two pinches, pointing while in "Write mode".
3. Swap the order of lines 2 and 6. Now try pinching over the button. What goes wrong?
4. Write one new gesture you'd add, and decide where it belongs in the list.

## 2. Design it in your own words

Write your answers before you open the agent.

1. Write your own priority order for the gestures. Explain why buttons come before rotating.
2. How should rotation work: what does moving a pinched hand left, right, up and down do?
3. For two-pinch zoom, what should "zoom in" mean in terms of the distance between your hands?
4. When should a written stroke end? List at least three situations.
5. How will you stop one noisy frame from suddenly spinning or zooming the model?
6. Who will you ask to playtest it, and what will you watch for?

**Turning it into a prompt.** Use your answers as the main part of your prompt. Tell the agent you're on step 10 and describe the behaviour, not the code. A good prompt for this step mentions:

- your priority order, checked from the top, with only one action per update
- pinch-drag to rotate, ignoring sudden big jumps
- two pinches to zoom, based on how far apart they are compared with when the zoom started, smoothed and limited
- two open palms to separate, based on the distance between the palms
- point and hold on the model to select a part
- Write mode: pointing draws on the selected part; lifting or relaxing the finger ends the stroke; a long gap or a far jump starts a new stroke
- the mouse and hands using the same actions
- "Explain the order of the checks in `update`."

## 3. Build it with your coding agent

These are the files that should be new or changed compared with step 9:

| File | New or changed | What it does |
|---|---|---|
| `airlab_app.py` | Changed | `update(hands, now)` with the priority order; `pen()` and `finish_stroke()` for air writing; status messages |
| `airlab_controls.py` | Changed | Adds `SmoothZoom` |
| `airlab.py` | Changed | Calls `app.update(hands, now)` after each detection |

**Run it.** You should see:

- pinching and moving turns the model; letting go stops it
- two pinches moving apart zoom in, and moving together zoom out
- two open hands moving apart separate the parts
- pointing at a part and holding selects it
- in Write mode, pointing draws, relaxing your hand lifts the pen, and words don't get joined by long lines
- pinching over a button presses the button, without rotating the model

> **Stuck?** Make the status line at the bottom show which branch of `update()` ran each frame ("Two pinches: zoom", "Pen lifted", and so on). That's what the finished app does with `input_status`.

## 4. Read and explain

Answer these in writing, using the finished app's code.

1. In `update()`, the button check runs before Write mode and before rotating. What would go wrong if rotation were checked first?
2. The button check only happens when `sum(h.pinch for h in hands)<2`. Why ignore buttons during a two-hand pinch?
3. For rotation, the hand's movement changes yaw by `delta[0]*.008`, but only if `np.linalg.norm(delta)<110`. What is the `110` check for?
4. For separating, `target_explode = amount + (distance − start)/320`. If you start with the parts together and move your palms 160 px further apart, what is the target? How far apart must you move them to fully separate?
5. In `SmoothZoom.update`, find `if abs(math.log(ratio))<.025:ratio=1.0`. What is this "dead zone" for?
6. In `pen()`, a new stroke starts when the owner changes, when `now-self.stroke_time>.30`, or when the point jumps more than `105` pixels. Give a real situation for each.
7. In `pen()`, the drawing plane is `center[2]+.3`. Why put the ink slightly in front of the part instead of exactly on its centre?
8. Write mode only draws when the finger is inside `252<x<997` and `145<y<595`. What are those numbers?

## 5. Tinker

Change one thing at a time. **Predict** what will happen, write your prediction down, then test it. Change it back afterwards.

1. Change the rotation jump limit `110` to `10000`. Let your hand leave the camera and come back somewhere else while pinching.
2. Change the separate scale `320` to `80`.
3. Change the stroke gap `.30` to `2.0`. Write two words with a pause between them.
4. **Playtest:** ask someone who has never used AirLab to select the heart's left ventricle, rotate it, then write "LV" next to it. Don't help. Write down every moment they got stuck.

## 6. Checkpoint ✓

- [ ] Rotate, zoom and separate all work by hand
- [ ] Pinching over a button presses it without rotating the model
- [ ] Pointing and holding selects a part
- [ ] Air writing draws on the selected part and lifts cleanly between words
- [ ] Notes written by hand follow the part, like mouse notes
- [ ] The mouse still works for everything
- [ ] I playtested with someone else and wrote down one change

**Next step (bonus):** browse and load real 3D models from museums and the community.

## Words to know

- **Priority order:** checking rules in a fixed order, so the first match wins.
- **Mode:** a setting that changes what gestures do (Explore, Write, Zoom).
- **Conflict:** when one gesture could mean two different things.
- **Stroke:** one continuous line, from pen down to pen up.
- **Dead zone:** a small range where changes are ignored, so tiny wobbles do nothing.
- **Playtesting:** watching real people use your design to find problems.

<details>
<summary>Answer key (for teachers)</summary>

**Section 4**

1. Pinching over a button would rotate the model instead of pressing the button. Buttons would become almost impossible to use by hand.
2. Two pinches mean zoom. If one of those hands drifted over a button, it could press the button mid-zoom. Ignoring buttons keeps the two-hand gesture in charge.
3. If the hand jumps more than 110 px between updates, it was probably lost and found again (or another hand took over). Rotating by that whole jump would spin the model wildly, so the jump is ignored.
4. `0 + 160 / 320 = 0.5`, so it's halfway apart. You need `320` px more distance to reach `1` (fully separated). The result is clamped between 0 and 1.
5. Tiny changes in hand distance (under about 2.5%) are treated as "no change". Without it, natural shaking would make the model slowly breathe in and out while you hold still.
6. **Owner changes:** the other hand starts pointing. **Gap over 0.3 s:** the hand was lost for a moment, or you paused between letters. **Jump over 105 px:** you moved to start the next word, and the finger was detected again far away. Joining those with a line would ruin the writing.
7. The note should float just in front of the part, facing the camera, so it isn't hidden inside the part's surface and stays readable.
8. They're the edges of the central 3D workspace, between the left panel (ending at about x = 252), the right panel (starting at about 997), the top bar (about y = 145) and the bottom toolbar (about 595). Writing outside them would be hidden behind panels.

**Section 5**

1. When your hand reappears elsewhere, the model suddenly spins a long way. That's why jumps are ignored.
2. A small hand movement separates the parts completely, which is hard to control.
3. Two words written with a short pause get joined by a stray line, because the app thinks it's still the same stroke.
4. Answers vary. Common findings: people don't know to hold still to select; they pinch too gently; the light is behind them. Use this to discuss changing a number or the on-screen help.
</details>
