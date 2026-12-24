"""One machine's job of engine/mese/RENDER.json: python munka.py INDEX OUT_DIR
{"stills": [{name, refs, prompt, seeds, ref_size?}], "clips": [{name, image, prompt, frames, seed, like?}], "size": [w, h]}
like: [mozgas.json, shot number] of a studied video (mozgas.py): its movement is added to the prompt in words"""
import json
import os
import subprocess
import sys

H = os.path.dirname(os.path.abspath(__file__)); J = json.load(open(os.path.join(H, "..", "RENDER.json"))); i, out = int(sys.argv[1]), os.path.abspath(sys.argv[2]); os.makedirs(out, exist_ok=True)
jobs = [("s", q) for q in J.get("stills", [])] + [("c", q) for q in J.get("clips", [])]
gone = [p for q in J.get("clips", []) for p in [q["image"]] if not os.path.exists(os.path.join(H, p))] + [r for q in J.get("stills", []) for r in q["refs"] if not os.path.exists(os.path.join(H, r))]
if gone:
    sys.exit("RENDER.json names pictures that are not in the repository: " + ", ".join(sorted(set(gone))))
if i < len(jobs):
    from huggingface_hub import snapshot_download
    kind, q = jobs[i]; run = lambda a, **k: subprocess.run([sys.executable] + a, check=True, **k)
    if kind == "s":
        os.environ["REF_SIZE"] = str(q.get("ref_size", 512))
        if all(os.path.exists(f"{H}/out/{q['name']}_{s}.png") for s in q["seeds"]):
            sys.exit(0)                                         # another machine was faster
        os.environ["KLEIN"] = snapshot_download("black-forest-labs/FLUX.2-klein-4B", ignore_patterns=["flux-2-klein-4b.safetensors", "*.jpg", "*.png"])
        run([H + "/rajzolo.py", out + "/", "576", "1024"] + [str(s) for s in q["seeds"]], input=(q["name"] + "|" + ",".join(os.path.join(H, r) for r in q["refs"]) + "|" + q["prompt"] + "\n").encode())
    else:
        os.environ["WAN"] = snapshot_download("FastVideo/FastWan2.2-TI2V-5B-FullAttn-Diffusers", ignore_patterns=["*.mp4", "*.png"]); t = "/tmp/clip"; os.makedirs(t, exist_ok=True); q["image"] = os.path.join(H, q["image"])
        if q.get("like"):
            q["prompt"] += " Movement: " + json.load(open(os.path.join(H, q["like"][0])))["shots"][q["like"][1]]["words"] + "."
        json.dump([q], open(t + "/j.json", "w"))
        run([H + "/mozgato.py", t + "/j.json", t] + [str(v) for v in J.get("size", [480, 864])])
        from huggingface_hub import hf_hub_download as d
        os.environ["MESE_SR"] = d("TheGuy444/Real-ESRGAN-ONNX", "onnx/model.onnx"); d("TheGuy444/Real-ESRGAN-ONNX", "onnx/model.data"); os.environ["MESE_RIFE"] = d("t9749/rife-4.25-lite-onnx", "rife_v425lite.onnx"); n = f"{q['name']}_{q.get('seed', 1)}.mp4"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", "24", "-i", f"{t}/{q['name']}/%04d.png", "-c:v", "libx264", "-crf", "12", "-preset", "slow", "-pix_fmt", "yuv420p", f"{out}/kicsi_{n}"], check=True)
        run([H + "/utomunka.py", f"{t}/{q['name']}", q["image"], f"{out}/{n}"])
