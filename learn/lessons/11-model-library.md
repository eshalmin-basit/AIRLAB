# Step 11 · Model Library (bonus)

> **You'll build:** a library screen where you choose a subject and topic, search museum and community websites for real 3D models, download one safely, and explore it in your lab, with its author and licence shown.
> **Time:** about 2 sessions of 90 minutes
> **Starts from:** your step 10 project
> **Reference in the finished app:** `airlab_catalog.py`, `airlab_import.py`, `airlab_library_ui.py`, `airlab_offline.py` and `catalogue.json`

## 1. Learn the idea

Your four built-in models were made by code. But museums and artists have shared thousands of real 3D scans, like fossils, skulls and planets. This step lets AirLab use them. It brings together four big ideas.

**APIs.** Websites like the Smithsonian and Sketchfab offer an **API**: a web address that programs (not people) can ask questions. You send `search?q=fossil` and get back **JSON** describing matching models. Some downloads need an account **token**, a secret key that proves who you are. Tokens are like passwords: never put them in code you share.

**File formats.** 3D models are shared as **glTF** files (`.gltf` or `.glb`), "the JPEG of 3D". A `.glb` file starts with the 4 letters `glTF`, then the file's size, then a JSON description, then the binary data for the triangles. Our importer turns each mesh in the file into a `Part`, so everything from steps 5–10 just works.

**Safety.** Downloading files from the internet is risky. A file could be enormous, or a ZIP could try to write outside its folder (a trick called **zip slip**), or point at files elsewhere on your computer. AirLab checks:

```
https only?  size under 60 MB?  unzipped under 180 MB?  no paths escaping the folder?
starts with "glTF"?  no external files?  under 300,000 triangles?  fingerprint matches?
```

**Licences and credit.** Every model was made by someone. Its **licence** says what you may do with it. CC BY means "use it, but credit the author". NC means "not for profit". ND means "don't change it". AirLab only lists licences it can use, and shows the author and licence with every model.

### Try it without a computer

**Library desk (groups of 4, 15 minutes).**

1. Print 6 "model cards" with a title, author and licence (CC BY, CC BY-NC, CC BY-ND, CC0, "All rights reserved", and one with no licence).
2. Your group is a school library deciding which models it may show in class, change (cut in half, recolour), or put in a paid app. Sort the cards.
3. One card is a "parcel" labelled "fossil.glb, 4 GB". Another has a note inside saying "also put this file in your Windows folder". What should the librarian do? (These are the safety checks!)

## 2. Design it in your own words

Write your answers before you open the agent.

1. How should the library screen be organised so a student finds "heart" models quickly?
2. What information should each model card show? Why must author and licence be on it?
3. List every safety check you want before a downloaded file is opened. For each, say what attack or accident it prevents.
4. Where will the Sketchfab token be kept, so it's never saved in your code or shared online?
5. Downloads are slow. How will you keep the app responsive (the hand cursor still moving) while a model downloads?
6. An imported model's parts have names like `Object_5`. Should the app pretend they're scientific labels? What should it say?

**Turning it into a prompt.** Use your answers as the main part of your prompt. Tell the agent you're on step 11 and describe the behaviour, not the code. A good prompt for this step mentions:

- a starter catalogue in `catalogue.json`, organised by subject and topic
- searching the Smithsonian Open Access 3D API (no account) and Sketchfab (account token from a file git ignores, or an environment variable)
- only listing models whose licences allow reuse, and always showing author and licence
- safe downloads: HTTPS only, size limits, safe unzipping, checking the GLB header, no external files, triangle and part limits
- caching downloads with a fingerprint, so they open offline next time
- loading GLB/glTF scenes into `Part`s, keeping colours, scaling to fit, and making imported names clearly "source mesh names"
- downloads running in the background, so the app never freezes
- "Explain each safety check and what it protects against."

## 3. Build it with your coding agent

Install the 3D file libraries first:

```bash
.venv\Scripts\python -m pip install trimesh DracoPy Pillow
```

These are the files that should be new or changed compared with step 10:

| File | New or changed | What it does |
|---|---|---|
| `catalogue.json` | **New** | Starter entries: name, provider, author, licence, source, topics |
| `airlab_catalog.py` | **New** | `CATEGORIES`, searching providers, `http_bytes` (safe download), `safe_extract`, `validate_uris`, the `Catalogue` cache |
| `airlab_import.py` | **New** | `load_model`: GLB/glTF → `Model` with `Part`s, colours and attribution |
| `airlab_library_ui.py` | **New** | The library screen: subjects, topics, scrolling cards, Load, background jobs |
| `airlab_offline.py` | **New** | "Download all": one model at a time, checked, with a report (optional) |
| `airlab.py` | Changed | Starts in the library; adds `--cache`, `--import-model`, `--download-all` |

**Run it.** You should see:

- a library with six subjects and topic buttons across the top
- model cards with a thumbnail (when the provider has one), author, licence and an "online" or "ready offline" badge
- loading a Smithsonian fossil, with the cursor still moving while it downloads
- the fossil in your lab, where you can rotate, zoom and write notes on it
- the same model opening instantly next time, even offline

