"""Hand-drawn animation from one still (or a first and a last one), on the CPU: AnimeGen I2V A14B Lightning (Apache 2.0, int4), 4 steps.
Every frame is redrawn, the whole body moves. The two experts are read block by block, so 16 GB of memory is enough.
With an NVIDIA card: DEV=cuda. As many blocks stay on the card as fit (all of them need about 9 GB), the rest come from the disk
in every step, so an 8 GB card is enough with an SSD. HOLD=n sets the number of blocks by hand; TILE=1 decodes in tiles.
python rajzfilm.py JOBS.json OUT_DIR      JOBS.json: [{name, image, text, frames (4n+1, 16 a second), w, h, seed, last?, after? (folder of the clip it goes on from), till?, blur?, pace?}]; text: e_<text>.pt"""
import ctypes
import gc
import json
import math
import os
import struct
import subprocess
import sys
import time

import numpy as np
import torch
import torch.nn.functional as F
from PIL import Image

torch.set_num_threads(4)
torch.set_grad_enabled(False)
D = os.environ.get("AG", "/tmp/ag")
HIGH, LOW = os.environ.get("HIGH", "high_noise_model"), os.environ.get("LOW", "low_noise_model")
DEV = os.environ.get("DEV", "cpu")
BF = torch.bfloat16                                       # cards before 2020 (GTX 10, RTX 20) only do the other half precision fast
if DEV.startswith("cuda") and torch.cuda.get_device_capability()[0] < 8 or os.environ.get("FP16"):
    BF = torch.float16
SIG = [1.0, .9375, .8333, .625]                           # Lightning: two steps with each expert (the first one draws above .875)
DIM, HEADS = 5120, 40
ROOM = float(os.environ.get("ROOM", 2.8))                 # GB left free on the card for the picture itself
KIND = {"U32": torch.uint32, "BF16": torch.bfloat16, "F16": torch.float16, "F32": torch.float32, "U8": torch.uint8}


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


_U = []


def unpacker():
    if not _U:
        so = D + "/kibont.so"
        if not os.path.exists(so):
            subprocess.run(["gcc", "-O3", "-march=native", "-fopenmp", "-shared", "-fPIC", os.path.join(os.path.dirname(os.path.abspath(__file__)), "kibont.c"), "-o", so], check=True)
        _U.append(ctypes.CDLL(so))
    return _U[0]


class Expert:
    """the file of one expert; weights are unpacked from 4 bits when a block needs them"""
    def __init__(s, path):
        s.f = open(path, "rb", buffering=0)               # plain reads: a memory map reads this big file ten times slower
        n = struct.unpack("<Q", s.f.read(8))[0]
        s.h, s.o = json.loads(s.f.read(n)), 8 + n
        s.keys = set(s.h) - {"__metadata__"}
        s.card = {}
        s.hold = int(os.environ.get("HOLD", 40))
        if DEV.startswith("cuda") and "HOLD" not in os.environ:
            one = sum(b - a for k in s.keys if k.startswith("blocks.0.") for a, b in [s.h[k]["data_offsets"]])
            s.hold = max(0, min(40, int((torch.cuda.mem_get_info()[0] - ROOM * 1e9) / one)))
            log("blocks kept on the card:", s.hold)

    def read(s, k):
        v = s.h[k]
        a, b = v["data_offsets"]
        buf = torch.empty(b - a, dtype=torch.uint8)
        m, i = memoryview(buf.numpy()), 0
        s.f.seek(s.o + a)
        while i < b - a:
            i += s.f.readinto(m[i:])
        return buf.view(KIND[v["dtype"]]).view(v["shape"])

    def t(s, k):
        if DEV == "cpu":
            return s.read(k)
        if k in s.card:
            return s.card[k]
        x = s.read(k).to(DEV)
        if not k.startswith("blocks.") or int(k.split(".")[1]) < s.hold:
            s.card[k] = x
        return x

    def w(s, k):
        if k + ".scales" not in s.keys:
            return s.t(k + ".weight").to(BF)
        if DEV != "cpu":
            q = s.t(k + ".weight").view(torch.uint8).view(*s.t(k + ".scales").shape, 32)
            q = torch.stack([q & 15, q >> 4], -1).flatten(-2).float()
            return (q * s.t(k + ".scales")[..., None].float() + s.t(k + ".biases")[..., None].float()).to(BF).flatten(1)
        q, a, b = s.t(k + ".weight"), s.t(k + ".scales").contiguous(), s.t(k + ".biases").contiguous()
        o = torch.empty(a.shape[0], a.shape[1] * 64, dtype=BF)
        unpacker().kibont(*(ctypes.c_void_p(x.data_ptr()) for x in (q, a, b, o)), ctypes.c_long(a.shape[0]), ctypes.c_long(a.shape[1]))
        return o

    def lin(s, x, k):
        return F.linear(x, s.w(k), s.t(k + ".bias").to(BF))


def rms(x, w):
    y = x.float()
    return (y * torch.rsqrt(y.pow(2).mean(-1, keepdim=True) + 1e-6) * w.float()).to(BF)


