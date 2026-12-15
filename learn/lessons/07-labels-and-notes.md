# Step 7 · Labels and Notes

> **You'll build:** every part labelled automatically, with a line pointing to it, tidy columns that never overlap, and a **Labels** on/off button. Then **notes**: draw with the mouse on a selected part, and your drawing follows that part when you rotate or separate. Notes are saved to a file and loaded next time.
> **Time:** about 90 minutes (two sessions is fine)
> **Starts from:** your step 6 project
> **Reference in the finished app:** `airlab_scene.py` (`project`, `ink_point`, `add_note`, `undo_note`, `save`, `load`) and `airlab_app.py` (`label_anchor`, `draw_part_labels`, `draw_notes`)

## 1. Learn the idea

Step 6 went from screen to 3D. This step goes the other way: **from 3D to the screen**. To draw a label's pointer line, we need to know where a point on a part lands on the screen right now. That's **projection**, the same sum the vertex shader does, done in Python for just a few points.

### Labels that don't overlap

A science diagram puts labels in neat columns at the sides, with thin **leader lines** pointing to each part. AirLab does the same:

1. For each part, pick an **anchor**: a point on its surface for the line to touch.
2. Project the anchor to the screen.
3. Parts on the left half get a label in the left column; the rest go right.
4. Sort each column from top to bottom, then push labels down so none is closer than 21 pixels to the one above. If the last one falls off the bottom, push them back up from the bottom.

```
 anchor y:   300  305  310          after pushing down:  300  321  342
                ↘   ↘   ↘                                 [A]  [B]  [C]
```

Picking the anchor needs care. For a solid part, AirLab uses the point on its surface nearest its middle. For an outer layer (a shell), the middle is *inside*, so it picks a point on the rim of the cut instead.

### Notes that stick

If you save a note as screen pixels, it stays put when the model turns, and ends up pointing at nothing. So AirLab stores notes in the **part's own coordinates** (its **local space**), just like the triangles. Every frame, the note is projected with the part's current matrix, so it turns, zooms and separates with the part.

To turn a mouse position into a 3D point, we shoot a ray (step 6) and stop where it crosses a flat, invisible sheet facing the camera, just in front of the selected part. Then we convert that point into the part's local space.

### Try it without a computer

**Sticky-note anatomy (pairs, 10 minutes).**

