# Step 6 · Click on 3D

> **You'll build:** click any visible part of the model to select it, even after rotating, zooming or separating. Plus a **Cutaway** button that removes the front half of the outer layers so you can see, and click, what's inside.
> **Time:** about 90 minutes
> **Starts from:** your step 5 project
> **Reference in the finished app:** `airlab_scene.py` (`Scene.ray`, `Scene.pick`, and `cutaway` in `FRAGMENT`)

## 1. Learn the idea

When you click the screen, you click a flat 2D point. But the model is 3D. Which part did you mean? AirLab answers this with **ray casting**.

Imagine a laser beam starting at the camera and shooting through the exact pixel you clicked, deep into the scene. That beam is a **ray**. The first triangle the ray hits is the thing you clicked.

```
  camera ●───────────────●─────────●────────→
          click pixel   membrane  nucleus
                        (hit first = selected)
```

To build the ray, we run the camera's projection **backwards** (using the inverse matrix): we take the clicked pixel at the nearest depth and at the farthest depth, turn both back into 3D points, and draw the line through them.

Then, for every triangle, we ask: *does the ray pass through this triangle, and how far along?* A neat piece of maths called the **Möller–Trumbore test** answers both at once. It finds `t` (distance along the ray) and two numbers `u` and `v` that say where inside the triangle it hit. The hit counts only if `u ≥ 0`, `v ≥ 0` and `u + v ≤ 1`, meaning it's inside the triangle and not just on the same flat plane.

Parts move and turn, so instead of moving thousands of triangles to meet the ray, we move the **one ray** into the part's own space (with the inverse of the part's matrix). That's much cheaper.

**Cutaway** hides the front half of outer layers (the parts marked `shell`) in the fragment shader. Here's the important rule: **picking must match drawing**. If the front half is invisible, a click there must go straight through it to whatever is behind.

### Try it without a computer

**Laser through layers (groups of 3, 10 minutes).**

