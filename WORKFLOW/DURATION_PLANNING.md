# Flexible duration and scene planning

The project runtime is set by the user. Accepted examples: 10 seconds, 20 seconds, 30 seconds, 1 minute, 2 minutes, 3 minutes, and any custom duration.

1. Convert the target duration to seconds.
2. Extract the dramatic beats from the script.
3. Choose scene count from story complexity; do not use a fixed number.
4. Allocate a specific duration to each beat/scene. Short scenes can be short; emotional or dialogue scenes can be longer.
5. Fill `02_STORYBOARD/SCENE_TIMELINE.csv` with scene IDs, in/out, duration and story beat.
6. Ensure the first scene starts at 0, each next scene begins at the exact previous end, and the last scene ends at the requested total duration.

The timeline is a script/storyboard timeline. It does not assume the downstream video generator has native controls matching the requested shot duration. This SAJAGAT package does not launch a generator or create a test render.
