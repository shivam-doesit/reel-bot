"""Renders one scene of a blocky character as PNG frames. Run headless:
blender -b -P blender_scene.py -- config.json frames_dir"""
import bpy, sys, json, math, random, os

cfg = json.load(open(sys.argv[sys.argv.index("--") + 1]))
out = sys.argv[sys.argv.index("--") + 2]
FPS, N = cfg["fps"], cfg["frames"]
random.seed(cfg["seed"])

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = "BLENDER_WORKBENCH"   # fast, flat cartoon look, works on CPU-only servers
sc.render.resolution_x, sc.render.resolution_y = cfg["w"], cfg["h"]
sc.render.resolution_percentage = 100
sc.render.image_settings.file_format = "PNG"
sc.view_settings.view_transform = "Standard"
sc.display.render_aa = "8"
sh = sc.display.shading
sh.light, sh.color_type = "STUDIO", "OBJECT"
sh.show_object_outline = True
sh.show_shadows = True

SKY = {"grass": (0.45, 0.75, 1.0), "obby": (0.55, 0.35, 0.95), "lava": (0.15, 0.05, 0.08), "city": (0.95, 0.65, 0.4)}
sc.world = bpy.data.worlds.new("w")
sc.world.color = SKY[cfg["map"]]

def link(o): sc.collection.objects.link(o); return o
def empty(parent=None, loc=(0, 0, 0)):
    e = link(bpy.data.objects.new("e", None)); e.location = loc
    if parent: e.parent = parent
    return e
def box(size, loc, color, parent=None):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.object; o.scale = size; o.color = (*color, 1)
    if parent: o.parent = parent; o.location = loc
    return o

# ---------- character ----------
hc = tuple(cfg["color"]); skin = (1.0, 0.82, 0.3); dark = (0.05, 0.05, 0.05)
root = empty()
def limb(x, z, w, h, color):
    p = empty(root, (x, 0, z)); box((w, w, h), (0, 0, -h / 2), color, p); return p
legL, legR = limb(-0.2, 0.9, 0.36, 0.9, (0.2, 0.25, 0.6)), limb(0.2, 0.9, 0.36, 0.9, (0.2, 0.25, 0.6))
armL, armR = limb(-0.58, 1.85, 0.3, 0.9, skin), limb(0.58, 1.85, 0.3, 0.9, skin)
box((0.8, 0.4, 1.0), (0, 0, 1.4), hc, root)
head = empty(root, (0, 0, 2.25)); box((0.7, 0.7, 0.7), (0, 0, 0), skin, head)
box((0.1, 0.05, 0.1), (-0.15, 0.36, 0.08), dark, head); box((0.1, 0.05, 0.1), (0.15, 0.36, 0.08), dark, head)
box((0.3, 0.05, 0.06), (0, 0.36, -0.15), dark, head)

# ---------- world ----------
m = cfg["map"]
R = random.random
def rc(): return (0.3 + 0.7 * R(), 0.3 + 0.7 * R(), 0.3 + 0.7 * R())
if m == "grass":
    box((60, 400, 1), (0, 150, -0.5), (0.3, 0.7, 0.25))
    for _ in range(70):
        x = random.choice([-1, 1]) * (3 + 10 * R()); y = -10 + 130 * R()
        box((0.6, 0.6, 2), (x, y, 1), (0.45, 0.28, 0.12)); box((2.2, 2.2, 2), (x, y, 3), (0.15, 0.55 + 0.2 * R(), 0.2))
elif m == "obby":
    for k in range(70):
        box((6, 4, 1), (0, k * 4 - 8, -0.5), rc())
    for _ in range(60):
        s = 1 + 2 * R(); box((s, s, s), (random.choice([-1, 1]) * (5 + 9 * R()), -10 + 130 * R(), 1 + 5 * R()), rc())
elif m == "lava":
    box((80, 400, 1), (0, 150, -1.4), (1.0, 0.35, 0.05))
    box((7, 400, 1), (0, 150, -0.5), (0.35, 0.33, 0.33))
    for _ in range(50):
        s = 1 + 2 * R(); box((s, s, s * 1.5), (random.choice([-1, 1]) * (5 + 10 * R()), -10 + 130 * R(), s * 0.5), (0.25, 0.22, 0.22))
else:  # city
    box((60, 400, 1), (0, 150, -0.5), (0.25, 0.25, 0.28))
    for _ in range(60):
        h = 5 + 20 * R(); box((3 + 3 * R(), 3 + 3 * R(), h), (random.choice([-1, 1]) * (6 + 8 * R()), -10 + 130 * R(), h / 2), rc())

# ---------- camera ----------
cd = bpy.data.cameras.new("c"); cd.lens = 28
cam = link(bpy.data.objects.new("c", cd)); sc.camera = cam
tgt = empty(); tc = cam.constraints.new("TRACK_TO")
tc.target, tc.track_axis, tc.up_axis = tgt, "TRACK_NEGATIVE_Z", "UP_Y"

# ---------- animation ----------
def pose(t):
    v = 0; z = 0; spin = 0; lean = 0
    la = ra = ll = rl = 0.0; ay = 0.0
    if cfg["action"] in ("walk", "run"):
        run_ = cfg["action"] == "run"; v = 5 if run_ else 2
        ph = math.sin(t * 2 * math.pi * (2.2 if run_ else 1.4)); amp = 1.0 if run_ else 0.7
        ll, rl, la, ra = ph * amp, -ph * amp, -ph * amp, ph * amp
        z = abs(ph) * (0.15 if run_ else 0.05); lean = -0.15 if run_ else 0
    elif cfg["action"] == "jump":
        v = 2; j = abs(math.sin(math.pi * t * 1.2)); z = j * 1.4
        la = ra = -2.6 * j; ll, rl = 0.4 * j, -0.4 * j
    elif cfg["action"] == "wave":
        ra = -2.9; ay = math.sin(t * 10) * 0.5
    elif cfg["action"] == "dance":
        s = math.sin(t * 2 * math.pi * 2); z = abs(s) * 0.3; spin = t * 2.0
        la, ra = -1.5 + 1.4 * s, -1.5 - 1.4 * s; ll, rl = 0.4 * s, -0.4 * s
    elif cfg["action"] == "fall":
        p = min(t / 1.2, 1.0); v = 2 if t < 1.0 else 0; lean = -p * math.pi / 2; z = p * 0.2
        la = ra = -p * 1.2; ll, rl = p * 0.3, -p * 0.3
    else:  # idle
        la = ra = math.sin(t * 2) * 0.1; z = (math.sin(t * 3) + 1) * 0.03
    y = v * min(t, 1.0) if cfg["action"] == "fall" else v * t
    root.location = (0, y, z); root.rotation_euler = (lean, 0, spin)
    legL.rotation_euler.x, legR.rotation_euler.x = ll, rl
    armL.rotation_euler.x, armR.rotation_euler.x = la, ra; armR.rotation_euler.y = ay
    head.rotation_euler.z = math.sin(t * 2) * 0.1
    tgt.location = (0, y, 1.4)
    cam.location = (4.5, y - 6.5, 3.5)

os.makedirs(out, exist_ok=True)
for f in range(N):
    pose(f / FPS)
    sc.render.filepath = os.path.join(out, f"{f:04d}.png")
    bpy.ops.render.render(write_still=True)