> **Stuck?** Build in this order: (1) import a `.glb` file from disk with `--import-model`; (2) add the library screen using only `catalogue.json`; (3) add downloading; (4) add online search. Each piece works on its own.

## 4. Read and explain

Answer these in writing, using the finished app's code.

1. In `http_bytes`, the download is read in chunks and stopped if `total>limit`, even though the `Content-Length` header was already checked. Why check twice?
2. In `AssetRedirect.redirect_request`, the `Authorization` header is removed when a redirect goes to a different website. Why?
3. In `safe_extract`, find `not path.resolve().is_relative_to(dest)`. What attack does this stop? Give an example of a dangerous file name.
4. In `validate_uris`, a `.glb` is checked with `b[:4]!=b'glTF'` and the length stored at byte 8. What do these two checks catch?
5. In `sketchfab_search`, which licences are allowed? Which common one is left out, and why does that suit a lab where students cut and annotate models?
6. In `Catalogue.obtain`, the download goes into a `.partial` folder, gets a `receipt.json` with SHA-256 fingerprints, and only then replaces the real folder. Why go to all that trouble?
7. In `load_model`, every model is scaled by `2.35/extent`. What does that achieve? Why are imported part names described as "not a verified anatomical label"?
8. In `airlab_library_ui.py`, downloads run in `ThreadPoolExecutor(max_workers=1)` and results check `generation`. What two problems do these solve?

## 5. Tinker

Change one thing at a time. **Predict** what will happen, write your prediction down, then test it. Change it back afterwards.

1. Change `MAX_DOWNLOAD` to `1*1024*1024` (1 MB) and try loading a model.
2. Add `'by-nd'` to the allowed licences. Search for something. Then discuss: is that allowed if students cut the model in half and draw on it?
3. Import a `.glb` of your own with `--import-model`. Look at its part names. Are they useful for science?
4. Unplug from the internet (or turn off Wi-Fi) and open a model you've loaded before. Then try one you haven't.

## 6. Checkpoint ✓

- [ ] Subjects and topics organise the starter catalogue
- [ ] Every card shows author and licence
- [ ] A Smithsonian model downloads, opens and can be rotated and annotated
- [ ] The app stays responsive during downloads
- [ ] Downloaded models reopen offline
- [ ] My token is in an ignored file or environment variable, never in code
- [ ] I can explain three safety checks and what each prevents

**Next step (bonus):** teach live in Discord or Zoom, with a local AI tutor.

## Words to know

- **API:** a web address programs use to ask a service for data.
- **Token:** a secret key that proves who you are to a service. Treat it like a password.
- **glTF / GLB:** a standard file format for 3D models.
- **Zip slip:** a trick where a ZIP file tries to write outside its own folder.
- **Hash / fingerprint (SHA-256):** a short code computed from a file; any change to the file changes it.
- **Cache:** a saved copy, so you don't download it again.
- **Licence:** the rules the creator sets for using their work. **Attribution:** giving credit.
- **Thread:** a separate line of work, so slow jobs don't freeze the app.

<details>
<summary>Answer key (for teachers)</summary>

**Section 4**

1. The `Content-Length` header comes from the server and can be missing or wrong. Counting the bytes actually received is the only reliable limit, so a huge file can't fill the disk or memory.
2. The token is only meant for Sketchfab's API. Downloads redirect to a file server (a CDN) on another website. Sending the token there would leak your secret to a server that doesn't need it.
3. **Zip slip.** A file inside the ZIP named something like `../../Windows/evil.dll` would be written outside the model folder. Resolving the path and checking it's still inside `dest` blocks that. (Backslashes and symbolic links are also rejected.)
4. The first 4 bytes of every GLB file must be `glTF`, so this catches files that aren't 3D models at all (like an error web page saved as `.glb`). The length at byte 8 must equal the real file size, which catches half-downloaded or damaged files.
5. Allowed: `by`, `by-sa`, `by-nc`, `by-nc-sa` and `cc0`. **No-derivatives (ND)** licences are left out. AirLab cuts models open, separates them and lets students draw on them, which could count as changing the work, so ND models are safer to exclude.
6. If the download or check fails halfway, the old, working copy is untouched (all-or-nothing). The fingerprints let the app prove later that the cached files haven't been damaged or swapped before trusting them offline.
7. Every model, whether a tiny cell or a huge dinosaur in metres, is resized so its largest side is 2.35 units and fits the same camera view. Imported names come from whoever made the file and are often meaningless (`Object_5`). Calling them scientific labels would teach wrong things with false confidence.
8. One worker means only one download at a time, so they can't overload the network or memory, and the main loop never waits, so the cursor keeps moving. The `generation` number is increased whenever the student changes topic. A slow old search that finishes late is ignored instead of replacing the new results.

**Section 5**

1. Most real models are refused with a clear "exceeds the download size limit" message. The limit works.
2. More results appear. Discussion: ND means no changes, and cutting, separating and drawing on a model arguably changes it, so it's best to respect the creator and leave ND out.
3. Usually not. They're names the artist used inside their software. That's why AirLab says "source mesh names" and the tutor refuses to explain them as anatomy.
4. The cached model opens normally. The new one fails with a message about the connection, while built-in and cached models keep working.
</details>
