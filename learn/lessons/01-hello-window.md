# Step 1 · Hello Window

> **You'll build:** a window that redraws itself many times a second, with a title, a dotted background and buttons you can click with the mouse.
> **Time:** about 60–90 minutes
> **Starts from:** an empty folder
> **Reference in the finished app:** `airlab.py` (the main loop) and the top of `airlab_app.py` (`text`, `rect`, `wrap`, `background`, `button_at`)

## 1. Learn the idea

Everything AirLab shows, from the buttons to the 3D heart, ends up as **one picture**. A picture on a computer is a grid of tiny coloured squares called **pixels**. AirLab's picture is 1280 pixels wide and 720 pixels tall. Each pixel is stored as three numbers from 0 to 255: how much blue, green and red light it gives off.

In Python, we keep that grid in a **NumPy array**: a block of numbers with a shape. AirLab's picture has the shape `(720, 1280, 3)`: 720 rows, 1280 columns and 3 colour numbers per pixel. Drawing a button just means changing some of those numbers.

> **Watch out:** OpenCV, the library we use to draw and show pictures, stores colours as **B, G, R** (blue first), not R, G, B. So `(0, 0, 255)` is bright red in OpenCV.

A still picture isn't enough. Things need to move and react. So the program runs a **frame loop**: it repeats the same steps forever, many times a second.

```
while the window is open:
    work out how much time has passed (dt)
    check the mouse and keyboard
    draw a fresh picture
    show it
    wait a little, so we don't run faster than we need to
```

Each time round the loop makes one **frame**. AirLab aims for 24 frames a second. The time since the last frame is called **`dt`** (short for "delta time"). Later, every animation will use `dt`, so things move at the same speed on a fast laptop and a slow one.

### Try it without a computer

**Flip book (pairs, 10 minutes).**

1. On squared paper, draw a 16 × 9 grid. That's your "screen". Colour three squares to make a tiny button.
2. Write the button's position as numbers: left column, top row, width, height. For example `(2, 1, 4, 2)`.
3. Your partner says a square, like "column 3, row 2". Using only your four numbers, decide if it's inside the button. Write the rule down.
4. Now make a flip book: 6 small sticky notes, each with a dot moving across. Flip them fast. That's a frame loop! What happens if you flip slower?

## 2. Design it in your own words

Write your answers before you open the agent.

1. How big should the window be, and what should its starting picture look like (background colour, title text)?
2. Write the steps your frame loop will repeat, in order, in plain English.
3. A button is a rectangle. What four numbers describe it? Write the rule that decides whether a mouse click at `(x, y)` is inside it.
4. How will the program know when to stop? Name two ways the user could close it.
5. Why should the loop wait a little each time, instead of running as fast as possible?

**Turning it into a prompt.** Use your answers as the main part of your prompt. Tell the agent you're on step 1 of building AirLab in Python with OpenCV and NumPy, and describe the behaviour, not the code. A good prompt for this step mentions:

- a 1280 × 720 window, redrawn every frame, aiming for 24 frames a second
- a dark background with a faint grid of dots, a title and a few labelled buttons
- helper functions for drawing text and rectangles, kept in their own file
- clicking a button shows a message saying which one you clicked
- pressing **Q** or closing the window stops the program
- measuring `dt` each frame
- "Explain each new function in two or three sentences."

## 3. Build it with your coding agent

Make a virtual environment and install the two libraries this step needs:

```bash
python -m venv .venv
.venv\Scripts\python -m pip install numpy opencv-python
```

(On macOS/Linux use `.venv/bin/python` instead of `.venv\Scripts\python`.)

These are the files that should appear:

| File | New or changed | What it does |
|---|---|---|
| `airlab.py` | **New** | Opens the window, runs the frame loop, measures `dt`, reads keys, quits on **Q** |
| `airlab_app.py` | **New** | Colours, `text()`, `rect()`, the background picture, the button list and `button_at()`, and a `frame()` that draws everything |

**Run it.** In your project folder, run `.venv\Scripts\python airlab.py`. You should see:

- a dark window with a dotted background and a title
- a row of buttons
- a message that changes when you click a button
- the window closing when you press **Q**

> **Stuck?** Open the finished `airlab.py` and `airlab_app.py` in the main AirLab folder and find the matching parts (the loop near the bottom of `main()`, and `text`, `rect`, `background`, `button_at`). Ask your agent: "What's different between my version and this one, and why?"

