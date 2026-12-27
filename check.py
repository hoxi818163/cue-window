"""Offline tests after npm ci. Write only inside a new temporary directory."""
import argparse
from fractions import Fraction
import json
from pathlib import Path
import random
from shutil import copyfile, which
import subprocess as sp
from tempfile import TemporaryDirectory
from window import timeline, locate, uniform

ROOT = Path(__file__).resolve().parent
QUERIES = {"missing subtitle variable timestamps": "gaps",
           "adjacent captions cut": "boundary",
           "fractional frame rate drift": "rational"}


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write(path, data):
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


def check(test, reason):
    if not test:
        raise RuntimeError(reason)


def run(*cmd):
    return json.loads(sp.check_output(cmd, text=True, timeout=30))


def frames(tmp):
    sample = load(ROOT / "fixture.json")
    pts = timeline(sample, 0)
    check(locate(pts, 81, 199) == (3, 3), "gap")
    check(uniform(81, 199, 25, 7) == (3, 5), "average rate counterexample")
    check(locate(pts, 80, 200) == (2, 3) and locate(pts, 200, 240) == (3, 4), "cut")
    check(uniform(1001, 3600000, "24000/1001", 90000) == (24, 86314), "drift")
    for bad in ([], [5, 5], [21, 20], [0, None]):
        try:
            timeline(dict(sample, frames=[dict(pts=x) for x in bad]), 0)
        except ValueError:
            continue
        raise RuntimeError("invalid PTS accepted")
    rng = random.Random(20261227)
    for rate in ("24", "25", "24000/1001", "30000/1001", "60000/1001"):
        ticks = [dict(pts=i - 90) for i in range(150)]
        clock = timeline(dict(streams=[dict(time_base=str(1/Fraction(rate)))], frames=ticks), -90)
        for _ in range(300):
            s = rng.randrange(0, 7000)
            e = s + rng.randrange(1, 200)
            expected = [i for i, t in enumerate(clock) if s <= t < e]
            lo, hi = locate(clock, s, e)
            check(list(range(lo, hi)) == expected, "scan mismatch")
            check((lo, hi) == uniform(s, e, rate, 150), "CFR mismatch")
    print("PASS gap, cut, drift, invalid clocks, 1500 exact windows")
    if which("ffmpeg") and which("ffprobe"):
        video = tmp / "gap.mkv"
        sp.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i",
                "color=gray:size=32x32:rate=25:duration=0.28", "-vf",
                "select='not(between(n,3,4))'", "-fps_mode", "vfr", "-c:v",
                "ffv1", video], check=True, timeout=30)
        real = run("ffprobe", "-v", "error", "-select_streams", "v:0",
                   "-show_frames", "-show_entries", "frame=pts:stream=time_base",
                   "-of", "json", video)
        check(timeline(real, 0) == pts, "unexpected decoded timestamps")
        print("PASS decoded synthetic FFV1 timestamps", [int(t) for t in pts])
        for start, end in [(81, 199), (80, 200)]:
            for drop in [False, True]:
                vf = "select='not(between(n,3,4))'," if drop else ""
                vf += ("drawbox=x=0:y=0:w=32:h=32:color=white:t=fill:"
                       f"enable='gte(t,{start/1000:.3f})*lt(t,{end/1000:.3f})'")
                raw = sp.check_output(["ffmpeg", "-v", "error", "-f", "lavfi", "-i",
                                       "color=black:size=32x32:rate=25:duration=0.28",
                                       "-vf", vf, "-fps_mode", "vfr", "-pix_fmt",
                                       "gray", "-f", "rawvideo", "-"], timeout=30)
                clock = pts if drop else range(0, 280, 40)
                check(len(raw) == len(clock)*1024, "frame count mismatch")
                bright = [i for i, pixel in enumerate(raw[::1024]) if pixel > 127]
                check(bright == list(range(*locate(clock, start, end))), "pixel mismatch")
                print("PASS pixel gate", "VFR" if drop else "CFR", start, end, bright)
    else:
        print("SKIP optional decoded check (requires ffmpeg and ffprobe)")


