# AirLab 0.3 offline library validation

51 tests passed in the final combined run. Trimesh 4.12.2, DracoPy 1.7.0 and Pillow 13.0 were added for external assets. Python 3.12, NumPy 2.3.5, OpenCV 5.0.0, ModernGL 5.13.0, glcontext 3.1.0, MediaPipe 0.10.32 and pyvirtualcam 0.15.0 were installed. GPU rasterization used the Mesa llvmpipe OpenGL software renderer in this environment.


## Offline preparation and rotation coverage

Ten new regression tests cover actual mesh import before a ready marker, persistent downloads surviving cache pruning, offline reuse without network access, partial failures continuing to the next model, missing Sketchfab credentials, cancellation/resume, HTTP 429 provider backoff and URL redaction, persistent search categories, integrity checks for external glTF buffers, headless download-only launch, ready-only filtering, and imported-model rotation by gesture/mouse/automatic controls.

The rendered rotation test uses an asymmetric two-part GLB: front and quarter-turn images differ, and a full 360-degree turn returns to the same image. Automatic turning pauses for hand interaction and Write mode. The download-only CLI test uses a fixture result; its printed 119/119 status is **not** evidence that the real catalogue was downloaded. Live account downloads still require the user's local token.

The download set is the known catalogue, not an unbounded crawl. Models rejected by format/size/access checks stay failed. No unsupported scientific internals or animation playback are invented.

Live offline preparation also downloaded and imported all five direct-source entries successfully: NIH Animal Cell (84,862 triangles), Smithsonian MPC 675 (149,999), MPC 665-667 (99,989), MPC 678 (99,952), and MPC 677 (150,000). Each supplied one mesh. These five unchanged asset files and their credits are included in the package; the 110 Sketchfab files are not.

## Online catalogue and importer validation

The six-category browser contains a 119-entry starter index: 110 Sketchfab results, one direct NIH entry, four Smithsonian results, and four bundled models. Entries came from actual public provider responses. Eleven topic searches were performed while preparing the index; irrelevant matches and unsupported licenses were filtered. The 119 entries have not all been downloaded or individually science-reviewed.

Live operations verified:

- Public Sketchfab search and cursor metadata, without authentication.
- Public Smithsonian search, including downloadable Low-quality derivatives.
- NIH Animal Cell, entry 3DPX-015797: downloaded through the public website's output-file route, imported **84,862 triangles in one mesh**. Source license: CC BY-NC-SA 4.0; creator destacados tv.
- Smithsonian Fossil whale excavation site MPC 675: downloaded and decoded **149,999 triangles in one mesh**, including Draco compression.

Added automated coverage includes category/subcategory navigation, list scroll bounds, gesture scrolling without rotation, offline bundled selection, missing-token messaging, public-license/relevance filters, cached search fallback, ZIP path protection, external glTF URI rejection, retained node transforms/names/colors, compressed-geometry decoding, imported-note persistence across restarts, one resident external model, unavailable-cutaway handling, actual imported GPU rendering/resource release, cache reuse without credentials, and keeping authentication off asset/CDN redirects.

Issues caught and corrected during this change:

- The provider search response supplied license labels without slugs; the parser now supports both.
- Some material colors were a single RGBA value rather than a vertex array. Single-color materials now expand correctly, and linear glTF material colors are converted for display.
- The loader initially silently produced zero-size geometry for Draco-compressed data. An explicit decompression handler now fills the position/index/attribute arrays; a synthetic compressed-model regression and the real fossil model both pass.
- Notes for models not yet loaded were previously dropped at restart. Valid notes for external catalogue IDs now survive until the model is reopened.
- The UI initially checked for a token before consulting the asset cache. Previously downloaded Sketchfab assets now reopen offline without credentials.
- A plant-cell query returned an unrelated cell-shaded rock. Name-based filtering now removes this case; source search results still require educator review.

