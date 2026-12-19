# 5. The viewer's scene is a pure function of the log and the time

The 3D scene is computed from the run index and a continuous time: step t covers [t, t + 1); grid worlds spend the first part of a step walking, and conversation turns share the rest. Nothing that carries meaning animates through per-frame callbacks or hidden state. Two decorative exceptions run on the wall clock: the camera that follows a selected agent, and the idle animation that keeps resting agents alive (it fades out whenever an agent hops or speaks, and is off under reduced motion). A video renderer can drive both from the frame time.

Scrubbing, playback and live viewing therefore always draw the same frame for the same time, and the scene can later be rendered to video frame by frame without changes.
