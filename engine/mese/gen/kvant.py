"""Makes the 4-bit file of a drawing expert straight from the net (nothing big is stored): the published weights + a few-step LoRA, merged,
then packed in the layout of an existing 4-bit file.
python kvant.py TEMPLATE.safetensors OUT.safetensors REPO:FILE [LORA_REPO:FILE] [STRENGTH]"""
import json
import os
import struct
import sys
import time
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import requests
import torch

torch.set_grad_enabled(False)
DT = {"BF16": torch.bfloat16, "F16": torch.float16, "F32": torch.float32}
NAMES = {"patch_embedding_proj": "patch_embedding", "time_embedding_0": "time_embedding.0", "time_embedding_1": "time_embedding.2",
         "text_embedding_0": "text_embedding.0", "text_embedding_1": "text_embedding.2", "time_projection": "time_projection.1"}


class Net:
    """tensors of a safetensors file on Hugging Face, read one by one"""
    def __init__(s, spec):
        repo, file = spec.split(":")
        s.u = f"https://huggingface.co/{repo}/resolve/main/{file}"
        n = struct.unpack("<Q", s.get(0, 8))[0]
        s.h, s.o = json.loads(s.get(8, 8 + n)), 8 + n

    def get(s, a, b):
        for k in range(60):                               # up to about an hour without a net
            try:
                r = requests.get(s.u, headers={"Range": f"bytes={a}-{b - 1}"}, timeout=120)
                if r.status_code == 206 and len(r.content) == b - a:
                    return r.content
            except requests.RequestException:
                pass
            time.sleep(min(60, 1 + 2 * k))
        raise OSError(s.u)

    def __call__(s, k):
        v = s.h[k]
        return torch.frombuffer(bytearray(s.get(s.o + v["data_offsets"][0], s.o + v["data_offsets"][1])), dtype=DT[v["dtype"]]).reshape(v["shape"]).float()


def pack(w):
    """groups of 64: scale and bias so that the larger end and zero are exact, 16 levels"""
    g = w.view(w.shape[0], -1, 64)
    lo, hi = g.amin(-1), g.amax(-1)
    low = lo.abs() > hi.abs()
    sc = ((hi - lo) / 15).clamp(min=1e-7)
    sc = torch.where(low, sc, -sc)
    ed = torch.where(low, lo, hi)
    q0 = torch.round(ed / sc)
    sc = torch.where(q0 != 0, ed / torch.where(q0 != 0, q0, 1), sc).to(torch.bfloat16)
    bi = torch.where(q0 != 0, ed, 0).to(torch.bfloat16)
    q = torch.round((g - bi.float()[..., None]) / sc.float()[..., None]).clamp(0, 15).to(torch.uint8)
    return (q[..., ::2] | (q[..., 1::2] << 4)).flatten(1), sc, bi


def main():
    tpl, out, base = sys.argv[1:4]
    B, L, s = Net(base), Net(sys.argv[4]) if len(sys.argv) > 4 and sys.argv[4] != "-" else None, float(sys.argv[5]) if len(sys.argv) > 5 else 1.0
    with open(tpl, "rb") as f:
        n = struct.unpack("<Q", f.read(8))[0]
        raw = f.read(n)
    h = json.loads(raw)
    h.pop("__metadata__", None)
    o = 8 + n
    jr = out + ".done"                                    # what is ready already: a stopped run goes on from here
    old = set(open(jr).read().split()) if os.path.exists(jr) and os.path.exists(out) else set()
    m = np.memmap(out, np.uint8, "r+" if old else "w+", shape=(o + max(v["data_offsets"][1] for v in h.values()),))
    m[:o] = np.frombuffer(struct.pack("<Q", n) + raw, np.uint8)

    def name(k):
        for a, b in NAMES.items():
            if k.startswith(a + "."):
                return b + k[len(a):]
        return k.replace(".fc1.", ".0.").replace(".fc2.", ".2.")

    def put(k, x):
        a, b = h[k]["data_offsets"]
        x = x.contiguous().flatten()
        x = (x if x.dtype == torch.uint8 else x.view(torch.uint8)).numpy()
        assert len(x) == b - a, (k, len(x), b - a)
        m[o + a:o + b] = x

    def one(k):
        r = name(k)
        w = B(r)
        if L:
            p, t = "diffusion_model." + r.rsplit(".", 1)[0], r.rsplit(".", 1)[1]
            if t == "weight" and p + ".lora_down.weight" in L.h:
                d = L(p + ".lora_down.weight")
                al = float(L(p + ".alpha").flatten()[0]) / d.shape[0] if p + ".alpha" in L.h else 1.0
                w += s * al * (L(p + ".lora_up.weight") @ d)
            for q in ({"weight": ".diff", "bias": ".diff_b", "modulation": ".diff_m"}[t],):
                if p + q in L.h:
                    w += s * L(p + q).view_as(w)
        if k[:-7] + ".scales" in h and k.endswith(".weight"):
            for u, x in zip((".weight", ".scales", ".biases"), pack(w)):
                put(k[:-7] + u, x)
        else:
            put(k, w.reshape(h[k]["shape"]).to(DT[h[k]["dtype"]]))
        return k

    t = time.time()
    ks = [k for k in h if not k.endswith((".scales", ".biases"))]
    with open(tpl, "rb") as f:                            # things that are not weights (tables)
        for k in [k for k in ks if name(k) not in B.h]:
            a, b = h[k]["data_offsets"]
            f.seek(o + a)
            m[o + a:o + b] = np.frombuffer(f.read(b - a), np.uint8)
            ks.remove(k)
            print("copied", k)
    ks = [k for k in ks if k not in old]
    with ThreadPoolExecutor(6) as ex, open(jr, "a") as j:
        for i, k in enumerate(ex.map(one, ks)):
            j.write(k + "\n")
            if i % 20 == 0:
                m.flush()
                j.flush()
            if i % 150 == 0:
                print(i, len(ks), k, round(time.time() - t), flush=True)
    m.flush()
    os.remove(jr)
    print("ready", round(time.time() - t))


if __name__ == "__main__":
    main()