Not verified: authenticated Sketchfab downloads against a live account (no credentials supplied), every provider result, animation playback, physical webcam recognition, a real Discord call, or installation on Windows/macOS. Sketchfab download behavior is tested against the documented response shape using fixtures. Tests do not demonstrate classroom recognition accuracy.

External models are not included in the ZIP; the catalogue stores source metadata and supported download routes. The demo uses real imported geometry with scripted camera motions, not live gesture input.

## Existing interaction and renderer coverage

| Area | Evidence |
|---|---|
| Models | All four models have finite vertices, valid triangle indices, unique part IDs and valid challenge targets |
| GPU rendering | Actual OpenGL output for all four models; cutaways and rotations each change thousands of visible pixels |
| Picking | Closed shells occlude internal parts; cutaway selection reveals internal structures; projection/picking agrees across 50 seeded random poses |
| Rotation | Pinch-drag changes orientation; tracking loss and changing hand identity do not cause a transform jump |
| Zoom and separation | Two pinches scale with distance and respect bounds; two open palms separate and reassemble |
| UI | Dwell and pinch select controls; holding a control does not repeatedly toggle it; two-hand zoom does not select a button accidentally |
| Air writing | Selection required; short gaps remain one stroke; distant reacquisition starts a new stroke; another hand cannot take over a short pen gap |
| Attachment | Notes remain in part coordinates and project correctly after rotation, zoom and separation; screen-to-local conversion round-trips |
| Persistence | Per-model save/load and undo; malformed geometry rejected; switching models commits ink to the original model |
| Challenges | Correct and incorrect selections give the intended result |
| Model downloads | Corrupt cache is replaced by a validated archive; valid cache is reused; a failed transfer cannot replace the existing file |
| Main loop | Actual MediaPipe model and real OpenGL renderer, 12 frames, default no-window behavior, simulated capture/sink cleanup on interruption |

## Problems found and corrected

- Gesture Studio's ink smoothing reshaped points to two dimensions. AirLab requires three-dimensional part-local coordinates; the smoother now preserves the input dimension.
- Initial heart/lung framing clipped tall structures behind the header. Their reset poses now use smaller scales.
- UI selection could intercept a two-pinch zoom; two-pinch manipulation now bypasses single-pointer buttons.
- A missing writing hand could be replaced immediately by the other hand. The short-gap grace now preserves the original stroke owner.
- A pre-existing hand-model file in the workspace was truncated. AirLab now checks archive contents and CRCs before reusing or installing a model.
- MediaPipe 1.2.3 and 1.1.1 aborted during import because this test environment lacked CPU topology files under `/sys`. MediaPipe 0.10.32 ran successfully and is pinned in requirements. This was an environment compatibility issue, not evidence that newer releases fail on ordinary computers.

## Measured rendering cost

Light-profile rendering plus interface drawing, excluding camera capture and hand inference. Eleven measured frames per model after three warm-up frames; software OpenGL. This is a small diagnostic benchmark, not a user hardware promise.

| Model | Triangles | Median render + UI |
|---|---:|---:|
| Plant cell | 41,504 | 19.46 ms |
| Animal cell | 18,624 | 16.24 ms |
| Heart | 14,160 | 16.19 ms |
| Lungs | 20,392 | 17.03 ms |

## Limits of the evidence

Gesture tests use synthetic hand-feature inputs. Native-model integration used blank simulated camera frames, so it validates startup, inference, rendering and cleanup, not hand detection accuracy. A physical camera, varied students/lighting, real virtual-camera drivers, and an actual Discord call were not available for validation. Windows and macOS installation have not been exercised here.

The demonstration video is generated from the actual renderer using scripted poses. It is not a recording of webcam gesture recognition. The screenshot is an actual AirLab render.

## Reproduce

From the extracted AirLab directory, install requirements and run:

```bash
python -m unittest discover -s tests -v
```

This runs 40 tests and skips the optional model integration test. To include all 41, set `AIRLAB_TEST_MODEL` to the downloaded model before running the same command. A working OpenGL context is required. Linux also requires the native libraries used by MediaPipe, including GLES.