def rope(f, h, w, at=None):
    d = DIM // HEADS
    ax = []
    for n, m in ((f, d - 4 * (d // 6)), (h, 2 * (d // 6)), (w, 2 * (d // 6))):
        a = torch.outer(torch.arange(n, dtype=torch.float64) if at is None or n != f or ax else at, 1 / 10000 ** (torch.arange(0, m, 2, dtype=torch.float64) / m))
        ax.append(torch.polar(torch.ones_like(a), a).to(torch.complex64))
    return torch.cat([ax[0][:, None, None].expand(f, h, w, -1), ax[1][None, :, None].expand(f, h, w, -1),
                      ax[2][None, None].expand(f, h, w, -1)], -1).reshape(f * h * w, -1)


def turn(x, r):
    c = torch.view_as_complex(x.float().reshape(*x.shape[:-1], -1, 2))
    return torch.view_as_real(c * r).flatten(-2).to(BF)


def split(x):
    return x.view(x.shape[0], HEADS, -1).transpose(0, 1)


def attend(q, k, v):
    return F.scaled_dot_product_attention(q[None], k[None], v[None])[0].transpose(0, 1).reshape(q.shape[1], DIM)


def model(e, x, sigma, text, at=None):
    """x: 36 x F x H x W latents -> 16 x F x H x W velocity"""
    c, f, h, w = x.shape
    x, text = x.to(DEV), text.to(DEV)
    h2, w2 = h // 2, w // 2
    y = x.view(c, f, h2, 2, w2, 2).permute(1, 2, 4, 0, 3, 5).reshape(f * h2 * w2, c * 4).to(BF)
    y = e.lin(y, "patch_embedding_proj")
    a = sigma * 1000 * torch.pow(10000, -torch.arange(128, dtype=torch.float64) / 128)
    t = torch.cat([a.cos(), a.sin()]).to(DEV, BF)[None]
    t = e.lin(F.silu(e.lin(t, "time_embedding_0")), "time_embedding_1")
    t6 = e.lin(F.silu(t), "time_projection").view(6, DIM).float()
    ctx = torch.zeros(512, 4096, dtype=BF, device=DEV)
    ctx[:len(text)] = text
    ctx = e.lin(F.gelu(e.lin(ctx, "text_embedding_0"), approximate="tanh"), "text_embedding_1")
    r = rope(f, h2, w2, at).to(DEV)
    ln = lambda z: F.layer_norm(z.float(), (DIM,), eps=1e-6)
    for i in range(40):
        b = f"blocks.{i}."
        m = (e.t(b + "modulation").float()[0] + t6)
        z = (ln(y) * (1 + m[1]) + m[0]).to(BF)
        q = turn(split(rms(e.lin(z, b + "self_attn.q"), e.t(b + "self_attn.norm_q.weight"))), r)
        k = turn(split(rms(e.lin(z, b + "self_attn.k"), e.t(b + "self_attn.norm_k.weight"))), r)
        v = split(e.lin(z, b + "self_attn.v"))
        y = y + (e.lin(attend(q, k, v), b + "self_attn.o").float() * m[2]).to(BF)
        z = (F.layer_norm(y.float(), (DIM,), e.t(b + "norm3.weight").float(), e.t(b + "norm3.bias").float(), 1e-6)).to(BF)
        q = split(rms(e.lin(z, b + "cross_attn.q"), e.t(b + "cross_attn.norm_q.weight")))
        k = split(rms(e.lin(ctx, b + "cross_attn.k"), e.t(b + "cross_attn.norm_k.weight")))
        v = split(e.lin(ctx, b + "cross_attn.v"))
        y = y + e.lin(attend(q, k, v), b + "cross_attn.o")
        z = (ln(y) * (1 + m[4]) + m[3]).to(BF)
        z = F.gelu(e.lin(z, b + "ffn.fc1"), approximate="tanh")
        y = y + (e.lin(z, b + "ffn.fc2").float() * m[5]).to(BF)
        if i in (0, 9, 19, 29):
            log("  block", i)
    m = e.t("head.modulation").float()[0] + t.float()
    y = e.lin((ln(y) * (1 + m[1]) + m[0]).to(BF), "head.head").float()
    return y.view(f, h2, w2, 2, 2, 16).permute(5, 0, 1, 3, 2, 4).reshape(16, f, h, w).cpu()


def main():
    from diffusers import AutoencoderKLWan
    jobs, out = json.load(open(sys.argv[1])), sys.argv[2]
    os.makedirs(out, exist_ok=True)
    todo = [j for j in jobs if not os.path.exists(f"{out}/{j['name']}.pt")]
    vae = AutoencoderKLWan.from_pretrained(D + "/vae", torch_dtype=BF).to(DEV)
    if DEV.startswith("cuda") and os.environ.get("TILE", "1") == "1" and torch.cuda.mem_get_info()[0] < 12e9:
        vae.enable_tiling()
    mean, std = (torch.tensor(v).view(16, 1, 1, 1) for v in (vae.config.latents_mean, vae.config.latents_std))
    pic = lambda p, w, h, b=1: torch.from_numpy(np.array(Image.open(p).convert("RGB").resize((w, h), 3).resize((int(w * b), int(h * b)), 4).resize((w, h), 3))).permute(2, 0, 1).float() / 127.5 - 1
    for j in todo:
        n, w, h = j["frames"], j["w"], j["h"]
        v = torch.zeros(3, n, h, w)
        v[:, 0] = pic(j["image"], w, h)
        mk = torch.zeros(n + 3)
        mk[:4] = 1
        if j.get("after"):                               # goes on from the last frames of an earlier clip: the movement never stops
            ks = sorted(os.listdir(j["after"]))[-5 if not j.get("till") else j["till"] - 5:][:5]
            for i, q in enumerate(ks):
                v[:, i] = pic(j["after"] + "/" + q, w, h)
            mk[:8] = 1
        if j.get("last"):
            v[:, -1] = pic(j["last"], w, h)
            mk[-1] = 1
        a = time.time()
        lat = lambda u: (vae.encode(u[None].to(DEV, BF)).latent_dist.mode()[0].float().cpu() - mean) / std
        many = lambda u: lat(u) if n <= 25 or j.get("last") else (lambda q: torch.cat([q, q[:, -1:].expand(-1, (n - 25) // 4, -1, -1)], 1))(lat(u[:, :25]))      # empty frames all look the same after a while
        z = many(v)
        fl = z.shape[1]
        end = z[:, -1].clone()
        soft = v.clone()
        if j.get("blur"):
            soft[:, 0] = pic(j["image"], w, h, j.get("blur", 1))
        soft = many(soft) if j.get("blur") else z
        # the few-step model likes to stand still at the start: push the "empty" frames further from the first one
        k = j.get("kick", 1.0)
        o = 2 if j.get("after") else 1
        gap = z[:, o:] - z[:, :1]
        mid = gap.mean((0, 2, 3), keepdim=True)
        z = torch.cat([z[:, :o], (z[:, :1] + (gap - mid) * k + mid).clamp(-6, 6)], 1)
        if j.get("last"):
            z[:, -1] = end
        # blur: seen blurred in the very first step the figure starts to move at once, but the lines get soft
        j["y0"] = torch.cat([mk.view(fl, 4).T[:, :, None, None].expand(4, fl, h // 8, w // 8), soft])
        j["y"] = torch.cat([mk.view(fl, 4).T[:, :, None, None].expand(4, fl, h // 8, w // 8), z])
        j["x"] = torch.randn(z.shape, generator=torch.Generator().manual_seed(j.get("seed", 1)))
        log(j["name"], "encoded", tuple(z.shape), round(time.time() - a))
    del vae
    gc.collect()
    for file, high in ((HIGH, True), (LOW, False)):
        e = Expert(f"{D}/{file}.safetensors")
        for j in todo:
            half = f"{out}/{j['name']}.half.pt"           # the first half of the work is kept too
            if high and os.path.exists(half):
                j["x"] = torch.load(half)
                continue
            tx = torch.load(f"{D}/e_{j['text']}.pt").to(BF)
            sig = j.get("sig", SIG) + [0.0]
            for i in range(len(sig) - 1):
                if (sig[i] >= .875) != high:
                    continue
                a = time.time()
                v = model(e, torch.cat([j["x"], j["y" if i else "y0"]]), sig[i], tx, torch.arange(j["x"].shape[1], dtype=torch.float64) * (j.get("pace", 1.0) if high else 1.0))
                j["x"] = j["x"] + (sig[i + 1] - sig[i]) * v
                log(j["name"], "step", i, round(time.time() - a))
            if high:
                torch.save(j["x"], half)
            else:                                         # kept at once: a restart must not cost a finished clip
                torch.save(j["x"], f"{out}/{j['name']}.pt")
                if os.path.exists(half):
                    os.remove(half)
        del e
        gc.collect()
        if DEV != "cpu":
            torch.cuda.empty_cache()
    for j in todo:
        torch.save(j["x"], f"{out}/{j['name']}.pt")
    vae = AutoencoderKLWan.from_pretrained(D + "/vae", torch_dtype=BF).to(DEV)
    if DEV.startswith("cuda") and os.environ.get("TILE", "1") == "1" and torch.cuda.mem_get_info()[0] < 12e9:
        vae.enable_tiling()
    for j in todo:
        a, d = time.time(), f"{out}/{j['name']}"
        v = vae.decode((j["x"] * std + mean)[None].to(DEV, BF)).sample[0].float().cpu()
        os.makedirs(d, exist_ok=True)
        for i in range(v.shape[1]):
            Image.fromarray(((v[:, i].permute(1, 2, 0).clamp(-1, 1) + 1) * 127.5).round().to(torch.uint8).numpy()).save(f"{d}/{i:04d}.png", compress_level=1)
        log(j["name"], "decoded", round(time.time() - a))


if __name__ == "__main__":
    main()
