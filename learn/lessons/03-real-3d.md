# Step 3 · Real 3D

> **You'll build:** your meshes drawn as solid, lit 3D shapes in perspective by the graphics card (GPU), on top of your dotted background.
> **Time:** about 90 minutes
> **Starts from:** your step 2 project
> **Reference in the finished app:** `airlab_scene.py` (`VERTEX`, `FRAGMENT`, `Renderer`, and the `projection` and `view` set up in `Scene.__init__`)

## 1. Learn the idea

Your wireframe from step 2 looked flat. Three things make a picture look truly 3D:

1. **Perspective.** Things further away look smaller. A **camera** sits at a point in space and looks at the scene. A **projection** squashes the 3D world onto your flat 2D screen, the way a photo does.
2. **Lighting.** A surface facing the light is bright, and a surface turned away is dark. This is where the **normals** from step 2 come in: we compare each normal with the direction of the light.
3. **Hiding what's behind.** Near surfaces must cover far ones. The GPU keeps a **depth buffer**: for every pixel, it remembers how far away the nearest thing drawn there is. A new triangle only draws a pixel if it's nearer.

Doing this for hundreds of thousands of triangles, 24 times a second, is a lot of maths. Your CPU would be too slow, so we hand the work to the **GPU**, a chip built to do the same small sum on millions of pixels at once.

We talk to the GPU with two tiny programs called **shaders**, written in a language called GLSL:

```
vertex shader     runs once per vertex   → where does this corner land on screen?
fragment shader   runs once per pixel    → what colour is this pixel?
```

Each part's position comes from multiplying by three **matrices** (grids of numbers that move, turn and squash points): `projection × view × model`. You'll explore matrices properly in step 5.

AirLab draws into a hidden picture on the GPU, copies it back into a NumPy array, and blends it over the background from step 1. So your buttons and text keep working.

### Try it without a computer

**Torch and ball (whole class, 10 minutes).**

1. In a dim room, shine a torch at a ball from one side. Which part is brightest? Which part is darkest?
2. Hold a pencil sticking straight out of the ball's surface. That's a normal. When the pencil points at the torch, the surface is bright. When it's sideways, it's dim.
3. Now hold a book in front of half the ball. You can't see the hidden half. How would a computer decide which one to show at each spot? (Distance: that's the depth buffer.)

## 2. Design it in your own words

Write your answers before you open the agent.

1. Where should the camera be, and which way should it look? How wide should its view be?
2. Describe in words how bright a surface should be when it faces the light, when it's side-on, and when it faces away. Should it ever be completely black?
3. Why do we need a depth buffer? What would go wrong without it?
4. The GPU draws into a hidden picture. How will you combine that picture with your background, so the background shows where there's no model?
5. Rendering at a smaller size and stretching the result is faster. What's the trade-off?

**Turning it into a prompt.** Use your answers as the main part of your prompt. Tell the agent you're on step 3 and describe the behaviour, not the code. A good prompt for this step mentions:

- using `moderngl` with an off-screen (standalone) OpenGL 3.3 context
- a vertex shader using projection, view and model matrices, and a fragment shader with diffuse light, a little ambient light, a shiny highlight and a soft rim
- the depth test turned on
- each mesh uploaded to the GPU once and reused
- reading the picture back and blending it over the existing background using its alpha
- a render scale option (for example half size) for speed
- a clear error message if OpenGL 3.3 isn't available
- "Explain what each shader line does."

## 3. Build it with your coding agent

Install the GPU library first:

```bash
.venv\Scripts\python -m pip install moderngl glcontext
```

These are the files that should be new or changed compared with step 2:

| File | New or changed | What it does |
|---|---|---|
| `airlab_scene.py` | **New** | Camera `projection` and `view`, the two shaders, and a `Renderer` that uploads meshes and draws them |
| `airlab_app.py` | Changed | Calls the renderer each frame instead of drawing the wireframe |
| `airlab.py` | Changed | Creates the renderer once and closes it when the program ends |

**Run it.** You should see:

- solid shapes, lit from the upper left, with a shiny highlight
- nearer shapes correctly covering farther ones
- the dotted background and buttons still visible around them
- the name of your graphics card printed in the terminal

> **Stuck?** If you get an OpenGL error, update your graphics driver first. Otherwise compare with `airlab_scene.py`: the shaders and `Renderer` are near the bottom.

## 4. Read and explain

