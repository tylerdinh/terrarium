# 5. The viewer's scene is a pure function of the log and the time

The 3D scene is computed from the run index and a continuous time: step t covers [t, t + 1); grid worlds spend the first part of a step walking, and conversation turns share the rest. Nothing animates through per-frame callbacks or hidden state, except the camera that follows a selected agent.

Scrubbing, playback and live viewing therefore always draw the same frame for the same time, and the scene can later be rendered to video frame by frame without changes.
