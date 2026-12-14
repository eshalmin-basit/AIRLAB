# AirLab: teacher guide

Students rebuild AirLab, a hand-controlled 3D science lab, from an empty folder in **12 steps**. For each step they learn the idea first. Then they describe what to build in their own words, build it with a coding agent (such as Claude Code), and explain the code it wrote.

- **Age:** about 14–18, with a little Python (variables, functions, lists)
- **Length:** 12 sessions of 60–90 minutes
- **Needs:** a laptop with a webcam, Python 3.12, a graphics driver with OpenGL 3.3, a coding agent, and decent light on the student's hands

> **Status:** this is the course outline. The per-step lessons (`LESSON.md`) and the code snapshot for each step have not been written yet. The finished app in the folder above is the reference for every step.

## Course map

| Step | Students build | Big idea | New files |
|---|---|---|---|
| 01 Hello window | A window that redraws itself, with text and buttons | An image is a grid of pixels; the **frame loop** and frame time (`dt`) | `airlab.py`, `airlab_app.py` (`text`, `rect`) |
| 02 Shapes from code | A sphere and a tube made of triangles | **Meshes**: vertices, normals and triangles | `airlab_models.py` (`Mesh`, `ellipsoid`, `tube`) |
| 03 Real 3D | The shapes drawn lit, in perspective, on the GPU | **Shaders**, perspective projection, lighting, the depth buffer | `airlab_scene.py` (`Renderer`, `VERTEX`, `FRAGMENT`) |
| 04 A model is parts | A plant cell with named, coloured organelles and a Structures list | Data models: a model is a **list of named parts** | `airlab_models.py` (`Part`, `Model`, `cell`) |
| 05 Rotate, zoom, separate | Drag to rotate, scroll to zoom, a Separate button | **Transformation matrices**; animating towards a target | `airlab_scene.py` (`Scene`, `rotation`, `translation`, `matrix`, `tick`) |
| 06 Click on 3D | Click a part to select it; Cutaway shows the inside | **Ray casting** and ray–triangle tests; the picking rule must match what's drawn | `airlab_scene.py` (`ray`, `pick`) |
| 07 Labels and notes | Every part labelled with a leader line; notes that follow a part; saving | **Projecting 3D to 2D**; laying out labels so they don't overlap; part-local coordinates; saving JSON | `airlab_app.py` (`draw_part_labels`, `draw_notes`), `airlab_scene.py` (`ink_point`, `save`, `load`) |
| 08 Webcam and hands | Live camera with 21 hand points drawn on each hand | Images in, landmarks out: **how a hand-tracking model works**; privacy | `airlab_tracking.py` (`Hands`, `ensure_model`) |
| 09 Reading gestures | Pointing, pinching and open palm detected, with a steady cursor | Turning landmarks into gestures; **smoothing noisy data**; point-and-hold timers | `airlab_tracking.py` (`OneEuro`), `airlab_controls.py` |
| 10 Hand controls | The full lab, controlled with your hands, including air writing | Mapping gestures to actions; **modes** so gestures don't clash; playtesting | `airlab_app.py` (`update`, `pen`, `finish_stroke`) |
| 11 Model library | Browse, download and open real 3D models from museums | APIs, safe downloads, file formats (glTF), **licences and credit** | `airlab_catalog.py`, `airlab_import.py`, `airlab_library_ui.py`, `airlab_offline.py`, `catalogue.json` |
| 12 Teach it live | Send the lab to Discord or Zoom, with an AI tutor | Virtual cameras; **a local AI tutor and checking what it says** | `airlab_presenter.py`, `airlab_tutor.py` |

Steps 1–7 make a complete 3D explorer you use with the mouse. Steps 8–10 swap the mouse for your hands. Steps 11–12 are the bonus.

## How every lesson runs

Every lesson follows the same six parts, so the learning stays ahead of the coding agent.

1. **Learn the idea** (15–20 min). Read and discuss the concept, then do an activity away from the computer (for example, step 5: rotate a book and describe each turn as numbers).
2. **Design it in your own words.** Students answer the design questions *before* using the agent. Their answers become their prompt.
3. **Build it with your coding agent.** The agent builds only this step. The New files column shows what should appear.
4. **Read and explain.** Students explain specific functions and lines. **Don't move on until they can.**
5. **Tinker.** Change one number, predict what happens, then test it.
6. **Checkpoint ✓.** Compare with the finished app if something is missing.

## Running AirLab while teaching

Set up the finished app once to show students where they're heading. See [the main README](../README.md#run-it). Use `--mouse` for steps 1–7 and `--preview-only` from step 8 onwards.

## Practical tips

- **Light:** hands are tracked best with even light in front of the student, not a window behind them.
- **Privacy:** hand tracking runs on the student's own computer. The video is never uploaded or saved. Say this in step 8; it's a good conversation about responsible AI.
- **Graphics:** if step 3 fails with an OpenGL error, update the graphics driver. School laptops may need IT's help.
- **Accuracy:** the built-in models are simplified teaching models, not scans (see [About the models](../README.md#about-the-models)). Students can check part descriptions against OpenStax in step 4.

## Assessment ideas

- The explain-back answers (part 4) are written evidence of understanding, one set per step.
- After step 6: "Draw how a click on the screen finds a part in 3D."
- After step 10: playtest someone else's lab and suggest one gesture change, with a reason.
- Final mini-project: add a new teaching model (for example, a neuron or an atom) in `airlab_models.py`, with named parts, descriptions and a challenge question. Students write the design first, then build and explain it.
