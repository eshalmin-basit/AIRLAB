# AirLab 0.3 · Offline model library and rotation

A Python science explorer with a scrollable online model catalogue, gesture controls and model-attached notes. Starts in the library; the model workspace stays inside the same Discord video feed.

## Download everything before a lesson

1. Install the requirements as below. Put your personal Sketchfab token in a file named `sketchfab_token.txt` in the AirLab folder (git ignores it), or set the `SKETCHFAB_API_TOKEN` environment variable. Never paste the token into `airlab.py`.
2. From the AirLab folder, prepare all known models once:

   ```powershell
   .\.venv\Scripts\python airlab.py --download-all
   ```

   On macOS/Linux, use `.venv/bin/python airlab.py --download-all`.
3. Wait for **All models ready**. If some fail, `model_cache/download_report.json` lists each model and reason. Correct access/connection issues and rerun the same command; intact files are reused. Unsupported or unavailable models remain failed, not falsely ready.
4. Start normally with `.\.venv\Scripts\python airlab.py`, then choose **Show ready offline** in the library. Use the same `--cache` folder for preparation and normal launch if you customize it.

You can also choose **Download all** in the library. Progress stays in the same video feed; **Stop downloads** stops after the current model. Browse while preparation runs. Loading another external model waits for the download job; built-in models remain usable.

**Scope:** all 119 starter catalogue entries plus models from online searches you have opened in this version. This does not crawl the entire provider library. New search results are remembered under their selected subject/topic and join the next download run. This ZIP already includes five verified public-download models (one NIH cell and four Smithsonian fossils), alongside the four built-in teaching models: **9 models ready offline**. The remaining 110 Sketchfab entries must download on your computer with your own account. See `THIRD_PARTY_MODELS.md` for included asset credits and licenses.

Each external model is actually imported and checked for usable triangle geometry before **READY OFFLINE / 3D** appears. Receipts verify the scene and its local glTF buffers/textures. Prepared models are retained permanently, outside the disposable 512 MB cache limit. They can consume substantial disk space; remove their folders manually only when you no longer need them. A download report is written after each model, and the command exits with code 2 if preparation is incomplete (0 only when all succeeded).

Downloads and validation run one model at a time. Only the active external model is kept in the 3D workspace. This avoids loading the whole library into memory. Optional thumbnails are attempted, but a missing thumbnail does not invalidate a usable model. Missing credentials and provider access/rate limits are reported without repeated requests to the blocked provider during that run.

**Rotation:** in Explore mode, 🤏 pinch and move horizontally for full 360° turning, vertically to tilt; mouse dragging works in mouse mode. Choose **Auto rotate** (or **A** in a local window) for a slow continuous turn. It pauses while hands are visible or while writing, and stops on a new model or mouse interaction. Rotation works on imported geometry even when it has just one mesh. It does not require an animation embedded by the creator.

The offline preparation command needs neither a webcam nor a virtual-camera driver. Normal gesture mode still requires its hand-recognition file; the first camera launch downloads that file if absent, so run AirLab once with internet before an offline lesson. A physical webcam and Discord driver still need setup on your computer.

## Subject → topic → model

Choose a subject on the left, a topic across the top, then scroll the model list. Select a card to inspect its author/license and choose **Load selected model**.

| Main label | Topics |
|---|---|
| Plants | Plant cells, leaves, flowers, roots |
| Human Body | Cells, organs, heart, lungs, brain, bones and skeleton |
| Animals | Animal cells, animal anatomy, insects, marine life |
| Environment | Water cycle, volcanoes, ecosystems, rocks and fossils |
| Chemistry | Atoms, protons/electrons, molecules, crystals |
| Physics & Space | Solar system, spacecraft, electricity, mechanics |

The starter index contains **119 catalogue entries**: four bundled AirLab models, 110 Sketchfab listings, one direct NIH entry and four Smithsonian listings. This is an index of real source records, not 119 bundled or individually science-reviewed models. Topics without starter entries show an honest empty state with Search online. Search fetches additional results in pages. Search results can be imperfect even after basic relevance filtering.

