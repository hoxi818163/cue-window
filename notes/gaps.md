# Missing subtitle across variable timestamps

Obtain decoded video presentation timestamps in display order and the time base for that stream. Use a known edit origin on the same clock. Subtract that origin from each timestamp, not from the cue. Reject missing or decreasing times and investigate repeated timestamps. Never use packet decode order or infer timing from an average rate.

For each cue boundary, find the first frame whose elapsed time is at least the boundary. Equal insertion indices mean no displayed frame starts in the cue. For elapsed milliseconds [0, 40, 80, 200, 240], a cue [81, 199) disappears under this burn-in policy even though the cue is valid. A uniform 25 fps simulation would show it twice. Report the gap and ask whether to hold the cue to a real frame, retime the shot, or use a separately timed track. Do not extend past a cut automatically.

If the source ends before the cue, distinguish an out-of-range cue from a gap by checking the final frame duration or explicit edit end. The last timestamp alone is insufficient.
