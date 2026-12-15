# Step 2 · Shapes from Code

> **You'll build:** a sphere, a squashed "boxy" sphere and a bendy tube, all made of triangles by your own code, shown as a flat wireframe in your window.
> **Time:** about 60–90 minutes
> **Starts from:** your step 1 project
> **Reference in the finished app:** `airlab_models.py` (`Mesh`, `ellipsoid`, `tube`, `shifted`, `combine`, `ring`)

## 1. Learn the idea

Every 3D object you've ever seen in a game is a hollow shell made of **triangles**. Triangles are the building block because three points always lie flat, so a triangle can never be bent or twisted. Lots of small flat triangles together can look like a smooth curve.

A 3D shape stored this way is called a **mesh**. A mesh has two lists:

- **Vertices:** the corner points. Each one has a position `x, y, z`. AirLab also stores a **normal** for each vertex: an arrow pointing straight out of the surface. Next step, normals decide how bright the surface is.
- **Indices:** which three vertices make each triangle, as numbers. Triangle `(0, 5, 1)` joins vertex 0, vertex 5 and vertex 1.

```
 vertices                      indices (3 per triangle)
 0: ( 0.0, 1.0, 0.0)           0, 5, 1
 1: ( 0.3, 0.9, 0.0)           1, 5, 6
 ...                           ...
```

How do we make a sphere? Think of a globe. Lines of **latitude** go round it (rings) and lines of **longitude** go from pole to pole (sides). Where they cross, we put a vertex. Each little square between the lines becomes **two triangles**.

A **tube** (for blood vessels, airways and the ER) works like a sausage: we walk along a path and put a small circle of vertices around each point, then join neighbouring circles with triangles.

AirLab builds every one of its built-in models from just these shapes. None of them comes from a downloaded file.

### Try it without a computer

**Paper globe (pairs, 15 minutes).**

