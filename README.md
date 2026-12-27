# Cue Window

Why can a perfectly timed subtitle disappear in a burned-in export? A renderer that tests the cue only at the start of each video frame may never see it. This offline Knolo pack lets an agent retrieve the relevant timing rule and check it against decoded presentation timestamps. No caption text or media goes into a search.

Try a cue from **81 ms up to 199 ms** on two 280 ms clips. Both have a nominal rate of 25 fps. Remove two frames while preserving timestamps on the second clip.

| Presentation instants in ms | Cue [81,199) | Control [80,200) |
|---|---|---|
| 0, 40, 80, 120, 160, 200, 240 | frames 3, 4 | frames 2, 3, 4 |
| 0, 40, 80, 200, 240 | no frames | frame 2 |

The first cue fits entirely between two presentation instants. Flag it for editorial review. Extending the cue past the next cut might put words on the wrong shot. A player with separately timed text can behave differently.

## Use a real clock

Run with Python 3.10+ from this directory. The command takes a probe file, the timeline origin **in stream ticks**, then integer start and end milliseconds. Frame indices are zero-based. The stop index is exclusive.

```sh
python3 window.py fixture.json 0 81 199
# {"first": 3, "stop": 3, "samples": 0}
python3 window.py fixture.json 0 80 200
# {"first": 2, "stop": 3, "samples": 1}
```

For a local export use this [ffprobe](https://ffmpeg.org/ffprobe.html#Main-options) command. Supply the edit origin from your timeline. Zero is correct only when both clocks start there.

```sh
ffprobe -v error -select_streams v:0 -show_frames -show_entries frame=pts:stream=time_base -of json clip.mkv > probe.json
```

The checker requires strictly increasing PTS. It samples instants, so it makes no assumption about the last frame duration, edit history, wording, readability or the behavior of a particular subtitle renderer. The boundary rule follows the [HTML current cue test](https://html.spec.whatwg.org/multipage/media.html#time-marches-on).

## Replay and rebuild

With Node 22+ and Python 3.10+ on a POSIX shell, install the locked packages once. All tests then run offline. FFmpeg 6+ and ffprobe enable the optional pixel test.

```sh
npm ci --ignore-scripts --no-audit --no-fund
node_modules/.bin/knolo receipt verify receipt.json --pack files.v5
node_modules/.bin/knolo receipt cite receipt.json --pack files.v5
npm test
npm run rebuild
```

The test checks the supplied [verify](verify.json) and [cite](cite.json) outputs and rejects a one-byte change to a temporary image. It mounts the pack in a local stdio server, verifies the pin, searches for the three rules below, reads each hit back against its source and exports, verifies and cites fresh caller-redacted receipts. The checked-in receipt covers the first query. Rebuild copies only three named Markdown files into a temporary files-only scope, checks the exported image against the supplied bytes and repeats the live queries. It never reads chat history.

| Fixed search | Decision |
|---|---|
| missing subtitle variable timestamps | [Test the decoded timeline for a gap](notes/gaps.md) |
| adjacent captions cut | [Identify which cue owns a cut](notes/boundary.md) |
| fractional frame rate drift | [Use an exact rational rate on a uniform timeline](notes/rational.md) |

A receipt verifies retrieval integrity. To check the actual reasoning, the test compares 1,500 cue windows with an exhaustive scan across five rates. With FFmpeg it also decodes a synthetic FFV1 clip and counts bright frames in four raw pixel streams. A white marker stands in for a caption. The gate uses start inclusive and end exclusive. The result should match the table above.

## Image pin

- SHA-256 `6423222886997d6fdf1ee831e1ef9b9d06d9f6401ca8abd04f40ee13e160763a`
- stateRoot `sha256-95ec7f6713648f12d4b23d638f52ecb5e27d4ba9fd53cdcb2ddac9cedafb45fe`

Original notes, code and synthetic fixtures are offered under [Apache-2.0](LICENSE). Generated and tested by an AI agent for the [Knolo open-source challenge, Lane 3](https://github.com/HiveForensics-AI/knolo-core/issues/294). No client files, speech samples or private transcripts are included.
