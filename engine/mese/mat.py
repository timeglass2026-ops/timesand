"""Materials of the fairy-tale world: hand-painted looking, soft, warm."""
import os

import bpy

from . import human as H

TMP = os.environ.get("MESE_TMP", "/tmp/mese")
os.makedirs(TMP, exist_ok=True)


def srgb(h):
    """'#rrggbb' or an sRGB triple -> linear"""
    if isinstance(h, str):
        h = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in h[:3])


def _new(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    return m, m.node_tree.nodes, m.node_tree.links, next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")


def setp(b, **kw):
    for k, v in kw.items():
        k = {"rough": "Roughness", "metal": "Metallic", "sss": "Subsurface Weight", "sheen": "Sheen Weight", "coat": "Coat Weight",
             "trans": "Transmission Weight", "ior": "IOR", "alpha": "Alpha", "emit": "Emission Strength", "spec": "Specular IOR Level",
             "sssr": "Subsurface Scale"}.get(k, k)
        b.inputs[k].default_value = v


def plain(name, col, rough=0.6, var=0.0, scale=6.0, bump=0.0, **kw):
    """one colour with painterly blotches ("var") and a little relief ("bump")"""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m, N, L, b = _new(name)
    c = srgb(col)
    setp(b, rough=rough, **kw)
    b.inputs["Base Color"].default_value = (*c, 1)
    if var or bump:
        tc, no = N.new("ShaderNodeTexCoord"), N.new("ShaderNodeTexNoise")
        no.inputs["Scale"].default_value = scale; no.inputs["Detail"].default_value = 5; no.inputs["Distortion"].default_value = 0.6
        L.new(tc.outputs["Object"], no.inputs["Vector"])
        if var:
            r = N.new("ShaderNodeValToRGB")
            r.color_ramp.elements[0].position, r.color_ramp.elements[1].position = 0.32, 0.68
            r.color_ramp.elements[0].color = (*[v * (1 - var) for v in c], 1)
            r.color_ramp.elements[1].color = (*[min(1, v * (1 + var)) for v in c], 1)
            L.new(no.outputs[0], r.inputs[0]); L.new(r.outputs[0], b.inputs["Base Color"])
        if bump:
            bu = N.new("ShaderNodeBump"); bu.inputs["Strength"].default_value = bump; bu.inputs["Distance"].default_value = 0.01
            L.new(no.outputs[0], bu.inputs["Height"]); L.new(bu.outputs[0], b.inputs["Normal"])
    return m


def glow(name, col, k=6.0):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m, N, L, b = _new(name)
    b.inputs["Base Color"].default_value = (*srgb(col), 1); b.inputs["Emission Color"].default_value = (*srgb(col), 1); setp(b, emit=k)
    m.cycles.emission_sampling = "NONE"                         # real lamps do the lighting; this only shines
    return m


def glass(name="glass", col="#fff6e8", rough=0.02):
    """cheap clear glass: see-through with a bright rim, no refraction noise"""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m, N, L, b = _new(name)
    out = next(n for n in N if n.type == "OUTPUT_MATERIAL")
    tr, gl, mx, lw = (N.new("ShaderNodeBsdf" + x) if x != "mix" else N.new("ShaderNodeMixShader") for x in ("Transparent", "Glossy", "mix", "Transparent"))
    N.remove(lw); lw = N.new("ShaderNodeLayerWeight"); lw.inputs[0].default_value = 0.35
    tr.inputs[0].default_value = (*[0.94 + 0.06 * v for v in srgb(col)], 1); gl.inputs["Roughness"].default_value = 0.08
    L.new(lw.outputs["Facing"], mx.inputs[0]); L.new(tr.outputs[0], mx.inputs[1]); L.new(gl.outputs[0], mx.inputs[2]); L.new(mx.outputs[0], out.inputs[0])
    return m


def _painted(path, tint=None, soft=1.0, sat=1.1, k=1.0, flat=0):
    """a photo texture turned into brush work: edges kept, pores and noise melted into flat strokes"""
    import cv2
    import numpy as np
    key = "%s_%s_%s_%s_%s_%s.png" % (os.path.basename(path).split(".")[0], "".join("%02x" % int(255 * v) for v in (tint or ())), soft, sat, k, flat)
    out = os.path.join(TMP, key)
    if not os.path.exists(out):
        im = cv2.imread(path, cv2.IMREAD_UNCHANGED)
        al = im[:, :, 3] if im.ndim == 3 and im.shape[2] == 4 else None
        c = im[:, :, :3] if im.ndim == 3 else cv2.cvtColor(im, cv2.COLOR_GRAY2BGR)
        if flat:                                               # wipe prints and logos, keep the big shapes
            c = cv2.medianBlur(c, flat)
        if soft:
            for _ in range(int(2 * soft) or 1):
                c = cv2.bilateralFilter(c, 9, 34 * soft, 9)
        f = c.astype(np.float32) / 255
        g = f.mean(2, keepdims=True)
        f = np.clip((g + (f - g) * sat) * k, 0, 1)
        if tint:
            f = np.clip(g / max(1e-3, float(np.median(g[al > 128] if al is not None else g))) * np.array(tint[::-1], np.float32) * 0.9, 0, 1)
        c = (f * 255).astype(np.uint8)
        cv2.imwrite(out, np.dstack([c, al]) if al is not None else c)
    return out


def tex(name, file, normal=None, tint=None, soft=1.0, sat=1.1, k=1.0, rough=0.7, alpha=False, flat=0, **kw):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m, N, L, b = _new(name)
    d = os.path.join(H.DATA, "textures")
    t = N.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(_painted(os.path.join(d, file), tint, soft, sat, k, flat), check_existing=True)
    L.new(t.outputs["Color"], b.inputs["Base Color"]); setp(b, rough=rough, **kw)
    if alpha:
        L.new(t.outputs["Alpha"], b.inputs["Alpha"])
    if normal and os.path.exists(os.path.join(d, normal)):
        n = N.new("ShaderNodeTexImage"); n.image = bpy.data.images.load(os.path.join(d, normal), check_existing=True); n.image.colorspace_settings.name = "Non-Color"
        nm = N.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = 0.8
        L.new(n.outputs["Color"], nm.inputs["Color"]); L.new(nm.outputs[0], b.inputs["Normal"])
    return m


def srgb_id(h):
    return tuple(int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)) if isinstance(h, str) else h