1. Stack three sheets of clear plastic (or tracing paper), each with a shape drawn on it at different positions. Hold them a few centimetres apart.
2. One student looks through a straw at a spot (that's the ray). Which shape do they see *first*? That's the selected part.
3. Now cut away the top half of the front sheet. Look through the straw at the cut area. What do you see now? Picking must ignore the part that's been cut away.

## 2. Design it in your own words

Write your answers before you open the agent.

1. Describe in words how to turn a clicked pixel into a ray: where does it start, and which way does it point?
2. If the ray hits three triangles, which one wins? Why?
3. Why is it cheaper to move the ray into each part's space than to move every triangle?
4. Cutaway hides the front half of shells. What should happen when you click where the hidden half would be?
5. Triangles never change. What could you compute once and reuse for every click?

**Turning it into a prompt.** Use your answers as the main part of your prompt. Tell the agent you're on step 6 and describe the behaviour, not the code. A good prompt for this step mentions:

- building a ray from a clicked pixel using the inverse camera matrix
- moving the ray into each part's own space with the inverse of the part's matrix
- testing all of a part's triangles at once with NumPy (the Möller–Trumbore test)
- keeping the nearest hit across all parts
- a Cutaway button: the shader discards the front half (local `z > 0`) of shell parts, and picking ignores hits there too
- caching each mesh's triangle data the first time it's picked
- "Explain the Möller–Trumbore test in plain words."

## 3. Build it with your coding agent

These are the files that should be new or changed compared with step 5:

| File | New or changed | What it does |
|---|---|---|
| `airlab_scene.py` | Changed | `ray()`, `pick()`, a triangle cache, and the `cutaway` switch in the fragment shader |
| `airlab_app.py` | Changed | A mouse click in the workspace calls `pick()` and selects the hit part; a Cutaway button |

**Run it.** You should see:

- clicking the nucleus selects it, whatever angle you've rotated to
- clicking empty space selects nothing
- with Cutaway on, you can see inside the cell and click the organelles
- with Cutaway off, clicks on the outside select the outer layer (membrane or wall)
- clicks still work with the parts separated

> **Stuck?** Compare with `pick()` in `airlab_scene.py`. It's dense, so ask your agent to rewrite your version with one comment per line until you understand each step.

## 4. Read and explain

Answer these in writing, using the finished app's code.

1. In `ray()`, the code un-projects the clicked point twice, with `z` of `-1` and `1`. What are these two points, and how is the direction made from them?
2. In `pick()`, `inv=np.linalg.inv(self.matrix(part))` is applied to the ray's origin and direction. Why the *inverse*?
3. Find the line `ok&=(u>=0)&(v>=0)&(u+v<=1)&(t>.001)`. Explain each of the four conditions in plain words.
4. Find `if part.shell and self.open:ok&=(o[2]+t*d[2]<=0.)`. Which shader line does it match? What would go wrong if you deleted it?
5. How does `pick()` decide which part wins when the ray hits several?
6. What is stored in `self.triangles`, and why is it keyed by `id(part.mesh)`?

## 5. Tinker

Change one thing at a time. **Predict** what will happen, write your prediction down, then test it. Change it back afterwards.

1. Delete the shell check from question 4 (comment it out). Turn Cutaway on and try to click the nucleus.
2. Change `t>.001` to `t>3`.
3. Change the shader's cutaway rule from `local_position.z>0.0` to `local_position.z>0.3`, but leave `pick()` alone. What mismatch do you notice when clicking?
4. Print how long `pick()` takes (use `time.perf_counter()`). Is it fast enough to run every frame?

## 6. Checkpoint ✓

- [ ] Clicking a visible part selects it, from any angle and zoom
- [ ] The nearest part wins when parts overlap
- [ ] Cutaway reveals the inside, and inside parts can be clicked
- [ ] Clicking a cut-away area never selects the invisible half
- [ ] Selection still works with parts separated
- [ ] I can explain what a ray is and how the nearest hit is chosen

**Next step:** every part gets its own label with a line pointing to it, and you'll attach notes that follow the parts.

## Words to know

- **Ray:** a line starting at a point and going on forever in one direction.
- **Ray casting:** finding what a ray hits first.
- **Inverse matrix:** the matrix that undoes another one.
- **Möller–Trumbore:** a fast test for whether a ray hits a triangle, and where.
- **Cutaway:** hiding part of a model so you can see inside it.
- **Cache:** saving a result so it doesn't need to be worked out again.

<details>
<summary>Answer key (for teachers)</summary>

**Section 4**

1. They're the 3D points where the clicked pixel meets the camera's **near** plane (`z = −1`) and **far** plane (`z = 1`). The ray starts at the near point and its direction is `far − near`, scaled to length 1.
2. The part's matrix moves the part from its own space into the world. The inverse does the opposite, so it brings the ray from the world into the part's own space. There, the triangles can be tested exactly as they're stored, without moving any of them.
3. `u ≥ 0` and `v ≥ 0`: the hit is on the inner side of two edges. `u + v ≤ 1`: it's on the inner side of the third edge. Together, the hit is inside the triangle. `t > .001`: the hit is in front of the ray's start, not behind it or touching it.
4. It matches `if(cutaway && local_position.z>0.0) discard;` in `FRAGMENT`. Both remove the front half (`z > 0`) of a shell. Without it, clicking where you see the nucleus would hit the invisible front of the membrane first and select the membrane.
5. It keeps `best`, the smallest `t` so far. Smaller `t` means closer to the camera, so the closest hit across all parts wins.
6. For each triangle: its first corner `v0` and two edge vectors `e1`, `e2`, ready for Möller–Trumbore. The mesh never changes, so this is done once. It's keyed by the mesh object, so models switched away from and back can reuse it.

**Section 5**

1. With Cutaway on, clicking the nucleus selects the membrane or wall instead, because the invisible front half still "catches" the ray.
2. Anything closer than 3 units to the camera can't be selected, so the front of a zoomed-in model stops responding.
3. Clicks near the cut edge select a shell you can't see there (or miss one you can). Drawing and picking must use the same rule.
4. About 5–10 milliseconds for the built-in models (the plant cell is slowest, with the most triangles), thanks to NumPy testing all triangles at once. A frame at 24 fps lasts about 42 ms, so it fits easily. The hand controls in step 10 also call it while you point.
</details>