1. Draw a cell on a sheet of paper and stick a sticky note on the nucleus with an arrow drawn on it.
2. Rotate the paper. Does the note still point at the nucleus? (Yes, because it's stuck to the *paper*, not to the table.) That's local space.
3. Now draw a label on the *table* next to the paper and rotate the paper again. The label now points at the wrong thing. That's what happens if you save notes as screen pixels.

## 2. Design it in your own words

Write your answers before you open the agent.

1. Where should each label's line touch its part? What's different about a hollow outer layer?
2. Describe your rule for stopping labels from overlapping in a column.
3. What should happen to labels during a challenge? Why?
4. When should labels be skipped (for example, a part behind the camera or off the screen)?
5. Why must notes be stored in the part's coordinates, not screen pixels?
6. What should be saved in the notes file, and what should happen if the file is damaged?

**Turning it into a prompt.** Use your answers as the main part of your prompt. Tell the agent you're on step 7 and describe the behaviour, not the code. A good prompt for this step mentions:

- a `project(points, part)` function that turns part-local 3D points into screen pixels
- automatic labels for every part: an anchor on each part's surface, two columns, labels pushed apart by a fixed gap, leader lines, the selected part highlighted
- labels hidden during an unanswered challenge, and a Labels on/off button
- a Write mode: dragging on the selected part draws a note, stored in that part's own coordinates
- a Pin label button, an Undo button, and saving/loading notes as JSON, with checks on what's loaded
- "Explain how a note follows its part when the model moves."

## 3. Build it with your coding agent

These are the files that should be new or changed compared with step 6:

| File | New or changed | What it does |
|---|---|---|
| `airlab_scene.py` | Changed | `project`, `ink_point`, `add_note`, `undo_note`, `save`, `load` |
| `airlab_app.py` | Changed | `label_anchor`, `draw_part_labels`, `draw_notes`, Write/Pin label/Undo/Save/Labels buttons, mouse drawing |
| `airlab.py` | Changed | Loads notes at the start, saves them on exit, adds a `--notes` option |

**Run it.** You should see:

- a name tag with a pointer line for every part, in two neat columns
- labels following the parts as you rotate and separate
- the Labels button hiding and showing them
- choosing Write and dragging draws a mint-green line on the selected part
- your drawing staying attached to its part when you rotate or press Separate
- notes still there after you close and reopen the app

> **Stuck?** `draw_part_labels` in the finished `airlab_app.py` is about 50 lines. Build it in stages: first just dots at the anchors, then the columns, then the pushing apart.

## 4. Read and explain

Answer these in writing, using the finished app's code.

1. In `project()`, a point is turned into screen pixels with `(ndc[:,0]+1)*W/2` and `(1-ndc[:,1])*H/2`. What screen point does `ndc = (0, 0)` give? Why is there a `1 −` in the y formula?
2. In `label_anchor`, solid parts use the triangle centre nearest the part's average position. Why not just the average position itself? (Hint: think about the ribosomes, scattered all over the cell.)
3. In `draw_part_labels`, `top=208`, `bottom=556` and `gap=21`. How many labels fit in one column? How many in total? What happens to a model with more parts than that?
4. Three labels in the left column have anchors at y = 300, 305 and 310. Using the "push down" loop, where are the labels placed?
5. Why does `draw_part_labels` return early when `self.challenge and not self.completed`?
6. In `ink_point`, after finding the 3D point on the plane, the code multiplies by `np.linalg.inv(self.matrix(part))`. What does that do, and why does it make the note follow the part?
7. `save()` writes to a `.tmp` file first and then calls `replace`. Why not write the real file directly?
8. `load()` rejects notes with more than 1800 points or any number bigger than 30. Why check a file that your own program wrote?

## 5. Tinker

Change one thing at a time. **Predict** what will happen, write your prediction down, then test it. Change it back afterwards.

1. Change `gap=21` to `gap=8`.
2. In `label_anchor`, change the shell angles `(100,130,60,155,30)` to all `100`s. Look at the plant cell's wall, membrane and cytoplasm labels.
3. Make `ink_point` return the world point without converting it into part space. Draw a note, then rotate.
4. Open your notes JSON file in a text editor and break it (delete a bracket). Start the app. What happens? Why is that better than silently starting with no notes?

## 6. Checkpoint ✓

- [ ] Every part has a label with a line touching its surface
- [ ] Labels never overlap and stay inside the workspace
- [ ] The selected part's label is highlighted
- [ ] Labels hide during a challenge and with the Labels button
- [ ] Notes drawn on a part follow it when rotating and separating
- [ ] Notes are saved, reloaded, and a damaged file gives a clear error
- [ ] I can explain local space versus screen space

**Next step:** the webcam joins in, and an AI model finds the 21 points of each of your hands.

## Words to know

- **Projection:** turning a 3D point into a 2D screen point.
- **NDC (normalised device coordinates):** screen positions from −1 to 1, before converting to pixels.
- **Anchor:** the point on a part that a label's line touches.
- **Leader line:** a thin line from a label to the thing it names.
- **Local space:** coordinates measured from a part's own centre, which move with the part.
- **JSON:** a simple text format for saving data.
- **Atomic save:** writing a new file fully, then swapping it in, so a crash can't leave a half-written file.

<details>
<summary>Answer key (for teachers)</summary>

**Section 4**

1. `x = (0 + 1) × 1280 / 2 = 640` and `y = (1 − 0) × 720 / 2 = 360`, the centre of the picture. In NDC, `y = +1` is the **top**, but screen pixels count downwards from the top, so the `1 −` flips it.
2. The ribosomes' average position is in the empty middle of the cell, touching no ribosome at all. The nearest triangle centre is always on a real piece of the part, so the line touches something visible. (Triangle centres beat vertices, because a long tube has vertices only at its ends.)
3. `(556 − 208) // 21 + 1 = 16 + 1 = 17` per column, so **34** in total. With more parts, the selected part is kept first, then the largest parts, and the rest go unlabelled. All of them are still listed in the Structures list.
4. 300 stays. 305 is pushed to `300 + 21 = 321`. 310 is pushed to `321 + 21 = 342`. So: **300, 321, 342**.
5. In a challenge you have to *find* a structure. Labels would give the answer away. They come back once you answer correctly.
6. It converts the point from world space into the part's **local** space, the opposite of the part's matrix. The note is stored relative to the part, so when the part's matrix changes (rotate, zoom, separate), projecting it again moves the note with the part.
7. If the app crashes or the power goes off halfway through writing, the real file would be half-written and all notes lost. Writing a temporary file and swapping it in is all-or-nothing.
8. A file can be edited by hand, copied from someone else, or damaged on disk. Checking sizes and values stops a bad file from crashing the app or freezing it with millions of points. Never fully trust data from outside your program, even your own files.

**Section 5**

1. Labels can be squeezed closer together, so they overlap and become unreadable.
2. All three shell anchors land near the same spot at the top, so their leader lines bunch together. The different angles fan them out around the rim.
3. The note stays fixed in space while the model turns underneath it, pointing at the wrong place.
4. The app stops with a clear message saying the notes file can't be loaded. Silently starting empty and then auto-saving would **overwrite** and destroy the student's real notes.
</details>