Use the mouse wheel, **Scroll up/down** controls, or **pinch and drag vertically in the list**. Point-and-hold selects a card/control. The same pinch rotates only after you enter the model workspace. Press **B** or choose Browse models to return. In a local preview, press **/**, type a query and Enter to search; in Discord-only mode, the topic buttons provide ready-made queries without typing.

### Model sources and loading

- **Sketchfab:** public catalogue search and pagination. Downloads need your own authenticated Sketchfab account token. The browser labels these entries **ACCOUNT FOR DOWNLOAD**, rather than pretending they load anonymously.
- **Smithsonian:** live searches of its public Open Access 3D API, with direct downloads. The provider button switches between Sketchfab and Smithsonian. Fossil/museum models are often surface scans.
- **NIH 3D:** this release includes a verified direct-download entry for Animal Cell, 3DPX-015797. It does **not** implement a general live NIH search adapter. Additional reviewed NIH records can be added to `catalogue.json`.
- **Local files:** GLB or glTF files may be opened with `--import-model`. This provides a route for a model you downloaded through a provider's website.

Downloaded assets are cached and can be reopened offline without a fresh token. Cached search results are explicitly labelled when the provider cannot be reached. Model downloads/imports run in one background worker; switching topics prevents an older request from replacing your current selection. Thumbnails use a small, separate worker pool.

### Sketchfab account setup

For this personal prototype, set your own account token in the terminal that launches AirLab. Do not place it in `catalogue.json` or send it in chat. The code also accepts `SKETCHFAB_OAUTH_TOKEN` for an OAuth access token.

PowerShell:

```powershell
$env:SKETCHFAB_API_TOKEN="YOUR_OWN_TOKEN"
.venv\Scripts\python airlab.py
```

macOS / Linux:

```bash
export SKETCHFAB_API_TOKEN="YOUR_OWN_TOKEN"
.venv/bin/python airlab.py
```

A packaged multi-user service would need a proper per-user OAuth login flow; this release does not include one. Credentials are not saved in the catalogue, model receipts or notes, and are sent only to Sketchfab's API. The authenticated Sketchfab download route is implemented from its API contract but has not been tested with a live user account here.

### What an imported asset can do

Rotation, zoom, source-mesh selection and attached notes work with supported static GLB/glTF scenes. Node transforms and names are retained. Material/vertex colors are retained, and texture colors are sampled onto vertices. Full PBR shading, texture-detail fidelity, animation playback, skinned characters and arbitrary volumetric slicing are not implemented.

**A surface model cannot supply internal structures it does not contain.** Separation works only when the source supplies multiple meshes. Names such as `mesh_001` are shown as source mesh names, not invented scientific labels. Imported cutaway is disabled; the four authored AirLab teaching models retain prepared cutaways and semantic part names. The NIH animal cell tested here is one combined mesh with 84,862 triangles, so its organelles cannot be selected separately. A real Smithsonian fossil scan with 149,999 triangles also loaded successfully.

Water-cycle animations currently load in a static pose when supported; a moving simulation is a separate capability. Atom/particle models should be treated as diagrams, not literal photographs or scale reconstructions. Educators should choose models appropriate to the lesson and verify the explanations.

Author, source and license remain in catalogue cards and downloaded receipts; author/license also appear in the model inspector. Noncommercial and ShareAlike conditions still apply to assets carrying those licenses. Five original public-download model files are included with their credits and source licenses in `THIRD_PARTY_MODELS.md`; Sketchfab model files are not included.

### Resource limits

This build accepts up to 60 MB per download, 180 MB per expanded archive, 300,000 triangles and 180 source mesh nodes per model. It keeps one imported model resident at a time, releasing old GPU buffers while retaining notes for other models. Unpinned model folders are pruned to a 512 MB budget; explicitly prepared offline models are exempt. Thumbnail/search caches are separate. Oversized or unsupported files fail with a clear message instead of freezing the video with a large import. Cached assets and source formats may still change or become unavailable upstream.


## Start

Extract the ZIP and open a terminal **inside the AirLab folder**. Use Python 3.12 and a graphics driver supporting OpenGL 3.3. Create a separate environment so AirLab's dependency versions do not affect Gesture Studio.

```bash
python -m venv .venv
```

Windows:

```powershell
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python airlab.py
```

macOS / Linux:

```bash
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python airlab.py
```

The default sends AirLab to a virtual camera **without opening a separate video window**, matching Gesture Studio's Discord workflow. Use the same working virtual-camera setup, then select that camera in Discord. Keep the terminal running; Ctrl+C stops AirLab and saves completed notes. Stop Gesture Studio before starting AirLab so they do not compete for the webcam or virtual camera.

The output is the science workspace, with the gesture cursor and controls. It does not include the student's webcam picture. Hand tracking processes the webcam locally. First camera use downloads Google's approximately 8.4 MB gesture model; later runs reuse a validated copy. No microphone, video recording, or cloud recognition is used.

In the commands below, use your environment's Python executable as above.

| Use | Command |
|---|---|
| Discord, no separate window | `python airlab.py` |
| Classroom webcam window, no virtual camera | `python airlab.py --preview-only` |
| Explore without a webcam | `python airlab.py --mouse` |
| Discord plus a local control window | `python airlab.py --preview` |
| Choose another webcam | `python airlab.py --camera 1` |
| Start on the heart | `python airlab.py --model heart` |
| More rendering detail | `python airlab.py --performance balanced` |
| Separate notes for one student | `python airlab.py --notes student_01.json` |

Mouse mode needs no hand-model download. Drag to rotate, scroll to zoom, click parts or controls, and drag to write after choosing Write. Camera-based tracking and mouse controls are alternatives; use `--mouse` for reliable mouse-only input.

## Gesture guide

| Gesture / action | Result |
|---|---|
| ☝️ Point at a button and hold briefly | Choose a model or tool; progress appears around the cursor |
| 🤏 Pinch while over a button | Select it immediately |
| ☝️ Point at a visible structure and hold | Select the nearest visible 3D part |
| 🤏 Pinch, then move your hand in the central workspace | Rotate the model in Explore mode |
| 🤏 ↔️ 🤏 Two pinches, spread / bring together | Enlarge / shrink in Explore mode |
| 🖐️ ↔️ 🖐️ Two open hands, spread / bring together | Separate / reassemble parts in Explore mode |
| Select **Cutaway** | Remove the front half of the outer layers to reveal the inside |
| Select a part, then **Write**, then ☝️ index finger only | Draw an attached label or handwritten note |
| Lower the writing hand for about 0.3 seconds | Finish that stroke |
| Select **Pin label** | Attach the selected part's built-in name |
| Select **Undo note** | Remove the most recent note action on this model |
| Select **Reset view** | Restore the model's starting pose, preserving notes |

Start with both hands comfortably inside the camera view before zooming or separating. Use one hand when selecting controls. A button held continuously fires once; move away before selecting it again. The central drawing workspace is bounded by the side panels and toolbar.

### A first lesson

1. Choose **Plant cell**. The model starts in cutaway view.
2. Point at the nucleus, or select it from the Structures list.
3. Pinch-drag to inspect its shape. Use two pinches to enlarge it.
4. Choose **Write** and write a short observation in the central area.
5. Lower your hand to finish. Choose **Explore**, rotate, then Separate: the handwriting travels with the nucleus.
6. Choose **Try a challenge** and point at the structure matching the question.

Write mode locks manipulation so a writing gesture cannot also rotate the model. Handwriting stays as editable note strokes; this version does not convert handwriting to typed text. Pin label uses the existing scientific part name. Challenge mode hides unselected part names until an answer is explored; it is a learning prompt, not an assessment system.

## Four bundled teaching models

| Model | Structures included |
|---|---|
| Plant cell | Cell wall, membrane, cytoplasm, central vacuole, nucleus, nucleolus, mitochondria, chloroplasts, Golgi apparatus, ER, ribosomes |
| Animal cell | Membrane, cytoplasm, nucleus, nucleolus, mitochondria, lysosome, Golgi apparatus, ER, ribosomes |
| Human heart | Muscle envelope, four chambers, septum, tricuspid and mitral valves, aorta, pulmonary trunk, venae cavae, pulmonary veins |
| Human lungs | Right and left lungs, trachea, primary bronchi, bronchioles, enlarged alveoli, diaphragm |

All models are original procedural triangle meshes with perspective, lighting, and a depth buffer. They are **simplified teaching representations**, not anatomical scans or complete reconstructions. Colors, scale, organelle counts, spacing, vessel routes and lobe shapes are illustrative. The heart omits some structures, including semilunar valves. Alveoli are greatly enlarged. ER and membrane folds are abbreviated. Separating parts deliberately breaks their normal spatial relationships. In the starting heart/lung view, the patient's right is on the viewer's left; rotation changes that relationship.

Cutaway removes the model-local front halves of designated shells, including the nucleus. Rotate the opening toward you if the interior becomes obscured. These are open teaching shells, not capped volumetric slices. Selection uses the same clipping rule as rendering.

The four teaching models work offline. The catalogue adds online assets through the importer; additional authored teaching models can still be added in `airlab_models.py`.

## Notes and orientation

Notes automatically save after completed strokes and again on exit to `airlab_notes.json` beside the script. Use `--notes` to choose another path. Each stroke stores coordinates relative to its selected part, so it follows rotation, zoom, and separation. Notes are projected as visible overlays, rather than hidden by the model's surfaces. Up to 500 notes per model are retained; Undo keeps 30 actions during a session. A malformed notes file is reported instead of silently overwritten.

Normal output keeps text readable for viewers of the outgoing feed. If Discord mirrors your self-view, use the optional local preview for readable controls, or run:

```bash
python airlab.py --self-view mirrored
```

That option flips the entire outgoing workspace so the mirrored self-view is readable. **Remote viewers then see reversed text and anatomy orientation.** A single video frame cannot simultaneously correct two viewers applying different mirror transforms. Prefer normal output when teaching others. The local preview remains readable in either setting.

## Performance and troubleshooting

Light mode outputs 24 FPS, renders 3D at 640 × 360, and draws controls at 1280 × 720. Hand inference normally runs at 12 Hz, rising to 24 Hz in Write mode. Balanced uses 30 FPS, 960 × 540 3D rendering, and 20 Hz tracking. Meshes are built once and reused. Recognition is synchronous with no growing work queue. This limits workload but cannot guarantee a frame rate on every computer.

- **No virtual camera:** use `--preview-only` to check AirLab independently, then check the virtual-camera setup that Gesture Studio uses.
- **No webcam:** try `--camera 1` or close the application using that camera. Mouse mode remains available.
- **Recognition misses:** use even lighting, keep the full hand in frame, and avoid overlap between two hands. No live-camera accuracy guarantee is implied by the automated tests.
- **Writing breaks:** brief gaps up to 0.3 seconds are bridged when the same hand returns nearby; a distant return starts a new stroke to avoid a long stray line.
- **Model fills the workspace:** bring two pinches together, or Reset view. At high zoom or full separation, some geometry may move behind the panels.
- **OpenGL unavailable:** install the graphics driver appropriate to your computer. There is no flat-image fallback.
- **Linux native-library errors:** the environment needs its OpenGL/EGL/GLES libraries. Our Linux integration run supplied a missing `libGLESv2.so.2` locally.

Keyboard shortcuts in local windows: **B** library, **/** search in the library, **1–4** choose bundled models in the workspace, **E** Explore, **W** Write, **X** Cutaway, **O** Separate, **L** Pin label, **Z** Undo, **R** Reset view, **S** Save, **Q/Escape** quit.

