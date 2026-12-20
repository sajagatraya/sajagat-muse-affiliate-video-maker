# Duration planning — default 20–30 seconds (quota-saving)

**Default runtime is 20–30 seconds, maximum 30.** This package renders
through the Muse video generator, so every rendered second spends the
user's daily generation limit. A 60-second default wastes half that
quota for no benefit: 20–30 seconds is enough for hook + demo/benefit
+ CTA in an affiliate short.

- User does not state a duration → target **30 seconds**
  (4–6 scenes/shots × ±5 seconds: hook, problem/demo, benefit,
  proof, CTA).
- Simple single-product review → **20 seconds** (4 scenes × ±5 seconds).
- Longer than 30 seconds (e.g. 60 seconds / 1 minute) ONLY when the
  user explicitly asks for that duration. Never default to 1 minute.
- Shorter custom durations the user asks for are always fine.

Planning steps:

1. Convert the target duration to seconds (default 30, see above).
2. Extract the dramatic beats from the script; keep only beats that
   earn their seconds — cut filler before adding scenes.
3. Choose scene count to fit the target (default 4–6 scenes);
   do not pad a 20–30 second video with extra scenes.
4. Allocate a specific duration to each beat/scene (±5 seconds each
   by default). Dialogue scenes may run longer only if the dialogue
   needs it, and another scene shrinks to compensate.
5. Fill `02_STORYBOARD/SCENE_TIMELINE.csv` with scene IDs, in/out, duration and story beat.
6. Ensure the first scene starts at 0, each next scene begins at the exact previous end, and the last scene ends at the requested total duration.

The timeline is a script/storyboard timeline. It does not assume the downstream video generator has native controls matching the requested shot duration. This SAJAGAT package does not launch a generator or create a test render.
