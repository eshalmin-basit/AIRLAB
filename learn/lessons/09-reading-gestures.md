# Step 9 · Reading Gestures

> **You'll build:** the app recognising **pointing**, **pinching** and an **open palm** from the 21 hand points, a steady cursor that follows your index fingertip, and buttons you press by pointing and holding.
> **Time:** about 90 minutes
> **Starts from:** your step 8 project
> **Reference in the finished app:** `airlab_tracking.py` (`finger_up`, `is_pointing`, `classify_landmarks`, `OneEuro`, `Hands.read`) and `airlab_controls.py` (`GesturePointer`, `DwellSelection`, `sticky_hit`)

## 1. Learn the idea

The AI gives us 21 points. It doesn't tell us "the student is pointing". We decide that ourselves with simple **rules** about distances between points.

**Is a finger up?** Compare two distances from the wrist (point 0): to the fingertip and to the middle knuckle. If the tip is clearly further away than the knuckle (10% further), the finger is straight. This works at any hand angle, because it only uses distances.

**Pointing** = index finger up, the other three fingers curled.

**Pinch** = thumb tip (4) and index tip (8) close together. "Close" must be measured **relative to the size of the hand**, because a hand near the camera looks huge and one far away looks tiny. So we divide by the palm size.

Two problems make raw rules feel bad:

1. **Flicker.** If the pinch distance wobbles around the limit, the pinch turns on, off, on, off. The fix is **hysteresis**: one limit to *start* pinching (tight: 0.30) and a looser one to *stop* (0.47). Your fingers must clearly open before the pinch ends. A thermostat works the same way.
2. **Shaky cursor.** Landmarks jitter by a few pixels even when your hand is still. Averaging smooths the jitter but makes the cursor lag. The **One Euro filter** solves both: it smooths a lot when you move slowly (steady for aiming) and very little when you move fast (no lag).

Finally, **point and hold** presses a button: a ring fills around the cursor in about a third of a second. A button fires **once**, then waits until you move away, so holding still doesn't keep pressing it.

### Try it without a computer

**Rule detectives (groups of 3, 15 minutes).**

1. One student makes a gesture: point, pinch, fist, open palm or peace sign. The second student measures with a ruler: wrist to index tip, wrist to index middle knuckle, thumb tip to index tip, and palm width.
2. The third student writes rules, like "pinch if thumb-to-index is less than a third of the palm width". Test the rules on new gestures. Which rules fail?
3. Hysteresis: slowly open a pinch while the group calls "pinch" or "not pinch" with one limit. Then use two limits (close at 3 cm, open at 5 cm). Which flickers less?

## 2. Design it in your own words

Write your answers before you open the agent.

1. Write your rule for "finger is up", using distances from the wrist.
2. Write your rules for pointing, pinch and open palm.
3. Why must the pinch limit be measured relative to hand size? What will you use as the hand's size?
4. Explain hysteresis for the pinch in your own words, with your two numbers.
5. Which point should the cursor follow, and how will you stop it shaking without making it slow?
6. How long should you have to point at a button before it presses? How do you stop it pressing again and again?

**Turning it into a prompt.** Use your answers as the main part of your prompt. Tell the agent you're on step 9 and describe the behaviour, not the code. A good prompt for this step mentions:

- your finger-up, pointing, pinch and open-palm rules, measured relative to palm size
- hysteresis for pinching, and a pen-down rule that's a little more forgiving for pointing
- a `Hand` record per tracked hand with its fingertip, pinch point, palm and gestures
- a One Euro filter for the cursor, which resets when the hand changes or jumps
- point and hold to press a button, with a filling ring, firing only once
- a small "sticky" margin so a button stays targeted while your finger wobbles at its edge
- "Explain how the One Euro filter decides how much to smooth."

## 3. Build it with your coding agent

These are the files that should be new or changed compared with step 8:

| File | New or changed | What it does |
|---|---|---|
| `airlab_tracking.py` | Changed | `finger_up`, `is_pointing`, `classify_landmarks`, `OneEuro`, and a full `Hands.read` that returns `Hand` records |
| `airlab_controls.py` | **New** | `GesturePointer` (steady cursor), `DwellSelection` (point and hold), `sticky_hit` |
| `airlab_app.py` | Changed | Draws the cursor and the filling ring; pointing at a button presses it |

**Run it.** You should see:

- a cursor that follows your index fingertip smoothly, without shaking
- the terminal or screen showing "pointing", "pinch" or "open palm" correctly
- a pinch that doesn't flicker when your fingers are nearly touching
- pointing at a button fills a ring and presses it once

> **Stuck?** Print the pinch ratio every frame while you slowly open and close a pinch. Seeing the numbers makes choosing limits much easier.

## 4. Read and explain

Answer these in writing, using the finished app's code.

