# Fractional frame rate drift

Use this rule only for constant frame rate with the first frame at timeline zero. Given P/Q frames per second and nonnegative integer milliseconds m, the first frame at or after the boundary is ceil(m P / (1000 Q)). Apply the same ceiling to both edges, clamp to the decoded frame count, and treat the right edge as exclusive. Compare integers before dividing. Nearest-frame rounding can put a word on screen before its cue.

At 24000/1001 fps the first frame at or after 1001 ms is 24. At 3600000 ms it is 86314, whereas assuming 24 fps gives 86400. Inspect source timestamps before blaming transcription. If the export changes speed, map the cue clock to the exported edit first. This rule does not convert timecode labels.