1. Take an orange or a ball. Draw 4 rings (latitude) and 6 lines from top to bottom (longitude) with a marker.
2. Count the crossing points. That's your vertex count.
3. Each little patch between lines is a "square". Split each one into two triangles with a diagonal line. Count the triangles.
4. Now press the orange slightly flat. Did the number of points or triangles change? (No! Only the positions moved. That's how one function can make a sphere, an egg or a pebble.)

## 2. Design it in your own words

Write your answers before you open the agent.

1. What two lists does a mesh need? What will you store for each vertex?
2. Describe in words how to place the vertices of a sphere using rings and sides.
3. One square on your grid has four corners: top-left, top-right, bottom-left, bottom-right. Which two triangles cover it?
4. How could you stretch a sphere into an egg shape, or flatten it into a disc, using one "scale" number per direction?
5. A tube follows a path of points. At each point, which way should the circle of vertices face?
6. How will you *see* the mesh in this step, before you have real 3D? (Hint: draw the triangle edges using only `x` and `y`.)

**Turning it into a prompt.** Use your answers as the main part of your prompt. Tell the agent you're on step 2 and describe the behaviour, not the code. A good prompt for this step mentions:

- a `Mesh` holding vertices (position + normal) and triangle indices, as NumPy arrays
- an `ellipsoid(scale, exponent, rings, sides)` function, where `exponent` makes it rounder or boxier
- a `tube(path, radius, sides)` function
- helpers to move a mesh (`shifted`) and join meshes into one (`combine`)
- a temporary flat wireframe preview: draw each triangle's edges using `x` and `y`, scaled to fit the window
- "Explain each new function in two or three sentences."

## 3. Build it with your coding agent

These are the files that should be new or changed compared with step 1:

| File | New or changed | What it does |
|---|---|---|
| `airlab_models.py` | **New** | `Mesh`, `ellipsoid`, `tube`, `shifted`, `combine`, `ring` |
| `airlab_app.py` | Changed | Draws a flat wireframe of a few meshes (temporary, replaced in step 3) |

**Run it.** You should see:

- a round wireframe made of rings and sides
- a squashed, boxy version next to it (try an exponent below 1)
- a curvy tube following a path
- buttons from step 1 still working

> **Stuck?** Compare with `airlab_models.py` in the main AirLab folder. The first 80 lines contain everything this step needs. Ask your agent: "Walk me through how `ellipsoid` builds its index list."

## 4. Read and explain

Answer these in writing, using the finished app's code.

1. `ellipsoid()` uses `rings=22, sides=40` by default. How many vertices does it make? How many triangles? (Hint: look at the sizes of `phi` and `theta`, and the two loops.)
2. Each row of `Mesh.vertices` holds 6 numbers. What are they?
3. In the index loop, `a=j*(sides+1)+i` and `b=a+sides+1`. Sketch the square made by `a`, `a+1`, `b` and `b+1`. Which two triangles does the code make from it?
4. Why does each ring have `sides+1` vertices instead of `sides`? (Hint: where do `theta = 0` and `theta = 2π` end up?)
5. In `combine()`, why does it add `n` to each mesh's indices before joining them?
6. In `cell()`, the plant cell wall uses `ellipsoid((1.58,1.2,.83),.34)`. What does an exponent of `.34` do to the shape compared with `1`? Why might that suit a plant cell?
7. The heart's aorta is `tube([...6 points...], .14, 20)`. How many vertices and triangles does that tube have?

## 5. Tinker

Change one thing at a time. **Predict** what will happen, write your prediction down, then test it. Change it back afterwards.

1. Call `ellipsoid(rings=4, sides=6)`. How does it look? Count the triangles.
2. Try `exponent=2` instead of `1`. Then try `0.2`.
3. Make a tube with `sides=3`. What shape is its cross-section?
4. In `ellipsoid`, swap the order of one triangle's indices, for example `(a,b,a+1)` to `(a,a+1,b)`. Does the wireframe look different? (Keep this in mind for step 3.)

## 6. Checkpoint ✓

- [ ] `ellipsoid` makes a sphere, an egg and a boxy shape from one function
- [ ] `tube` follows a curved path
- [ ] `combine` joins several meshes into one, and the indices still line up
- [ ] I can see the triangles in my wireframe preview
- [ ] I can work out vertex and triangle counts from `rings` and `sides`

**Next step:** the GPU draws your meshes as solid, lit 3D shapes in perspective.

## Words to know

- **Mesh:** a 3D shape made of triangles.
- **Vertex (plural vertices):** a corner point of a triangle.
- **Index / indices:** numbers saying which vertices make each triangle.
- **Normal:** an arrow pointing straight out of a surface. It's used for lighting.
- **Wireframe:** a drawing that shows only the edges of the triangles.
- **Superellipsoid:** a sphere whose roundness can be changed by an exponent, from pointy to boxy.

<details>
<summary>Answer key (for teachers)</summary>

**Section 4**

1. `phi` has `rings+1 = 23` values and `theta` has `sides+1 = 41`, so there are `23 × 41 = 943` vertices. The loops run `22 × 40 = 880` squares, with 2 triangles each, so there are **1,760 triangles** (5,280 indices).
2. Position `x, y, z` and normal `nx, ny, nz`.
3. The triangles are `(a, b, a+1)` and `(a+1, b, b+1)`. `a` and `a+1` sit next to each other on one ring, and `b` and `b+1` sit directly below them on the next ring.
4. The first and last vertex of each ring are in the same place (the seam where the globe's longitude wraps round). Keeping both makes the index maths simple: every square uses `i` and `i+1` with no special case for wrapping back to 0.
5. Each mesh numbers its vertices from 0. After joining, the second mesh's vertices come *after* the first mesh's `n` vertices. So its triangle `(0, 1, 2)` must become `(n, n+1, n+2)`, or it would point at the wrong corners.
6. An exponent below 1 pushes points towards the corners, so it looks like a rounded box. Plant cells have a stiff cell wall and look boxy under a microscope, while animal cells (exponent 1) are rounder.
7. The path has 6 points with 20 vertices round each, so `6 × 20 = 120` vertices. There are 5 gaps between circles, each with 20 squares × 2 triangles, so `5 × 20 × 2 = 200` triangles.

**Section 5**

1. You get a chunky diamond-like shape. There are `4 × 6 × 2 = 48` triangles.
2. With `2` it becomes pointy, like a star or diamond with pinched edges. With `0.2` it's almost a box with rounded edges.
3. A triangle: the tube becomes a triangular prism.
4. The wireframe looks identical, because the same three edges are drawn. But the **winding order** (clockwise or anticlockwise) is different. GPUs can use winding to tell the front of a triangle from the back, and AirLab's shader also checks normals. Bring this up again in step 3.
</details>
