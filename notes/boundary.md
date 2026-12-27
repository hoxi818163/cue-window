# Adjacent captions on a cut

When two cues touch, which one belongs on the cut? For a burn-in audit, sample the presentation timestamp at the start of each displayed frame. Include the cue start and exclude its end. At 1.000 s the cue [0.000, 1.000) is gone and [1.000, 2.000) is active. At 25 fps, zero-based frame 24 belongs to the former and frame 25 to the latter. Including both endpoints paints two captions on frame 25.

Report the first included and first excluded frame indices. If two speakers intentionally overlap, preserve both cues. Resolve a forbidden overlap with the editor instead of silently shortening either line.

This sampling policy models active HTML text track cues at presentation instants. A separately timed player can change a text overlay between video frames. This check cannot guarantee what that player draws.
