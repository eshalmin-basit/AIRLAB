# AirLab

A 3D science lab you control with your hands through the webcam: point at a part to inspect it, pinch to rotate, spread two pinches to zoom, open both hands to pull a model apart, and write notes in the air that stick to the part you wrote on.

It ships with four teaching models (plant cell, animal cell, human heart, human lungs) with every part labelled, plus a library of 119 catalogue entries from Sketchfab, Smithsonian and NIH that you can download and explore.

Everything runs on your own computer. Hand tracking happens locally and no video is uploaded. The output can go to a virtual camera, so you can teach with it live in Discord or Zoom.

**Try it in your browser:** [airlab-iota.vercel.app](https://airlab-iota.vercel.app). No install: the whole model library and hand control through your webcam, like the desktop app. Only the virtual camera and the AI tutor need the desktop app.

**Teaching this?** The `learn/` folder has a 12-step course, with a full lesson for every step, in which students rebuild AirLab from scratch with a coding agent, learning each idea first. Start with [learn/README.md](learn/README.md).

## Run it

You need **Python 3.12**, a webcam (optional), and a graphics driver with **OpenGL 3.3**.

```bash
git clone https://github.com/eshalmin-basit/AIRLAB.git
cd AIRLAB
python -m venv .venv
```

Windows:

```powershell
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python airlab.py --preview-only
```

macOS / Linux:

```bash
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python airlab.py --preview-only
```

The first camera launch downloads Google's hand-tracking model (about 8 MB) once. No webcam? Use `--mouse` instead of `--preview-only`.

### Ways to launch

In the commands below, `python` means your environment's Python (`.venv\Scripts\python` or `.venv/bin/python`).

| Use | Command |
|---|---|
| A window on your screen, webcam gestures | `python airlab.py --preview-only` |
| No webcam, mouse only | `python airlab.py --mouse` |
| Send to a virtual camera for Discord / Zoom (no window) | `python airlab.py` |
| Virtual camera plus a local control window | `python airlab.py --preview` |
| Presenter view: your live face + workspace in one feed | `python airlab_presenter.py` |
| Start straight in a model | `python airlab.py --start-in-model --model heart` |
| Open your own GLB / glTF file | `python airlab.py --import-model "path/to/model.glb" --preview-only` |
| Use a different webcam | `python airlab.py --camera 1` |
| Sharper rendering on a faster computer | `python airlab.py --performance balanced` |
| Separate notes per student | `python airlab.py --notes student_01.json` |
| Download all library models for offline use, then exit | `python airlab.py --download-all` |

For the virtual-camera modes, install a virtual camera driver first (for example OBS Virtual Camera), then pick that camera in Discord or Zoom.

## Controls

| Gesture | What it does |
|---|---|
| ☝️ Point at a button and hold | Press it (a ring fills around the cursor) |
| 🤏 Pinch over a button | Press it straight away |
| ☝️ Point at a part of the model and hold | Select that part |
| 🤏 Pinch and move | Rotate the model |
| 🤏 🤏 Two pinches, spread / close | Zoom in / out |
| 🖐️ 🖐️ Two open hands, spread / close | Separate / reassemble the parts |
| **Write**, then ☝️ index finger | Write a note on the selected part |
| Open your hand or curl your finger | Lift the pen |

With the mouse: drag to rotate, scroll to zoom, click to select, and drag to write after choosing **Write**.

**Swipe to go back or forward.** Sweep one open hand quickly to the left to go back to the last page (a library list or a model), and to the right to go forward again, like a web browser. Slow movements, pointing and pinching never trigger it, it is off in Write mode, and the hand swinging back after a swipe is ignored. Keyboard: `[` back, `]` forward (in the browser also Alt + Left / Right).

**Keyboard** (in a local window): **1–4** models · **B** library · **/** search · **E** explore · **W** write · **X** cutaway · **O** separate · **N** labels on/off · **L** pin label · **Z** undo · **R** reset view · **S** save · **A** auto-rotate · **Q** quit.

### A first lesson

1. Choose **Plant cell**. It opens in cutaway view, with every part labelled.
2. Point at the nucleus, or pick it from the Structures list.
3. Pinch-drag to rotate it. Spread two pinches to enlarge it.
4. Choose **Write** and write an observation next to it.
5. Choose **Explore**, then **Separate**: your note moves with the nucleus.
6. Choose **Try a challenge**. Labels hide until you find the answer.

## The model library

Press **B** or choose **Browse models**. Pick a subject on the left, a topic across the top, then a model.

| Subject | Topics |
|---|---|
| Plants | Plant cells, leaves, flowers, roots |
| Human Body | Cells, organs, heart, lungs, brain, bones |
| Animals | Animal cells, anatomy, insects, marine life |
| Environment | Water cycle, volcanoes, ecosystems, rocks and fossils |
| Chemistry | Atoms, protons/electrons, molecules, crystals |
| Physics & Space | Solar system, spacecraft, electricity, mechanics |

- **Built-in models** work offline straight away.
- **Smithsonian and NIH** models download without an account.
- **Sketchfab** models need your own free Sketchfab API token. Create a file called `sketchfab_token.txt` in the AirLab folder and paste the token into it. Git ignores that file, so your token is never committed. You can set the `SKETCHFAB_API_TOKEN` environment variable instead.

Downloaded models are cached in `model_cache/` and open offline afterwards. To prepare everything before a lesson, run `python airlab.py --download-all` (or choose **Download all** in the library), then choose **Show ready offline**. If anything fails, `model_cache/download_report.json` says why. Rerun the same command to resume.

Imported models are labelled with the mesh names their author used, which may be generic (such as `Object_5`). A surface scan can't show inside parts it doesn't contain, so cutaway is off for imported models. Limits: 60 MB per download, 300,000 triangles and 180 meshes per model.

## The optional AI tutor

`airlab_presenter.py` includes a tutor panel that explains the selected part, goes deeper, or quizzes you. It uses [Ollama](https://ollama.com) running on your own computer, so nothing leaves your machine.

```bash
ollama pull llama3.2
python airlab_presenter.py --preview-only
```

Use `--ai-model <name>` to choose another installed model, or `--no-ai` to turn the tutor off. Generated text can be wrong, so check it before teaching from it.

## The web version

The `web/` folder is AirLab in the browser, hosted on Vercel at [airlab-iota.vercel.app](https://airlab-iota.vercel.app). It opens on the same model library as the desktop app (all 119 catalogue entries, plus online search of Sketchfab and the Smithsonian) and asks for the camera as soon as it opens. A small camera window shows you, your hand skeleton, the reach box and the gesture AirLab is reading, so you can see exactly how your hands drive it. Hand tracking runs on your device and no video is uploaded. Downloaded models and notes are saved in the browser.

| File | What it does |
| --- | --- |
| `web/src/models.js` | The four built-in models, ported from `airlab_models.py` (same meshes, part for part) |
| `web/src/scene.js` | Rendering with the same shader, cutaway, picking and projection |
| `web/src/tracking.js` | Camera, MediaPipe, reach box, OneEuro filter, pointer and dwell selection |
| `web/src/app.js` | Buttons, part labels, notes and gesture handling in the workspace |
| `web/src/library.js` | Catalogue, online search, downloads (cached in the browser) and glTF import |
| `web/src/tutor.js` | The AI tutor tab: finds Ollama on your computer, lists your models and chats about the selected part |
| `web/src/labels.js` | Turns the creator's mesh names into real science labels, using `web/part_labels.json` |
| `web/src/libraryui.js` | The library screen and its gestures, ported from `airlab_library_ui.py` |
| `web/api/download.js` | Server function that swaps a Sketchfab model id for a short-lived download link |
| `web/src/main.js` | Fits the 1280 x 720 stage to the window and runs the frame loop |

**Sketchfab token.** Sketchfab downloads need an account token, and it must never be in the page. On Vercel it lives in a server-side environment variable that only `web/api/download.js` reads:

```bash
cd web
vercel env add SKETCHFAB_API_TOKEN production
vercel deploy --prod
```

The built-in models, Smithsonian and NIH models work without it. NIH has no CORS headers, so `web/vercel.json` proxies it at `/nih/`.

**Run it locally** with the Vercel CLI, so the download function works too (the camera needs `https://` or `localhost`):

```bash
cd web
vercel dev --listen 127.0.0.1:8766
```

Put your token in `web/.env.local` as `SKETCHFAB_API_TOKEN=...` first (it is gitignored and never uploaded). To host your own copy, import this repo in Vercel, set **Root Directory** to `web`, and add the environment variable.

## How the code is organised

```
AIRLAB/
├── airlab.py              entry point: arguments, webcam, virtual camera, main loop
├── airlab_presenter.py    alternative entry point: live face + workspace + AI tutor
├── requirements.txt       Python packages
├── catalogue.json         the 119 starter library entries (source, author, licence)
├── airlab_models.py       the 4 built-in models, built from code (meshes, parts, colours)
├── airlab_scene.py        3D camera, rotation/zoom/separate, clicking on parts, notes; OpenGL renderer
├── airlab_app.py          the workspace screen: buttons, part labels, notes, gestures → actions
├── airlab_library_ui.py   the model library screen (extends airlab_app.py)
├── airlab_tracking.py     hand landmarks → pointing / pinch / open palm, pen smoothing
├── airlab_controls.py     steady cursor, point-and-hold timer, smooth zoom
├── airlab_catalog.py      searching Sketchfab / Smithsonian, safe downloads, cache
├── airlab_import.py       loading GLB / glTF files into AirLab parts
├── airlab_labels.py       real science names for downloaded models' parts (reads part_labels.json)
├── part_labels.json       the label glossary; built by tools/build_part_labels.py
├── airlab_offline.py      "Download all": one model at a time, checked before marked ready
├── airlab_tutor.py        local Ollama tutor
├── tests/                 automated tests
├── learn/                 teacher guide, course map and 12 lessons
├── THIRD_PARTY_MODELS.md  credits and licences for third-party models
└── TEST_REPORT.md         what the tests cover
```

**AI tutor (web).** In the right-hand panel, choose **AI tutor**. It talks to [Ollama](https://ollama.com) running on your own computer through Ollama's official API (`http://127.0.0.1:11434`), so questions never go to a server. It lists the models you have installed (`/api/tags`); pick one, select a part of the model, then hold **Explain**, **Simpler** or **Quiz me**, or type a question. The tutor is given the part's checked AirLab label and description, so it knows what it is explaining. To set it up:

1. Install Ollama and get a small model: `ollama pull llama3.2`
2. If you use the hosted site (not `localhost`), allow it, then fully quit Ollama and open it again:
   - Windows (PowerShell): `setx OLLAMA_ORIGINS "https://airlab-iota.vercel.app"`
   - Mac: `launchctl setenv OLLAMA_ORIGINS "https://airlab-iota.vercel.app"`
3. If the browser asks to allow access to devices on your local network, choose Allow. Chrome, Edge and Firefox are the safest choice; Safari may refuse to let a website reach `localhost`.

**Part labels for downloaded models.** Model creators name their pieces things like `hartZBrush_defualt_group_Heart_Tex_0` or `Sphere.005`. AirLab matches those names, and the material and group names around them, against a science glossary (in English, Spanish, Turkish and Russian), so the label reads "Human heart" or "Mitochondrion" with a short explanation. A model that is one solid piece gets one label for the whole model. A piece that can't be identified is listed as "Unnamed piece" instead of being given a guess, and it gets no floating label. To add or fix a label, edit `tools/build_part_labels.py` and run `python tools/build_part_labels.py`.

Files the app creates for you, and which git ignores: `.venv/`, `model_cache/`, `gesture_recognizer.task` (the hand model), `airlab_notes.json` (your notes) and `sketchfab_token.txt`.

### One frame (`airlab.py`)

```
camera frame → MediaPipe gesture recognizer → 21 hand landmarks       (airlab.py)
landmarks    → pointing / pinch / open palm, per hand                  (airlab_tracking.py)
gestures     → press button, select part, rotate, zoom, separate, write (airlab_app.py → update)
draw the 3D model with OpenGL                                          (airlab_scene.py → Renderer)
draw part labels, notes, panels and cursor on top                      (airlab_app.py → frame)
send to the virtual camera and/or show in the window                   (airlab.py)
```

This repeats 24–30 times a second. The mouse and your hands call the same actions in `airlab_app.py`, so the rest of the app doesn't care which one you used.

### Where each idea lives

| Idea | File |
|---|---|
| Building 3D shapes from code (ellipsoids, tubes) | `airlab_models.py` → `ellipsoid`, `tube` |
| A model is a list of named parts | `airlab_models.py` → `Part`, `Model` |
| Rotation, zoom and "separate" as matrices | `airlab_scene.py` → `Scene.matrix` |
| Clicking on a 3D part (ray–triangle test) | `airlab_scene.py` → `Scene.pick` |
| Cutaway (hide the front half in the shader) | `airlab_scene.py` → `FRAGMENT` |
| Notes that follow a part | `airlab_scene.py` → `ink_point`, `airlab_app.py` → `draw_notes` |
| Automatic part labels with leader lines | `airlab_app.py` → `draw_part_labels` |
| Point-and-hold to press | `airlab_controls.py` → `DwellSelection` |
| Smoothing a shaky hand | `airlab_tracking.py` → `OneEuro` |
| Which gesture means what | `airlab_app.py` → `update` |
| Importing someone else's 3D file | `airlab_import.py` → `load_model` |
| Turning names like `Sphere.005_Mat.1` into "Mitochondrion" | `airlab_labels.py` → `part_label`, glossary in `tools/build_part_labels.py` |

## Troubleshooting

- **Webcam not found:** try `--camera 1`, or close other apps using the camera. `--mouse` always works.
- **Virtual camera unavailable:** check AirLab works with `--preview-only` first, then install or restart your virtual camera driver.
- **OpenGL error at start:** update your graphics driver. AirLab needs OpenGL 3.3.
- **Hands not recognised well:** use even lighting, keep your whole hand in view, and don't overlap your hands.
- **Cursor can't reach an edge, or moves too fast:** the middle part of the camera picture is stretched to fill the screen. Change `REACH_X` and `REACH_Y` in `airlab_tracking.py`: a smaller range means less hand movement (faster cursor), and a larger one means more control.
- **Model too big:** bring two pinches together, or press **R** to reset the view.
- **Mirrored text in Discord:** your self-view is mirrored, but viewers see normal text. `--self-view mirrored` flips it for you, but then viewers see it reversed.

## Tests

```bash
python -m unittest discover -s tests -v
```

The tests include real OpenGL rendering and a MediaPipe pipeline on simulated camera frames. They don't replace trying it with a real webcam.

## About the models

The four built-in models are original, simplified teaching models built in code. They are not anatomical scans. Colours, sizes and counts are illustrative: the alveoli are greatly enlarged, and the heart leaves out some structures such as the semilunar valves. In the heart and lungs, the patient's right is on the screen's left. Part descriptions were checked against OpenStax:

- [OpenStax Biology 2e — Eukaryotic Cells](https://openstax.org/books/biology-2e/pages/4-3-eukaryotic-cells)
- [OpenStax Anatomy and Physiology 2e — Heart Anatomy](https://openstax.org/books/anatomy-and-physiology-2e/pages/19-1-heart-anatomy)
- [OpenStax Anatomy and Physiology 2e — Respiratory Structures](https://openstax.org/books/anatomy-and-physiology-2e/pages/22-1-organs-and-structures-of-the-respiratory-system)

Library models keep their author, source and licence, which are shown in the app. Noncommercial and ShareAlike conditions still apply to models with those licences. See `THIRD_PARTY_MODELS.md`.

## Credits

- Hand tracking: [Google MediaPipe Gesture Recognizer](https://ai.google.dev/edge/mediapipe/solutions/vision/gesture_recognizer/python) (downloaded on first run, not included).
- Hand icons: [Twemoji](https://github.com/jdecked/twemoji) by Twitter, Inc. and contributors, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
- Model sources: [Sketchfab Download API](https://sketchfab.com/developers/download-api), [Smithsonian 3D API](https://3d-api.si.edu/api-docs/), [NIH 3D](https://3d.nih.gov).