def build(tmp):
    notes = tmp / "notes"
    notes.mkdir()
    for name in QUERIES.values():
        src = ROOT / "notes" / (name + ".md")
        copyfile(src, notes / src.name)
    scopes = {s: dict(roots=[]) for s in ["skills", "memory", "transcripts"]}
    scopes["files"] = dict(roots=[str(notes)])
    config = write(tmp / "build.json", dict(grokHome=str(tmp), output=str(tmp/"box"), scopes=scopes))
    run("knolo-box", "build", "--config", config)
    report = run("knolo-box", "export", "--config", config, "--scope", "files",
                 "--license", "Apache-2.0", "--out", tmp / "export")
    image, = report["images"]
    check(report["ok"] and not report["findings"] and not report["overrides"], "unsafe export")
    check((tmp / "export/files.v5").read_bytes() == (ROOT / "files.v5").read_bytes(),
          "rebuild differs from supplied image")
    print("PASS fresh build", image["sha256"], image["stateRoot"])
    return tmp / "export/files.v5", tmp / "box/policy.json", {k:image[k] for k in ("sha256","stateRoot")}


def smoke(tmp, image, policy, pin):
    mount = dict(pin, id="files", path=str(image), policyPath=str(policy),
                 agents=["box"], principal="box:reader")
    config = write(tmp/"mcp.json", dict(agentId="box", auditDir=str(tmp/"audit"), mounts=[mount]))
    proc = sp.Popen(["knolo-mcp", "--config", config], stdin=sp.PIPE, stdout=sp.PIPE, text=True)
    def rpc(method, req_id, **params):
        msg = dict(jsonrpc="2.0", method=method, params=params)
        if req_id:
            msg["id"] = req_id
        print(json.dumps(msg), file=proc.stdin, flush=True)
        if req_id:
            reply = json.loads(proc.stdout.readline())
            check(reply.get("id") == req_id and "result" in reply, str(reply))
            return reply["result"]
    def call(i, name, **args):
        return rpc("tools/call", i, name="knolo_"+name, arguments=args)["structuredContent"]
    try:
        rpc("initialize", 1, protocolVersion="2025-06-18", capabilities={},
            clientInfo=dict(name="caption", version="1.0.0"))
        rpc("notifications/initialized", None)
        check(call(2, "status")["mounts"][0]["status"] == "ready", "mount")
        check(call(3, "verify")["results"][0]["valid"], "pin")
        for i, (query, name) in enumerate(QUERIES.items(), 2):
            hit, = call(i*2, "search", query=query)["hits"]
            check(hit["match"] == "all", "partial match")
            obj = call(i*2+1, "get", **{k:hit[k] for k in ("imageId", "objectId", "stateRoot")})
            source = (ROOT/"notes"/(name+".md")).read_text(encoding="utf-8").strip()
            check(source in obj["content"], "source mismatch: "+name)
            out = tmp / (name+".json")
            run("knolo", "receipt", "export", hit["receiptId"], "--config", config, "--redact", "--out", out)
            verify = run("knolo", "receipt", "verify", out, "--pack", image)
            cite = run("knolo", "receipt", "cite", out, "--pack", image)
            check(verify["ok"] and verify["redactedCaller"] and verify["decision"]=="allow"
                  and verify["integrity"]=="record-and-replay" and
                  cite["pack"]["stateRoot"]==pin["stateRoot"], name)
            print("PASS search/get/export/verify/cite", name)
    finally:
        proc.stdin.close()
        proc.wait(timeout=10)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--rebuild", action="store_true")
    args = parser.parse_args()
    with TemporaryDirectory() as path:
        tmp = Path(path).resolve()
        frames(tmp)
        image = ROOT/"files.v5"
        for op in ["verify", "cite"]:
            result = run("knolo","receipt",op,ROOT/"receipt.json","--pack",image)
            check(result == load(ROOT/(op+".json")), "stored output mismatch")
        damaged = tmp / "changed.v5"
        data = bytearray(image.read_bytes())
        data[-1] ^= 1
        damaged.write_bytes(data)
        test = sp.run(["knolo","receipt","verify",ROOT/"receipt.json","--pack",damaged],
                      capture_output=True, timeout=30)
        check(test.returncode != 0, "modified image accepted")
        print("PASS stored receipt and changed-image rejection")
        smoke(tmp, *(build(tmp) if args.rebuild else (image, ROOT/"policy.json", load(ROOT/"pin.json"))))


if __name__ == "__main__":
    main()