## 4. Read and explain

Answer these in writing, using the finished app's code.

1. In `airlab_app.py`, `background()` starts with `np.full((H,W,3),BG,np.uint8)`. How many numbers are in that array? Why is the type `uint8`?
2. `MINT=(174,235,143)`. How much red, green and blue does that colour have? Is it more green or more blue?
3. In `airlab.py`, find `dt=min(.1,tick-last)`. At 24 frames a second, what is `dt` normally? Why is it capped at `0.1`?
4. Find `time.sleep(max(0,1/fps-(time.monotonic()-tick)))`. If drawing a frame took 15 ms and `fps` is 24, how long does the program sleep? Why is there a `max(0, ...)`?
5. In `airlab_app.py`, the first model buttons are made with `(267+i*178,83,165,47)`. Use `button_at()` to work out which button a click at `(300, 100)` hits. What about `(440, 100)`?
6. The loop uses `time.monotonic()` instead of `time.time()`. Find out the difference. Why is `monotonic` safer for measuring `dt`?

## 5. Tinker

Change one thing at a time. **Predict** what will happen, write your prediction down, then test it. Change it back afterwards.

1. In `background()`, change both `34`s (the dot spacing) to `12`.
2. Change `BG` from `(25,22,17)` to `(17,22,25)`. Why does the colour change even though it's the same three numbers?
3. Change `fps` to `5`. Click buttons quickly. What do you notice?
4. Remove the `time.sleep(...)` line. Open Task Manager (or Activity Monitor) and watch the CPU. What happened, and why?

## 6. Checkpoint ✓

- [ ] A 1280 × 720 window opens with a dark, dotted background and a title
- [ ] Buttons are drawn from a list, not one by one by hand
- [ ] Clicking a button shows which button was clicked
- [ ] Clicking between buttons does nothing
- [ ] **Q** quits, and closing the window quits
- [ ] I can explain what a frame, `dt` and BGR mean

**Next step:** you'll build 3D shapes out of triangles, entirely from code.

## Words to know

- **Pixel:** one tiny coloured square of a picture.
- **NumPy array:** a block of numbers with a shape, such as `(720, 1280, 3)`.
- **BGR:** OpenCV's colour order: blue, green, red.
- **Frame:** one picture drawn by one trip round the loop.
- **Frame loop:** code that repeats forever: read input, update, draw, show.
- **`dt` (delta time):** the time between this frame and the last one, in seconds.
- **Frame rate (fps):** how many frames are drawn each second.

<details>
<summary>Answer key (for teachers)</summary>

**Section 4**

1. `720 × 1280 × 3 = 2,764,800` numbers (921,600 pixels with 3 colours each). `uint8` means whole numbers from 0 to 255, exactly the range of one colour channel, and it uses one byte each, so the picture takes about 2.8 MB.
2. It's in B, G, R order: blue 174, green 235, red 143. Green is highest, so it's a pale mint green.
3. About `1/24 ≈ 0.042` seconds. If the computer freezes for a moment (for example while a model loads), the next `dt` could be huge, and anything animated with `dt` would jump. Capping it at 0.1 s keeps movement smooth.
4. `1/24 = 41.7 ms`, so it sleeps about `41.7 − 15 = 26.7 ms`. If a frame took longer than 41.7 ms, the sum would be negative, and `time.sleep` can't sleep a negative time. `max(0, ...)` means "don't sleep at all".
5. Button 0 covers x from 267 to 432 and y from 83 to 130, so `(300, 100)` hits `model:0`. Button 1 starts at x = 445, so `(440, 100)` is in the gap and hits nothing (`None`).
6. `time.time()` is the wall clock, and it can jump if the computer adjusts its clock. `time.monotonic()` only ever goes forward, so `dt` can never be negative or suddenly huge.

**Section 5**

1. The dots get much closer together, making a denser grid.
2. The numbers are in a different order, and the order is B, G, R. The first value is now 17 blue instead of 25, and red becomes 25. Order matters.
3. The window updates in visible jumps, and clicks can feel slow. That's why frame rate matters.
4. The loop runs as fast as it can, so one CPU core gets very busy (the fan may spin up) even though the picture looks the same. The sleep makes the program polite.
</details>