## Validation

See `TEST_REPORT.md`. Fifty-one automated tests passed, including real OpenGL rendering and an actual MediaPipe pipeline with simulated camera frames and a simulated output sink. Tests do not replace verification with a physical webcam or a real Discord call.

```bash
python -m unittest discover -s tests -v
```

Catalogue and importer regression tests are included. The optional native-model integration test skips unless `AIRLAB_TEST_MODEL` points to a valid `gesture_recognizer.task` file. The default tests still exercise real OpenGL and controller behavior.

## Sources and credits

Scientific descriptions were checked against OpenStax; all geometry and layout in this prototype were authored for AirLab rather than copied from their illustrations.

- [OpenStax Biology 2e — Eukaryotic Cells](https://openstax.org/books/biology-2e/pages/4-3-eukaryotic-cells)
- [OpenStax Anatomy and Physiology 2e — Heart Anatomy](https://openstax.org/books/anatomy-and-physiology-2e/pages/19-1-heart-anatomy)
- [OpenStax Anatomy and Physiology 2e — Respiratory Structures](https://openstax.org/books/anatomy-and-physiology-2e/pages/22-1-organs-and-structures-of-the-respiratory-system)
- Hand tracking uses [Google MediaPipe Gesture Recognizer](https://ai.google.dev/edge/mediapipe/solutions/vision/gesture_recognizer/python). The downloadable model is supplied by Google, not bundled in this ZIP.
- Hand icons: Twitter, Inc. and contributors, [Twemoji](https://github.com/jdecked/twemoji), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Original PNGs are embedded and resized for display.
- Hand feature extraction and adaptive pen smoothing are adapted from this project's Gesture Studio code.

## Additional launch options

```bash
python airlab.py --mouse
python airlab.py --import-model "path/to/model.glb" --preview-only
python airlab.py --start-in-model --model heart
python airlab.py --cache "path/to/airlab-cache"
```

The previous launch modes remain: default virtual camera, `--preview-only` classroom window, `--preview` alongside Discord, and `--mouse` without a webcam. Mouse mode can still download online assets; only hand inference/model download is omitted.

## Online collection references

- [Sketchfab Download API](https://sketchfab.com/developers/download-api)
- [Sketchfab authentication and API contract](https://docs.sketchfab.com/data-api/v3/index.html)
- [Smithsonian 3D API](https://3d-api.si.edu/api-docs/)
- [Smithsonian Open Access](https://www.si.edu/openaccess/faq)
- [NIH animal-cell source entry](https://3d.nih.gov/entries/3DPX-015797), by destacados tv, [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/). Imported and rotated in the demonstration; geometry is not bundled.

The preview is a scripted recording of the actual app, not a live gesture trial. Catalogue thumbnails are supplied by their credited model providers/authors; they are fetched on demand, not bundled as model files.