Answer these in writing, using the finished app's code.

1. AirLab uses `Renderer(.5)` in light mode. What size picture does the GPU draw? How many times fewer pixels is that than 1280 × 720?
2. In `VERTEX`, find `gl_Position=projection*view*world`. In your own words, what does each of the three matrices do?
3. In `FRAGMENT`, colour is `color*(.32+.68*diffuse)` plus extra terms. How bright (as a fraction) is a surface facing the light directly? One that is side-on to it?
4. What does `if(dot(N,V)<0.)N=-N;` do? When would you see the *inside* of a surface in AirLab? (Hint: tubes have open ends, and cutaway opens shells.)
5. In `Renderer.render`, why is the picture flipped with `[::-1]` after reading it back from the GPU?
6. `self.meshes` is keyed by `id(part.mesh)`. Why upload each mesh once instead of every frame?
7. In `Scene.__init__`, the view is `translation((0,0,-6.2))` and the field of view is 42°. Where is the camera, and roughly how far is it from the model?

## 5. Tinker

Change one thing at a time. **Predict** what will happen, write your prediction down, then test it. Change it back afterwards.

1. In `FRAGMENT`, change `.32+.68*diffuse` to `.0+1.*diffuse`.
2. Change the light direction `vec3(-.5,1.,1.4)` to `vec3(.5,-1.,1.4)`.
3. Change the shininess `42.` to `4.`.
4. In `Renderer.render`, change `c.enable_only(self.gl.DEPTH_TEST)` to `c.enable_only(0)`. Look closely where shapes overlap.
5. Change the field of view `42` to `90`.

## 6. Checkpoint ✓

- [ ] Shapes look solid and lit, not flat
- [ ] Near shapes hide far ones correctly
- [ ] The background and buttons still show around the 3D shapes
- [ ] Each mesh is uploaded to the GPU only once
- [ ] I can explain what the vertex shader and fragment shader each do

**Next step:** you'll turn the shapes into a real plant cell, made of named, coloured parts.

## Words to know

- **GPU:** the graphics chip, built to do millions of small sums at once.
- **Shader:** a small program that runs on the GPU.
- **Vertex shader:** works out where each corner lands on the screen.
- **Fragment shader:** works out the colour of each pixel.
- **Projection:** turning 3D positions into a flat 2D picture, with perspective.
- **Depth buffer:** remembers how far away the nearest thing is at each pixel.
- **Diffuse light:** soft light that depends on how much a surface faces the light.
- **Alpha:** how see-through a pixel is, from 0 (invisible) to 1 (solid).

<details>
<summary>Answer key (for teachers)</summary>

**Section 4**

1. `640 × 360`. That's half the width and half the height, so **4 times** fewer pixels (230,400 instead of 921,600). The result is stretched back to 1280 × 720 with `cv2.resize`.
2. **Model** (`world`) places and turns this one part in the scene. **View** moves the world so it's seen from the camera. **Projection** adds perspective and flattens it onto the screen.
3. Facing the light: `diffuse = 1`, so `.32 + .68 = 1.0` (full brightness). Side-on: `diffuse = 0`, so `.32` (about a third). The `.32` is **ambient light**, so no surface is ever pitch black.
4. If the normal points away from the camera, it's flipped to face the camera. You see inside surfaces when looking into an open tube end, or into a shell after **Cutaway** removes its front half. Without the flip, those insides would be lit wrongly and look black.
5. OpenGL counts rows from the **bottom** of the picture. NumPy and OpenCV count from the **top**. `[::-1]` reverses the rows so the picture is the right way up.
6. Sending vertex data to the GPU is slow, and the shapes don't change. Uploading once and keeping a buffer (VAO) means each frame only sends a few matrix numbers per part.
7. The camera is at `z = +6.2` looking towards the origin (moving the world by −6.2 is the same as moving the camera back by +6.2). The model is about 6.2 units away.

**Section 5**

1. The dark sides become completely black and the model looks harsher. You lose the ambient fill light.
2. The light now comes from the lower right, so the bright and dark sides swap.
3. The shiny spot becomes big and blurry instead of small and sharp, so it looks like plastic instead of glossy.
4. Parts drawn later paint over parts in front of them, so the inside of the cell shows through the wrong surfaces. Draw order decides what you see, instead of distance.
5. The view becomes very wide, like a fisheye lens: the model looks smaller and its edges more stretched.
</details>