1. In `finger_up`, what does `ratio=1.1` mean? Why not use `1.0`?
2. In `is_pointing`, starting a stroke needs `others == 0`, but while drawing (`pen_down`) it allows `others <= 1`. Why make it more forgiving once drawing has started?
3. In `Hands.read`, `palm=max(_d(lm,5,17),_d(lm,0,9),20)`. Which two distances are these? Why include `20`?
4. Find `pinched=ratio < (.47 if self.pinches.get(label,False) else .30)`. Explain how this creates hysteresis. A hand has ratio `0.40`. Is it pinching?
5. In `OneEuro`, `alpha = 1/(1 + tau/dt)` with `tau = 1/(2π × cutoff)`. The cursor uses `cutoff = 3.0 + 0.03 × speed`. At 20 detections a second, `alpha` is about **0.49** when your hand is still, and about **0.91** when it moves at 1000 pixels a second. What does a bigger `alpha` mean for the cursor?
6. In `GesturePointer.update`, when are the filters reset? Why is that needed?
7. In `DwellSelection.update`, find `fire=self.latched!=target and (...)`. How does `latched` stop a held button from firing again and again?
8. `sticky_hit` uses `margin=9`. What problem does this extra margin solve?

## 5. Tinker

Change one thing at a time. **Predict** what will happen, write your prediction down, then test it. Change it back afterwards.

1. Change the pinch limits to `.30` and `.30` (no hysteresis). Slowly close and open a pinch near the limit.
2. In `GesturePointer`, change `OneEuro(3.0,.03)` to `OneEuro(0.3,0)`. Move quickly, then hold still.
3. Change it to `OneEuro(30,0)`. Hold your finger still and watch the cursor.
4. In `DwellSelection.update`, change the default `duration=.32` to `2.0`, then `0.1`. Which feels best for students?

## 6. Checkpoint ✓

- [ ] Pointing, pinch and open palm are detected at different distances from the camera
- [ ] A pinch near the limit doesn't flicker
- [ ] The cursor is steady when still and keeps up when moving fast
- [ ] Pointing and holding presses a button once, with a filling ring
- [ ] I can explain hysteresis and the One Euro filter

**Next step:** you'll connect all the gestures to the lab: rotate, zoom, separate, select and write in the air.

## Words to know

- **Gesture:** a hand shape or movement with a meaning, like a pinch.
- **Rule-based:** deciding with simple rules you wrote, instead of a trained model.
- **Hysteresis:** using different limits for turning on and turning off, to stop flicker.
- **Jitter:** small, fast, random wobbles in a measurement.
- **Filter:** code that smooths noisy numbers.
- **One Euro filter:** a filter that smooths more when moving slowly and less when moving fast.
- **Dwell:** holding still on something to select it.

<details>
<summary>Answer key (for teachers)</summary>

**Section 4**

1. The tip must be at least 10% further from the wrist than the middle knuckle. With `1.0`, a slightly bent finger (tip barely past the knuckle) would count as up, so noise would make fingers flick between up and down.
2. While writing, fingers relax and drift, and one wobbly frame would lift the pen and break the letter in two. Being strict to start (so you don't draw by accident) and forgiving while drawing (so lines don't break) is hysteresis again.
3. Index knuckle (5) to pinky knuckle (17) is the palm's **width**. Wrist (0) to middle knuckle (9) is its **length**. Using the larger handles a hand turned side-on. `20` pixels is a floor, so a tiny far-away hand never makes the code divide by almost zero.
4. A hand that isn't pinching starts when the ratio drops below `0.30`. One that is pinching only stops when it rises above `0.47`. At `0.40`: if it was already pinching, it **stays pinching**; if it wasn't, it **doesn't start**. The gap between 0.30 and 0.47 is the "dead zone" that stops flicker.
5. `alpha` is how much of the new measurement is trusted. At 0.49, each update moves the cursor about halfway to the new reading, so jitter is smoothed. At 0.91, the cursor jumps almost all the way, so there's almost no lag. The filter changes its own behaviour depending on speed.
6. When a different hand takes over, when the hand hasn't been seen for over 0.25 s, or when it jumps more than 250 px. Otherwise the filter would smoothly "slide" the cursor across the screen from the old place, which looks and feels wrong.
7. When a button fires, its key is stored in `latched`. It can't fire again while `latched == target`. Pointing at a different target (or nothing) clears it, so you have to move away and come back.
8. A fingertip sitting on a button's edge wobbles in and out. Without the margin, the ring would keep restarting. With it, the button you're already on stays targeted until you move 9 px past its edge.

**Section 5**

1. The pinch flickers on and off when your fingers are nearly touching. Rotations stutter and buttons can fire by accident.
2. The cursor is very smooth when still but lags far behind fast movements, like dragging it through honey.
3. The cursor follows instantly but jitters even when your hand is still, making small buttons hard to hit.
4. At 2 seconds it feels slow and tiring. At 0.1 seconds buttons fire as you pass over them by accident. About a third of a second is a balance (AirLab first used 0.55 s, and students found it too slow), and testing with real students is the best way to choose.
</details>
