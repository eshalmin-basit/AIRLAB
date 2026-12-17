# Step 8 · Webcam and Hands

> **You'll build:** a live, mirrored webcam picture with the 21 tracked points of each hand drawn on top, running beside your 3D lab.
> **Time:** about 60–90 minutes
> **Starts from:** your step 7 project
> **Reference in the finished app:** `airlab.py` (the webcam and `recognize_for_video` parts of `main`), `airlab_tracking.py` (`ensure_model`, the start of `Hands.read`) and `airlab_presenter.py` (drawing the hand points in `Presenter.frame`)

## 1. Learn the idea

A webcam gives you exactly what you met in step 1: a picture, which is a grid of numbers, many times a second. A picture of your hand is still just numbers. To find your fingers, we need an **AI model** that has learned what hands look like.

AirLab uses Google's **MediaPipe Gesture Recognizer**. It was trained on many thousands of labelled hand photos. You give it a picture, and it gives back, for each hand it finds:

- **21 landmarks:** points on the wrist and every finger joint, each with an `x` and `y` from 0 to 1 (a fraction of the picture's width and height)
- which hand it is (**Left** or **Right**) and how sure it is
- a guess at a few named gestures (like Open_Palm or Thumb_Up)

```
        8   12  16  20        tips:  4 thumb, 8 index, 12 middle,
        |   |   |   |                16 ring, 20 pinky
   4    7  11  15  19
    \   |   |   |   |
     3  6  10  14  18
      \ |   |   |   /
       2 5---9--13--17
        \          /
         1        /
          \      /
             0  wrist
```

The model runs **on your own computer**. The video never leaves it and nothing is saved. That's a big privacy decision: a classroom app should never upload children's faces or hands.

Two practical ideas matter here:

- **Mirroring.** A webcam sees you the way someone facing you would. If you move your right hand, it moves left on screen. Flipping the picture makes it act like a mirror, which feels natural.
- **Not too often.** Finding hands is the slowest part of the program. AirLab runs it about 20 times a second, not on every frame, and always on a small 640 × 360 copy of the picture.

### Try it without a computer

**Human hand tracker (pairs, 10 minutes).**

1. Print or draw an outline of a hand on squared paper. Mark and number the 21 points using the diagram above.
2. Your partner holds up their hand in a pose. Without looking at the paper, sketch the 21 dots for their pose and join them.
3. Discuss: what made some poses hard? (Fingers hidden behind others, bad light, a hand side-on.) These are exactly the things that confuse the AI too.
4. Discuss privacy: if this app sent your video to a website, what could go wrong?

## 2. Design it in your own words

Write your answers before you open the agent.

1. Where will the webcam picture appear on screen, and how big?
2. Why should the picture be mirrored? Should you mirror it before or after finding the hands? Why does that choice matter?
3. How often should the hand model run? What should happen to the frames in between?
4. The model file is downloaded once. How will you check the download isn't broken before using it?
5. What should the app say if there's no webcam? What should happen if hands disappear from view?
6. Write one sentence to tell students about privacy in this app.

**Turning it into a prompt.** Use your answers as the main part of your prompt. Tell the agent you're on step 8 and describe the behaviour, not the code. A good prompt for this step mentions:

- opening the webcam with OpenCV at 640 × 360, mirroring each frame
- downloading the MediaPipe gesture recognizer model once, checking it's a valid file, and never using a half-downloaded copy
- running the recognizer in VIDEO mode for up to 2 hands, about 20 times a second, with increasing timestamps
- drawing the 21 points and the lines between them for each hand, on a small camera view
- a clear error if the webcam can't be opened, and keeping `--mouse` mode working without a webcam
- "Explain what the model gives back for each hand."

## 3. Build it with your coding agent

Install MediaPipe first:

```bash
.venv\Scripts\python -m pip install mediapipe
```

These are the files that should be new or changed compared with step 7:

| File | New or changed | What it does |
|---|---|---|
| `airlab_tracking.py` | **New** | `ensure_model()` (safe download), and a first `Hands.read()` that turns results into simple hand records |
| `airlab.py` | Changed | Opens the webcam, mirrors frames, runs the recognizer at a fixed rate, and adds `--camera` and `--mouse` options |
| `airlab_app.py` | Changed | Draws the camera picture and hand points in a corner |

**Run it.** You should see:

- the first run printing that it's downloading the hand model, and later runs skipping that
- your mirrored webcam picture in a corner of the window
- dots and lines on each hand, following your fingers
- up to two hands tracked at once
- a helpful message, not a crash, if no webcam is found

> **Stuck?** Compare with the `if not args.mouse:` block and the `if cap:` part of the loop in the finished `airlab.py`.

## 4. Read and explain

Answer these in writing, using the finished app's code.

1. In `airlab.py`, the recognizer is created with `running_mode=vision.RunningMode.VIDEO` and `num_hands=2`. What would `num_hands=1` change for this app?
2. The frame is mirrored with `cv2.flip(frame,1)` **before** it's given to the recognizer. Why does that matter for "left" and "right" and for where your cursor goes?
3. Find `ts=max(last_ts+1,int(now*1000))`. What unit is `ts` in? Why must each timestamp be bigger than the last?
4. `detect_rate` is 20 in light mode. How many milliseconds apart are hand detections? Which mode raises the rate, and why?
5. Find `if now-last_inference>.35:app.update([],now)`. What problem does this prevent?
6. In `ensure_model`, the file is downloaded to a `.download` file, checked with `valid()`, and only then moved into place. What does `valid()` check? What would go wrong without this?
7. Landmarks give `x` and `y` between 0 and 1. In `Hands.read`, how are they turned into pixel positions?

## 5. Tinker

Change one thing at a time. **Predict** what will happen, write your prediction down, then test it. Change it back afterwards.

1. Remove the mirror (`cv2.flip`). Move your right hand to the right.
2. Change `detect_rate` from `20` to `3`. Move your hand quickly.
3. Change `min_hand_detection_confidence` from `.5` to `.9`. Try in dim light.
4. Test with: one hand, two hands, a hand side-on, a fist, a hand partly off-screen, and a hand in front of your face. Write down which ones track badly.

## 6. Checkpoint ✓

- [ ] The hand model downloads once and is checked before use
- [ ] A mirrored webcam picture shows in the window
- [ ] 21 points are drawn on each hand and follow it smoothly
- [ ] Two hands can be tracked at once
- [ ] No webcam gives a helpful message, and `--mouse` mode still works
- [ ] I can explain what a landmark is and why the video stays on the computer

**Next step:** you'll turn the 21 points into gestures: pointing, pinching and an open palm.

## Words to know

- **AI model:** a program trained on many examples, so it can recognise new ones.
- **Landmark:** one of the 21 points the model finds on a hand.
- **Inference:** running an AI model on new input to get an answer.
- **Mirroring:** flipping a picture left to right.
- **Timestamp:** a number saying when something happened.
- **Confidence:** how sure the model is, from 0 to 1.
- **Privacy:** keeping personal information, like your face and hands, under your control.

<details>
<summary>Answer key (for teachers)</summary>

**Section 4**

1. Only one hand would be found. Two-hand gestures (two pinches to zoom, two open hands to separate) could never work.
2. The landmarks then match what the student sees in the mirrored picture: moving your hand right moves the cursor right. Hand labels from the model also refer to the mirrored picture. Finding hands on the unmirrored frame would make the cursor go the opposite way.
3. **Milliseconds.** In VIDEO mode, MediaPipe uses earlier frames to help track, so it requires timestamps that always increase. If two frames got the same timestamp (for example two frames in the same millisecond), it would raise an error. `max(last_ts+1, ...)` guarantees it goes up by at least 1.
4. `1000 / 20 = 50 ms`. In **Write** mode it runs at the full frame rate (24 a second) so handwriting is smooth. Smooth lines need more points.
5. If the hand model stops returning results for more than 0.35 s, the app is told "no hands". Otherwise an old pinch could stay "held" forever and keep rotating the model.
6. That the file is a ZIP that contains both `hand_landmarker.task` and `hand_gesture_recognizer.task`, and that it isn't corrupt (`testzip()`). Without it, a broken download (for example, Wi-Fi dropping out) would be saved and the app would crash every time it started.
7. Through `screen_point`: the **reach box** (`REACH_X` = 0.10–0.90, `REACH_Y` = 0.06–0.72 of the camera picture) is stretched to fill the 1280 × 720 screen. So your fingertip reaches the bottom toolbar while it's only about two thirds of the way down the camera view, with your whole hand still in frame. (An earlier version used `x × W` and `y × H`, and students couldn't reach the bottom buttons without their hand leaving the camera.)

**Section 5**

1. Your hand moves the opposite way on screen. It feels wrong because it isn't a mirror any more.
2. The dots jump in big steps and lag behind your hand. The CPU is less busy, though: it's a trade-off.
3. Hands are found less often, especially in dim light or partly hidden, but there are fewer false hands. It's another trade-off.
4. Answers vary. Usually side-on hands, overlapping hands and hands half out of frame are the worst. This is good evidence for the light and framing tips in the README.
</details>
