"""Seconds per 1080x1920 frame with a moving camera and motion blur: timing.py <scene> <samples> [frames]"""
import sys, os, time; sys.path.insert(0, os.path.dirname(__file__))
import look; from kit import *
k, n, N = sys.argv[1], int(sys.argv[2]), int((sys.argv[3:] or [3])[0])
t0 = time.time(); getattr(look, k)(); build = time.time() - t0
s = bpy.context.scene; s.cycles.samples = n; s.render.use_motion_blur = True; s.render.motion_blur_shutter = .5
c = s.camera; c.keyframe_insert('location', frame=1); c.location.x += .8; c.location.z += .2; c.keyframe_insert('location', frame=20)
T = []
for f in range(8, 8 + N):
    s.frame_set(f); T.append(render(f'build/looktest/t_{k}_{n}_{f}.png'))
print(f'TIME {k} {n}spp build {build:.1f}s frames', ' '.join(f'{x:.1f}' for x in T))
