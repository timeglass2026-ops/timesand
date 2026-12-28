"""film3d.look: render settings, camera, colour grade

The settings are the fast ones measured with meres.py on a GTX 1070: 1.3-2.1 s a picture instead of 5-9, no visible difference."""
import math

import bpy
from mathutils import Vector

from base import Nodes, animate, link


def render(w=1080, h=1920, samples=16, trace=True, blur=.45, exposure=0.0, vol=True):
    s = bpy.context.scene; r = s.render; e = s.eevee
    r.engine = "BLENDER_EEVEE"; r.resolution_x, r.resolution_y, r.resolution_percentage = w, h, 100
    e.taa_render_samples = samples
    e.use_raytracing = trace
    if trace:
        o = e.ray_tracing_options
        for k, v in (("resolution_scale", "4"), ("trace_max_roughness", .5), ("use_denoise", True), ("screen_trace_quality", .5), ("screen_trace_thickness", .35)):
            try:
                setattr(o, k, v)
            except Exception as ex:
                print("rt", k, ex)
    e.use_shadows = True; e.shadow_ray_count = 1; e.shadow_step_count = 6; e.shadow_pool_size = "1024"; e.shadow_resolution_scale = .7
    e.use_fast_gi = True; e.fast_gi_method = "GLOBAL_ILLUMINATION"; e.fast_gi_distance = 4.0
    e.volumetric_tile_size = "8"; e.volumetric_samples = 48; e.use_volumetric_shadows = True; e.volumetric_end = 60; e.volumetric_start = .5
    e.gi_diffuse_bounces = 2
    r.use_motion_blur = blur > 0; r.motion_blur_shutter = blur; e.motion_blur_steps = 1
    r.film_transparent = False
    r.image_settings.file_format = "JPEG"; r.image_settings.quality = 96
    s.view_settings.view_transform = "AgX"; s.view_settings.look = "AgX - Medium High Contrast"; s.view_settings.exposure = exposure
    r.use_persistent_data = True


def camera(path, look, lens=35, dof=None, f0=0, roll=None):
    """path, look: lists of points for every frame; lens: a number or a list; dof: (distances, f-stop)"""
    c = bpy.data.cameras.new("cam"); o = link(bpy.data.objects.new("cam", c)); bpy.context.scene.camera = o
    c.sensor_fit = "VERTICAL"; c.sensor_height = 36; c.clip_end = 300; c.clip_start = .05
    q = []
    for i, (p, l) in enumerate(zip(path, look)):
        a = (Vector(l) - Vector(p)).to_track_quat("-Z", "Y")
        if roll:
            from mathutils import Quaternion
            a = a @ Quaternion((0, 0, 1), roll[i])
        q.append(a)
    animate(o, path, q, f0=f0)
    if isinstance(lens, (int, float)):
        c.lens = lens
    else:
        from base import curve
        curve(c, "lens", 0, lens, f0)
    if dof:
        from base import curve
        c.dof.use_dof = True; c.dof.aperture_fstop = dof[1]; curve(c.dof.id_data, "dof.focus_distance", 0, dof[0], f0)
    return o
