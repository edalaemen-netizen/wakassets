"""Blender MOTION REFERENCES for generated video: the movement is designed in Blender, the look comes from the real photos.

Workflow (universal: any person, any object, any trip):
  1. For every generated shot, write a motion spec: who/what moves (a grey proxy: mannequin, board, boat, ...),
     the action, the camera move, framing, duration, fps, aspect.
  2. This script turns the spec into a self-contained Blender script (blender -b -P MRxx_blender.py, or the pip `bpy`
     module) that builds a neutral grey "clay" blockout: proxy + checker floor + parallax posts + camera, keys every
     frame, and renders MRxx_motion.mp4 (720p, no textures, no text). The video is a MOTION REFERENCE ONLY.
  3. The motion video goes to Higgsfield with the real reference image(s): the proxy is replaced by the person or object,
     and the result keeps the photo's identity, place and light.

Routes (checked with models_explore; re-check limits before a run):
  kling_motion_control  motion_control tool (Kling 3.0): 1 character still + motion video; no prompt;
                        scene_control "image" keeps the photo's place. Default for ONE approved person.
  genjutsu_motion       generate_video model hf_mult_motion_control: 1-49 subject images + 1 motion video. 2+ people.
  seedance_omni         generate_video model seedance_2_5 mode omni_reference: start_image and/or image_references +
                        video_references (the Blender clip) + a prompt. Camera-only moves on place photos, missing shots.
  genjutsu_replace      generate_video model hf_mult_replace_object: replaces the proxy in the video with the reference;
                        EVERYTHING ELSE in the video stays, so it needs plate mode (the real photo as the backdrop),
                        4-30 s, and only small camera moves (the plate is flat).

Rules: never invent the place (the backdrop/look always comes from the user's photos); people need the same consent,
approval and identification as any animation (animation_guard.check_people); names never leave this machine
("Person A"); people only get face-safe camera moves; physically plausible motion only (planted feet, real speeds,
joint limits); the subject stays inside the frame (checked every frame before any upload); nothing paid runs before
the credit estimate is approved.

Usage:
  python3 motion_reference.py actions                         # list actions, proxies, camera moves, routes
  python3 motion_reference.py build --spec spec.json --out DIR  # one spec (or a list) -> scripts + QA + cards
  python3 motion_reference.py auto --story STORY --production PROD [--brief brief.json]  # specs for every generation
  python3 motion_reference.py check --ref MR01_motion.mp4 --result clip.mp4   # camera-motion match (aid to the gate)
"""
import argparse, json, math, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import animation_guard as AG  # noqa: E402

FPS_DEFAULT, MIN_DUR, MAX_DUR = 24, 4.0, 30.0
RES = {"9:16": (720, 1280), "16:9": (1280, 720), "1:1": (960, 960), "4:5": (864, 1080)}
SENSOR_H = 24.0  # mm, sensor_fit VERTICAL: vertical FOV = 2 atan(12 / lens)

# ------------------------------------------------------------------ routes
ROUTES = {
    "kling_motion_control": {
        "tool": "motion_control", "model": "Kling 3.0 Motion Control", "prompt": False, "max_subjects": 1,
        "needs": "one approved still of the person (same framing as the motion video) + the motion video",
        "params": lambda img, vid, spec: {"params": {"image_id": "{{media:%s}}" % img[0],
                                                     "motion_video_id": "{{media:%s}}" % vid,
                                                     "resolution": "1080p", "scene_control": "image"}}},
    "genjutsu_motion": {
        "tool": "generate_video", "model": "hf_mult_motion_control", "prompt": False, "max_subjects": 49,
        "needs": "approved stills of every subject + the motion video (one proxy per subject, left to right)",
        "params": lambda img, vid, spec: {"model": "hf_mult_motion_control", "resolution": "1080p", "medias":
                                          [{"role": "image_references", "value": "{{media:%s}}" % i} for i in img]
                                          + [{"role": "video_references", "value": "{{media:%s}}" % vid}]}},
    "seedance_omni": {
        "tool": "generate_video", "model": "seedance_2_5", "prompt": True, "max_subjects": 4,
        "needs": "start image and/or reference images + the motion video + the prompt below",
        "params": lambda img, vid, spec: {"model": "seedance_2_5", "mode": "omni_reference", "resolution": "1080p",
                                          "generate_audio": False, "aspect_ratio": spec["aspect"],
                                          "duration": int(round(spec["duration"])), "medias": (
                                              [{"role": "start_image", "value": "{{media:%s}}" % spec["start_image"]}]
                                              if spec.get("start_image") else []) +
                                          [{"role": "image_references", "value": "{{media:%s}}" % i} for i in img
                                           if i != spec.get("start_image")]
                                          + [{"role": "video_references", "value": "{{media:%s}}" % vid}]}},
    "genjutsu_replace": {
        "tool": "generate_video", "model": "hf_mult_replace_object", "prompt": False, "max_subjects": 30,
        "needs": "plate-mode motion video (real photo as backdrop, 4-30 s) + reference images of the replacement",
        "params": lambda img, vid, spec: {"model": "hf_mult_replace_object", "resolution": "1080p", "medias":
                                          [{"role": "image_references", "value": "{{media:%s}}" % i} for i in img]
                                          + [{"role": "video_references", "value": "{{media:%s}}" % vid}]}},
}

# ------------------------------------------------------------------ proxies
PERSON = "mannequin"
OBJECTS = {  # name: (size x, y, z in metres, shape, default motion)
    "box": ((0.6, 0.6, 0.6), "box", "float_bob"), "sphere": ((0.5, 0.5, 0.5), "sphere", "fall_drop"),
    "board": ((0.55, 2.1, 0.08), "box", "glide"), "boat": ((1.6, 4.5, 0.7), "boat", "glide"),
    "kayak": ((0.7, 3.6, 0.35), "boat", "glide"), "drone": ((0.45, 0.45, 0.12), "box", "fly_arc"),
    "capsule": ((0.5, 0.5, 1.6), "capsule", "spin_object"), "bird": ((0.6, 0.3, 0.15), "box", "fly_arc"),
}

# ------------------------------------------------------------------ actions (people)
ACTIONS = {  # name: (description, framing default, environment, locomotion)
    "stand_idle": ("standing, breathing, small weight shift", "medium", "ground", False),
    "look_around": ("standing, head turns slowly left and right taking in the view", "medium", "ground", False),
    "walk": ("natural walk, planted feet", "full", "ground", True),
    "run": ("light run, arms bent", "full", "ground", True),
    "follow_me": ("walks away, turns the head back and reaches the right hand back toward the camera", "full",
                  "ground", True),
    "jump": ("crouch, jump straight up with arms swinging up, land softly", "full", "ground", False),
    "spin_twirl": ("one slow full turn on the spot with arms out", "full", "ground", False),
    "arms_up": ("raises both arms overhead in celebration, small bounce", "medium", "ground", False),
    "wave": ("waves the right hand toward the camera", "medium", "ground", False),
    "sit_down": ("sits down on a low wall / bench", "full", "ground", False),
    "lie_relax": ("lying on the back (hammock, lounger, sand), breathing, gentle sway", "full", "lying", False),
    "dive": ("dives forward from an edge into the water", "full", "water_edge", False),
    "swim_float": ("floating face down at the surface (snorkel), flutter kick, slow drift", "full", "water", True),
}
OBJECT_ACTIONS = {
    "glide": "moves forward along a straight line with a gentle roll (boat, board, kayak)",
    "float_bob": "floats in place, bobbing and rolling on small waves",
    "spin_object": "one slow full turn in place",
    "fall_drop": "drops from 3 m under gravity and settles with a small bounce",
    "fly_arc": "flies a rising arc while banking (drone, bird)",
}
# keyword -> action, for vision notes ("action" text written by Claude after looking at the photo)
ACTION_WORDS = [("snorkel", "swim_float"), ("swim", "swim_float"), ("float", "swim_float"), ("dive", "dive"),
                ("jump", "jump"), ("run", "run"), ("walk", "walk"), ("stroll", "walk"), ("wave", "wave"),
                ("spin", "spin_twirl"), ("twirl", "spin_twirl"), ("cheer", "arms_up"), ("celebrat", "arms_up"),
                ("arms up", "arms_up"), ("hammock", "lie_relax"), ("lying", "lie_relax"), ("lies", "lie_relax"),
                ("sit", "sit_down"), ("look", "look_around"), ("laugh", "stand_idle"), ("smil", "stand_idle")]

# ------------------------------------------------------------------ camera moves (names = creative_engine.CAMERA)
CAMERA = {
    "static": "tripod: fixed position, pans to keep the subject framed",
    "push-in": "slow dolly toward the subject", "pull-out": "dolly back revealing the surroundings",
    "orbit": "arc around the subject", "crane up": "rises while keeping the subject framed",
    "crane down": "descends to eye level", "tilt reveal": "fixed position, tilts up from the ground to the subject",
    "2.5D parallax": "small lateral dolly (parallax)", "drone-style rise": "rises high and back, looking down",
    "low-angle tracking": "low camera tracking alongside the subject", "gimbal glide": "smooth lateral glide",
    "handheld shake": "subtle handheld drift", "FPV dive": "fast dive from high behind down to the subject",
    "slider move": "slow lateral slider move", "rack focus": "static (the focus pull is done in the prompt / edit)",
    "reveal from behind an object": "lateral move past a foreground pillar", "top-down": "overhead, slow rotation",
    "Dutch tilt": "slow roll into a tilted frame", "slow-motion float": "slow drift; the action plays at half speed",
    "whip pan": "holds, then whips 70 degrees sideways at the end", "dolly zoom": "dolly back while zooming in",
    "follow": "behind the subject at its speed", "lead": "in front of the subject, moving backward with it",
}
FACE_SAFE = {"static", "push-in", "pull-out", "orbit", "crane up", "crane down", "tilt reveal", "2.5D parallax",
             "low-angle tracking", "gimbal glide", "handheld shake", "slider move", "rack focus",
             "reveal from behind an object", "slow-motion float", "follow", "lead"}
PLATE_SAFE = {"static", "push-in", "handheld shake", "slider move", "2.5D parallax", "rack focus"}
PEOPLE_CAM_SPEED, PEOPLE_ANG_SPEED = 1.5, 45.0  # m/s relative to the subject, deg/s of view rotation
FRAMING_FILL = {"close": 0.9, "medium": 0.85, "full": 0.8, "wide": 0.35}


# ================================================================== small math
def ease(u):
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


def ramp(t, a, b):
    return ease((t - a) / (b - a)) if b > a else float(t >= b)


def lerp(a, b, u):
    return a + (b - a) * u


def rot(rx, ry, rz):
    """Blender Euler XYZ (degrees) -> 3x3 matrix Rz @ Ry @ Rx."""
    x, y, z = (math.radians(v) for v in (rx, ry, rz))
    cx, sx, cy, sy, cz, sz = math.cos(x), math.sin(x), math.cos(y), math.sin(y), math.cos(z), math.sin(z)
    Rx = [[1, 0, 0], [0, cx, -sx], [0, sx, cx]]
    Ry = [[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]]
    Rz = [[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]]
    return mm(Rz, mm(Ry, Rx))


def mm(A, B):
    return [[sum(A[i][k] * B[k][j] for k in range(3)) for j in range(3)] for i in range(3)]


def mv(A, v):
    return [sum(A[i][k] * v[k] for k in range(3)) for i in range(3)]


def add(a, b):
    return [a[0] + b[0], a[1] + b[1], a[2] + b[2]]


def sub(a, b):
    return [a[0] - b[0], a[1] - b[1], a[2] - b[2]]


def scale(a, k):
    return [a[0] * k, a[1] * k, a[2] * k]


def dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def cross(a, b):
    return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]


def norm(a):
    n = math.sqrt(dot(a, a)) or 1.0
    return [a[0] / n, a[1] / n, a[2] / n]


def s2(p):
    return math.sin(2 * math.pi * p)


def c2(p):
    return math.cos(2 * math.pi * p)


# ================================================================== mannequin (forward kinematics)
def skeleton(H):
    """Joint hierarchy: name -> (parent, offset in parent space at rest). Facing +Y, Z up, left = -X."""
    k = H / 1.75
    return {
        "pelvis": (None, [0, 0, 0]),
        "spine": ("pelvis", [0, 0, 0.06 * k]),
        "neck": ("spine", [0, 0, 0.47 * k]),
        "head": ("neck", [0, 0, 0.1 * k]),
        "shoulder_L": ("spine", [-0.19 * k, 0, 0.43 * k]), "shoulder_R": ("spine", [0.19 * k, 0, 0.43 * k]),
        "elbow_L": ("shoulder_L", [0, 0, -0.30 * k]), "elbow_R": ("shoulder_R", [0, 0, -0.30 * k]),
        "hand_L": ("elbow_L", [0, 0, -0.26 * k]), "hand_R": ("elbow_R", [0, 0, -0.26 * k]),
        "hip_L": ("pelvis", [-0.095 * k, 0, -0.02 * k]), "hip_R": ("pelvis", [0.095 * k, 0, -0.02 * k]),
        "knee_L": ("hip_L", [0, 0, -0.44 * k]), "knee_R": ("hip_R", [0, 0, -0.44 * k]),
        "ankle_L": ("knee_L", [0, 0, -0.43 * k]), "ankle_R": ("knee_R", [0, 0, -0.43 * k]),
    }


ORDER = ["pelvis", "spine", "neck", "head", "shoulder_L", "shoulder_R", "elbow_L", "elbow_R", "hand_L", "hand_R",
         "hip_L", "hip_R", "knee_L", "knee_R", "ankle_L", "ankle_R"]
ROTATING = ["spine", "neck", "shoulder_L", "shoulder_R", "elbow_L", "elbow_R", "hip_L", "hip_R", "knee_L", "knee_R",
            "ankle_L", "ankle_R"]
LIMITS = {"knee": (-155, 2), "elbow": (-2, 150)}  # rx limits, degrees (knee flexes backward = negative)


def fk(H, pose, root_loc, root_rot):
    """World positions of every joint plus extra points (head top, toes, heels)."""
    sk = skeleton(H)
    k = H / 1.75
    M, P = {}, {}
    R0 = rot(*root_rot)
    for j in ORDER:
        par, off = sk[j]
        local = rot(*pose.get(j, (0, 0, 0)))
        if par is None:
            M[j] = mm(R0, local)
            P[j] = list(root_loc)
        else:
            P[j] = add(P[par], mv(M[par], off))
            M[j] = mm(M[par], local)
    pts = dict(P)
    pts["head_top"] = add(P["head"], mv(M["head"], [0, 0, 0.2 * k]))
    for s in "LR":
        pts[f"toe_{s}"] = add(P[f"ankle_{s}"], mv(M[f"ankle_{s}"], [0, 0.17 * k, -0.07 * k]))
        pts[f"heel_{s}"] = add(P[f"ankle_{s}"], mv(M[f"ankle_{s}"], [0, -0.05 * k, -0.07 * k]))
    return pts


def blank():
    return {j: [0.0, 0.0, 0.0] for j in ROTATING}


def arms_rest(p, out=6, elbow=10):
    p["shoulder_L"][1] += out
    p["shoulder_R"][1] -= out
    p["elbow_L"][0] += elbow
    p["elbow_R"][0] += elbow


def walk_pose(p, ph, amp=22, knee=55, arm=18, elbow=14):
    p["hip_L"][0] += amp * s2(ph)
    p["hip_R"][0] += -amp * s2(ph)
    p["knee_L"][0] -= 4 + knee * max(0.0, c2(ph))
    p["knee_R"][0] -= 4 + knee * max(0.0, -c2(ph))
    p["ankle_L"][0] += 8 * s2(ph - 0.1)
    p["ankle_R"][0] += -8 * s2(ph - 0.1)
    p["shoulder_L"][0] += -arm * s2(ph)
    p["shoulder_R"][0] += arm * s2(ph)
    p["elbow_L"][0] += elbow + 0.4 * arm * max(0.0, -s2(ph))
    p["elbow_R"][0] += elbow + 0.4 * arm * max(0.0, s2(ph))
    p["spine"][2] += 4 * s2(ph)


def person_frame(action, t, dur, H):
    """Return (pose, root_rot, extra) for one frame. extra: grounded, z (absolute when not grounded), speed (m/s,
    forward, locomotion only), forward (m, absolute forward offset for non-locomotion moves), env."""
    k = H / 1.75
    p = blank()
    arms_rest(p)
    p["spine"][0] -= 1.5 * s2(t / 4.0)  # breathing
    ex = {"grounded": True, "speed": 0.0, "forward": 0.0, "z": 0.0, "pitch": 0.0, "lateral": 0.0}
    yaw = 0.0
    if action == "stand_idle":
        ex["lateral"] = 0.02 * k * s2(t / 5.0)
        p["neck"][2] += 6 * s2(t / 7.0)
    elif action == "look_around":
        p["neck"][2] += 40 * s2(t / max(4.0, dur)) * ramp(t, 0.3, 1.2)
        p["spine"][2] += 8 * s2(t / max(4.0, dur))
    elif action in ("walk", "follow_me"):
        T = 1.05
        walk_pose(p, t / T)
        ex["speed"] = None  # planted-foot integration
        if action == "follow_me":
            u = ramp(t, 0.6, 1.6)
            p["shoulder_R"][0] = lerp(p["shoulder_R"][0], -55, u)
            p["shoulder_R"][1] = lerp(p["shoulder_R"][1], -18, u)
            p["elbow_R"][0] = lerp(p["elbow_R"][0], 8, u)
            p["neck"][2] = lerp(p["neck"][2], 55, u)
            p["spine"][2] = lerp(p["spine"][2], 20, u)
    elif action == "run":
        T = 0.66
        ph = t / T
        walk_pose(p, ph, amp=38, knee=90, arm=32, elbow=70)
        p["hip_L"][0] += 8
        p["hip_R"][0] += 8
        p["spine"][0] -= 10
        ex["speed"] = 3.0 * k * ramp(t, 0.0, 0.5) + 0.3
        ex["bounce"] = 0.05 * k * abs(s2(ph))
    elif action == "jump":
        c1, c2_, air, land, rec = 0.8, 1.15, 1.3, 1.85, 2.2
        crouch = ramp(t, c1, c2_) * (1 - ramp(t, c2_, air))
        landc = ramp(t, air + 0.45, land) * (1 - ramp(t, land, rec))
        cr = max(crouch, 0.7 * landc)
        for s in "LR":
            p[f"hip_{s}"][0] += 65 * cr
            p[f"knee_{s}"][0] -= 110 * cr
            p[f"ankle_{s}"][0] += 40 * cr
        p["spine"][0] -= 28 * cr
        up = ramp(t, c2_, air + 0.15) * (1 - ramp(t, land, rec + 0.3))
        back = crouch
        for s in "LR":
            p[f"shoulder_{s}"][0] += -45 * back + 165 * up
        if air <= t <= land:
            u = (t - air) / (land - air)
            ex["grounded"] = False
            ex["air"] = 4 * 0.45 * k * u * (1 - u)
            for s in "LR":
                p[f"knee_{s}"][0] -= 25 * math.sin(math.pi * u)
                p[f"hip_{s}"][0] += 15 * math.sin(math.pi * u)
    elif action == "spin_twirl":
        u = ramp(t, 1.0, 1.0 + min(2.4, dur - 1.6))
        yaw = 360 * u
        arms = math.sin(math.pi * u)
        p["shoulder_L"][1] += 70 * arms
        p["shoulder_R"][1] -= 70 * arms
        p["neck"][1] += 6 * arms
        for s in "LR":
            p[f"knee_{s}"][0] -= 8 * arms
    elif action == "arms_up":
        u = ramp(t, 0.6, 1.2)
        for s in "LR":
            p[f"shoulder_{s}"][0] += 165 * u
            p[f"elbow_{s}"][0] += 10 * u
            p[f"knee_{s}"][0] -= 12 * u * (0.5 + 0.5 * c2(max(0.0, t - 1.2) / 0.55))
            p[f"hip_{s}"][0] += 6 * u * (0.5 + 0.5 * c2(max(0.0, t - 1.2) / 0.55))
        p["neck"][0] -= 12 * u
        p["shoulder_L"][1] += 12 * u
        p["shoulder_R"][1] -= 12 * u
    elif action == "wave":
        u = ramp(t, 0.5, 1.0)
        p["shoulder_R"][1] -= 125 * u
        p["shoulder_R"][0] += 20 * u
        p["elbow_R"][0] = lerp(p["elbow_R"][0], 55 + 30 * s2(2.0 * max(0.0, t - 1.0)), u)
        p["neck"][1] += 4 * u
    elif action == "sit_down":
        u = ramp(t, 0.8, 2.0)
        for s in "LR":
            p[f"hip_{s}"][0] += 90 * u
            p[f"knee_{s}"][0] -= 90 * u
        p["spine"][0] -= 25 * math.sin(math.pi * u) - 4 * u
        ex["forward"] = -0.32 * k * u
        for s in "LR":
            p[f"shoulder_{s}"][0] += 25 * math.sin(math.pi * u) + 10 * u
            p[f"elbow_{s}"][0] += 40 * u
    elif action == "lie_relax":
        ex["grounded"] = False
        ex["pitch"] = 90.0  # on the back, head toward -Y
        ex["z"] = 0.13
        ex["roll"] = 4 * s2(t / 3.5)
        p["hip_R"][0] += 35
        p["knee_R"][0] -= 70
        p["ankle_R"][0] += 25
        p["shoulder_L"][1] += 6  # arms resting along the body
        p["shoulder_R"][1] -= 6
        p["neck"][0] -= 15
        p["neck"][2] += 12 * s2(t / 6.0)
    elif action == "dive":
        c1, take, entry = 0.6, 1.1, 1.8
        cr = ramp(t, c1, take)
        for s in "LR":
            p[f"shoulder_{s}"][0] += 170 * ramp(t, c1, take + 0.1)
            p[f"hip_{s}"][0] += 70 * cr * (1 - ramp(t, take, take + 0.2))
            p[f"knee_{s}"][0] -= 70 * cr * (1 - ramp(t, take, take + 0.2))
            p[f"ankle_{s}"][0] -= 30 * ramp(t, take, take + 0.25)
        p["spine"][0] -= 35 * cr * (1 - ramp(t, take, take + 0.2))
        ex["env"] = "water_edge"
        if t > take:
            ex["grounded"] = False
            u = min(1.0, (t - take) / (entry - take))
            ex["pitch"] = -lerp(30, 115, ease(u)) if t <= entry else -lerp(115, 95, ramp(t, entry, entry + 1.0))
            # pelvis: from standing height down to the water line along a 0.55 m arc, then 0.9 m under the surface
            ex["abs_z"] = (lerp(-low_stand(H), -0.15, ease(u)) + 0.55 * k * math.sin(math.pi * u) if t <= entry else
                           -0.15 - 0.9 * k * ramp(t, entry, entry + 1.2))
            glide = 0.0 if t <= entry else 1.6 * k * (1 - math.exp(-(t - entry) / 0.8))
            ex["forward"] = 1.9 * k * ease(u) + glide
    elif action == "swim_float":
        ex["grounded"] = False
        ex["pitch"] = -90.0  # face down, head toward +Y
        ex["z"] = 0.03  # back just above the surface: the blockout's water is opaque, the subject must stay visible
        for s, sg in (("L", 1), ("R", -1)):
            p[f"shoulder_{s}"][0] += 165
            p[f"hip_{s}"][0] += sg * 14 * s2(t * 2.0)
            p[f"knee_{s}"][0] -= 10 + 14 * max(0.0, sg * c2(t * 2.0))
            p[f"ankle_{s}"][0] -= 35
        p["neck"][0] -= 25
        ex["speed"] = 0.35 * k
    else:
        raise ValueError(f"unknown action {action!r}; choose from {', '.join(ACTIONS)}")
    return p, yaw, ex


def person_track(action, dur, fps, H, heading=0.0, time_scale=1.0):
    """Per-frame pose + root, with planted feet for walking, ground contact for grounded frames."""
    n = int(round(dur * fps))
    frames, fwd, prev = [], 0.0, None
    stance_prev = None
    for i in range(n):
        t = i / fps * time_scale
        p, yaw, ex = person_frame(action, t, dur * time_scale, H)
        pitch, roll = ex.get("pitch", 0.0), ex.get("roll", 0.0)
        rr = [pitch, roll, heading + yaw]
        pts = fk(H, {j: tuple(v) for j, v in p.items()}, [0, 0, 0], [pitch, roll, yaw])  # local (heading 0)
        low = min(pts[f"{w}_{s}"][2] for w in ("toe", "heel", "ankle") for s in "LR")
        if ex["speed"] is None:  # planted foot: the lower foot stays where it is
            stance = "L" if pts["ankle_L"][2] < pts["ankle_R"][2] else "R"
            if prev is not None and stance == stance_prev:
                fwd += max(0.0, prev[stance] - pts[f"ankle_{stance}"][1])
            elif prev is not None:
                fwd += max(0.0, prev[stance_prev] - pts[f"ankle_{stance_prev}"][1])
            prev = {"L": pts["ankle_L"][1], "R": pts["ankle_R"][1]}
            stance_prev = stance
        else:
            fwd += ex["speed"] / fps * time_scale
        f_total = fwd + ex.get("forward", 0.0)
        if ex["grounded"]:
            z = -low + ex.get("bounce", 0.0)
        elif "abs_z" in ex:
            z = ex["abs_z"]
        else:
            z = ex.get("z", 0.0) if "air" not in ex else -low_stand(H) + ex["air"]
        h = math.radians(heading)
        loc = [f_total * -math.sin(h) + ex["lateral"] * math.cos(h), f_total * math.cos(h) + ex["lateral"] * math.sin(h), z]
        frames.append({"t": i / fps, "pose": {j: [round(a, 2) for a in v] for j, v in p.items()},
                       "root": [round(c, 4) for c in loc], "rot": [round(a, 3) for a in rr],
                       "grounded": ex["grounded"], "env": ex.get("env", ACTIONS[action][2])})
    return frames


def low_stand(H):
    pts = fk(H, {}, [0, 0, 0], [0, 0, 0])
    return min(pts[f"{w}_{s}"][2] for w in ("toe", "heel") for s in "LR")


def person_points(H, fr):
    return fk(H, {j: tuple(v) for j, v in fr["pose"].items()}, fr["root"], fr["rot"])


# ================================================================== objects
def object_track(action, dur, fps, size, heading=0.0, time_scale=1.0):
    n = int(round(dur * fps))
    out = []
    h = math.radians(heading)
    for i in range(n):
        t = i / fps * time_scale
        x = y = 0.0
        z = size[2] / 2
        rx = ry = rz = 0.0
        if action == "glide":
            v = 1.0 + 1.5 * min(1.0, size[1] / 4.0)
            d = v * t
            x, y = -math.sin(h) * d, math.cos(h) * d
            z = size[2] * 0.25 + 0.03 * s2(t / 2.2)
            ry, rx = 4 * s2(t / 3.1), 2 * s2(t / 2.3)
        elif action == "float_bob":
            z = size[2] * 0.3 + 0.06 * s2(t / 2.5)
            ry, rx, rz = 5 * s2(t / 3.3), 3 * s2(t / 2.7), 6 * s2(t / 9.0)
        elif action == "spin_object":
            rz = 360 * ramp(t, 0.3, dur * time_scale - 0.3)
        elif action == "fall_drop":
            g, h0 = 9.81, 3.0
            tf = math.sqrt(2 * h0 / g)
            if t < 0.4:
                z = h0 + size[2] / 2
            elif t < 0.4 + tf:
                z = h0 - 0.5 * g * (t - 0.4) ** 2 + size[2] / 2
            else:
                tb = t - 0.4 - tf
                z = size[2] / 2 + max(0.0, 0.35 * math.exp(-3 * tb) * abs(math.sin(math.pi * tb / 0.45)))
            rx = 25 * min(1.0, t / (0.4 + tf)) * (1 if t < 0.4 + tf else 0)
        elif action == "fly_arc":
            u = ease(t / (dur * time_scale))
            ang = math.radians(heading) + u * math.pi * 0.6
            r = 6.0
            x, y = r * math.sin(ang) - r * math.sin(h), -r * math.cos(ang) + r * math.cos(h)
            z = 1.5 + 4.5 * u
            rz, ry = heading + math.degrees(u * math.pi * 0.6) + 90, -18
        else:
            raise ValueError(f"unknown object action {action!r}; choose from {', '.join(OBJECT_ACTIONS)}")
        rr = [rx, ry, (heading + rz) if action != "fly_arc" else rz]
        out.append({"t": i / fps, "root": [round(x, 4), round(y, 4), round(z, 4)], "rot": [round(a, 3) for a in rr],
                    "grounded": action in ("spin_object",), "env": "water" if action in ("glide", "float_bob") else "ground"})
    return out


def object_points(size, fr):
    R = rot(*fr["rot"])
    hx, hy, hz = (s / 2 for s in size)
    return {f"c{i}": add(fr["root"], mv(R, [sx * hx, sy * hy, sz * hz]))
            for i, (sx, sy, sz) in enumerate((a, b, c) for a in (-1, 1) for b in (-1, 1) for c in (-1, 1))}


# ================================================================== camera
def look_basis(eye, target, roll=0.0):
    f = norm(sub(target, eye))
    up = [0, 0, 1]
    if abs(dot(f, up)) > 0.999:
        up = [0, 1, 0]
    r = norm(cross(f, up))
    u = cross(r, f)
    if roll:
        a = math.radians(roll)
        r, u = add(scale(r, math.cos(a)), scale(u, math.sin(a))), add(scale(u, math.cos(a)), scale(r, -math.sin(a)))
    return f, r, u


def project(pt, eye, basis, lens, aspect_wh):
    f, r, u = basis
    v = sub(pt, eye)
    z = dot(v, f)
    if z <= 1e-3:
        return None
    tv = (SENSOR_H / 2) / lens
    th = tv * aspect_wh
    return dot(v, r) / z / th, dot(v, u) / z / tv  # -1..1 inside the frame


def smooth(vals, win):
    out = []
    for i in range(len(vals)):
        a, b = max(0, i - win), min(len(vals), i + win + 1)
        out.append([sum(v[k] for v in vals[a:b]) / (b - a) for k in range(3)])
    return out


def camera_track(spec, subj_frames, points_fn, dist_scale=1.0):
    """Per-frame eye, target, roll, lens. The camera rig follows the subject's smoothed position (an operator moving
    with it) unless the move is a tripod one."""
    fps, dur = spec["fps"], spec["duration"]
    move, speed = spec["camera"]["move"], spec["camera"].get("speed", "slow")
    framing, facing = spec["framing"], spec["camera"].get("facing", "toward")
    lens0 = spec["camera"].get("lens", 35.0)
    aspect_wh = RES[spec["aspect"]][0] / RES[spec["aspect"]][1]
    # subject extent from every frame (local, relative to the root): decides the distance for the framing
    zs, hs, centres = [], [], []
    for fr in subj_frames:
        pts = list(points_fn(fr).values())
        zmin, zmax = min(p[2] for p in pts), max(p[2] for p in pts)
        if framing == "medium":
            zmin = lerp(zmin, zmax, 0.42)
        elif framing == "close":
            zmin = lerp(zmin, zmax, 0.72)
        zs.append((zmin, zmax))
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        hs.append(max(max(xs) - min(xs), max(ys) - min(ys)))
        centres.append([(max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2, (zmin + zmax) / 2])
    if subj_frames and subj_frames[0].get("env") == "water_edge":
        centres = centres[:int(fps * 2.2)] + [centres[int(fps * 2.2) - 1]] * (len(centres) - int(fps * 2.2))
    ext_v = max(b - a for a, b in zs)
    ext_h = max(hs)
    tv = (SENSOR_H / 2) / lens0
    fill = FRAMING_FILL[framing]
    d0 = max(ext_v / fill / (2 * tv), ext_h / fill / (2 * tv * aspect_wh), 1.2) * dist_scale
    anchor = smooth(centres, int(fps * 0.35))
    tripod = move in ("static", "tilt reveal", "rack focus", "whip pan")
    if tripod:  # a fixed camera: the subject walks INTO the shot (toward), away from it, or across it
        pick = {"toward": anchor[-1], "away": anchor[0]}.get(facing, anchor[len(anchor) // 2])
        anchor_eye = [[pick[0], pick[1], anchor[0][2]]] * len(anchor)
    else:
        anchor_eye = anchor
    if spec.get("subjects") and all(x.get("proxy", PERSON) == PERSON for x in spec["subjects"]):
        # an operator keeps the camera height: no bobbing with a jump, no sinking with a dive or a sit
        z0 = sum(a_[2] for a_ in anchor[:max(1, int(fps * 0.5))]) / max(1, min(len(anchor), int(fps * 0.5)))
        anchor_eye = [[a_[0], a_[1], z0] for a_ in anchor_eye]
    heading = math.radians(spec.get("heading", 0.0))
    fwd = [-math.sin(heading), math.cos(heading), 0]
    side = [math.cos(heading), math.sin(heading), 0]
    az0 = cam_az0(spec)
    elev = float(spec["camera"].get("elevation", 0.0))  # degrees above the subject: 0 eye level, 70 near top-down
    horizontal = ext_v < 0.8 * ext_h  # lying / swimming / boats: look down on them so the shape reads
    base_dh = d0 * 0.6 if horizontal else 0.0
    fast = speed == "fast"
    out = []
    n = len(subj_frames)
    for i in range(n):
        t = i / fps
        u = ease(t / dur) if not fast else ease(min(1.0, t / (dur * 0.6)))
        az, ds, dh, lat, roll, lens, tz, aim_lat = az0, 1.0, 0.0, 0.0, 0.0, lens0, 0.0, 0.0
        if move == "push-in":
            ds = lerp(1.15, 0.85 if framing != "full" else 0.92, u)
        elif move == "pull-out":
            ds = lerp(0.9, 1.7 if fast else 1.5, u)
        elif move == "orbit":
            az += (90 if fast else 40) * (u - 0.5)
        elif move == "crane up":
            dh = lerp(-0.3, 2.4, u)
            ds = lerp(1.0, 1.15, u)
        elif move == "crane down":
            dh = lerp(2.4, -0.2, u)
            ds = lerp(1.15, 1.0, u)
        elif move == "tilt reveal":
            tz = lerp(-ext_v * 1.2, 0.0, ramp(t, 0.2, dur * 0.75))
        elif move == "2.5D parallax":
            lat = lerp(-0.25, 0.25, u)
        elif move == "drone-style rise":
            dh = lerp(0.5, 8.0, u)
            ds = lerp(1.1, 2.4, u)
        elif move == "low-angle tracking":
            dh = None
        elif move == "gimbal glide":
            lat = lerp(-1.0, 1.0, u)
        elif move == "slider move":
            lat = lerp(-0.4, 0.4, u)
        elif move == "handheld shake":
            lat = 0.012 * s2(t / 1.7) + 0.006 * s2(t / 0.63)
            dh = 0.01 * s2(t / 1.3 + 0.2)
            roll = 0.6 * s2(t / 2.1)
        elif move == "FPV dive":
            dh = lerp(6.0, 0.2, u)
            ds = lerp(2.8, 0.7, u)
            az = az0 + 180.0
        elif move == "reveal from behind an object":
            lat = lerp(-1.1, 0.35, u)
        elif move == "top-down":
            dh = None
            az += 20 * (u - 0.5)
        elif move == "Dutch tilt":
            roll = 10 * u
        elif move == "slow-motion float":
            ds = lerp(1.0, 0.93, u)
        elif move == "whip pan":
            aim_lat = 70.0 * ramp(t, dur - 0.35, dur)
        elif move == "dolly zoom":
            ds = lerp(0.75, 1.4, u)
            lens = lens0 * ds / 0.75
        tgt = add(anchor[i], [0, 0, tz])
        base = anchor_eye[i]
        a = math.radians(az)
        dirv = add(scale(fwd, math.cos(a)), scale(side, math.sin(a)))
        if move == "top-down":
            h_top = d0 * 1.1
            eye = add(base, [0, 0, h_top])
            eye = add(eye, scale(dirv, h_top * 0.05))
            r_ = math.radians(az - az0)
            roll = math.degrees(r_)
        else:
            el = 0.0 if move == "low-angle tracking" else math.radians(min(80.0, max(-20.0, elev)))
            eye = add(base, scale(dirv, d0 * ds * math.cos(el)))
            eye[2] = 0.35 if dh is None else base[2] + dh + base_dh + d0 * ds * math.sin(el)
            if move == "low-angle tracking":
                eye[2] = 0.35
        if lat:
            rvec = norm(cross(norm(sub(tgt, eye)), [0, 0, 1]))
            eye = add(eye, scale(rvec, lat * (1.0 if move != "2.5D parallax" else d0 * 0.3)))
        if aim_lat:
            f0 = sub(tgt, eye)
            ang = math.radians(aim_lat)
            tgt = add(eye, [f0[0] * math.cos(ang) - f0[1] * math.sin(ang), f0[0] * math.sin(ang) + f0[1] * math.cos(ang), f0[2]])
        eye[2] = max(eye[2], 0.15)
        out.append({"eye": [round(c, 4) for c in eye], "target": [round(c, 4) for c in tgt], "roll": round(roll, 3),
                    "lens": round(lens, 3), "off": [round(c, 4) for c in sub(eye, base)]})
    return out, round(d0, 3)


# ================================================================== spec -> tracks + QA
def normalise(spec):
    s = dict(spec)
    s.setdefault("id", "MR01")
    s.setdefault("fps", FPS_DEFAULT)
    s.setdefault("aspect", "9:16")
    s.setdefault("duration", 5.0)
    s.setdefault("subjects", [{"proxy": PERSON, "label": "Person A", "height": 1.7, "action": "stand_idle"}])
    s["camera"] = dict({"move": "push-in", "speed": "slow", "facing": "toward", "lens": 35.0}, **(s.get("camera") or {}))
    s.setdefault("plate", None)
    s.setdefault("heading", 0.0)
    people = [x for x in s["subjects"] if x.get("proxy", PERSON) == PERSON]
    first = s["subjects"][0] if s["subjects"] else None
    if "framing" not in s:
        s["framing"] = (ACTIONS.get(first.get("action"), ("", "full"))[1] if first and first.get("proxy", PERSON) == PERSON
                        else "full" if first else "wide")
    s["notes"] = list(s.get("notes", []))
    if people and s["camera"]["move"] not in FACE_SAFE:
        s["notes"].append(f"camera move '{s['camera']['move']}' is not face-safe for people: replaced by 'push-in'")
        s["camera"]["move"] = "push-in"
    if people:
        s["camera"]["speed"] = "slow"
    if s.get("plate") and s["camera"]["move"] not in PLATE_SAFE:
        s["notes"].append(f"plate mode is a flat photo: '{s['camera']['move']}' would reveal it; replaced by 'push-in'")
        s["camera"]["move"] = "push-in"
    if s.get("route") == "genjutsu_replace" and not s.get("plate"):
        s["notes"].append("genjutsu_replace keeps the whole video except the proxy: without a plate the grey blockout "
                          "would stay in the shot; route changed to seedance_omni")
        s["route"] = "seedance_omni"
    s.setdefault("route", choose_route(s))
    return s


def choose_route(s):
    people = [x for x in s["subjects"] if x.get("proxy", PERSON) == PERSON]
    objs = [x for x in s["subjects"] if x.get("proxy", PERSON) != PERSON]
    if s.get("plate") and objs and not people:
        return "genjutsu_replace"
    if len(people) == 1 and not objs and s.get("subject_images"):
        return "kling_motion_control"
    if len(people) >= 2 and not objs and s.get("subject_images"):
        return "genjutsu_motion"
    return "seedance_omni"


def cam_az0(spec):
    """Where the camera stands around the subject (0 = in front, the subject faces the camera)."""
    move = spec["camera"]["move"]
    if move == "low-angle tracking":
        return 90.0
    if move == "follow":
        return 180.0
    return {"toward": 0.0, "away": 180.0, "across": 90.0, "three_quarter": 35.0}.get(spec["camera"].get("facing"), 0.0)


def view_rot(cam, fps):
    top = 0.0
    for i in range(1, len(cam)):
        f0 = norm(sub(cam[i - 1]["target"], cam[i - 1]["eye"]))
        f1 = norm(sub(cam[i]["target"], cam[i]["eye"]))
        top = max(top, math.degrees(math.acos(max(-1.0, min(1.0, dot(f0, f1))))) * fps)
    return top


def tracks(spec):
    """Subject tracks (one per subject, spaced side by side) + camera track (aims at the group)."""
    s = spec
    ts = 0.5 if s["camera"]["move"] == "slow-motion float" else 1.0
    subs = []
    nsub = len(s["subjects"])
    for idx, x in enumerate(s["subjects"]):
        off = (idx - (nsub - 1) / 2) * 0.9  # subjects[0] is the LEFTMOST as seen by the camera
        if x.get("proxy", PERSON) == PERSON:
            fr = person_track(x.get("action", "stand_idle"), s["duration"], s["fps"], x.get("height", 1.7),
                              s["heading"], ts)
            pts_fn = (lambda H: (lambda f: person_points(H, f)))(x.get("height", 1.7))
        else:
            size = tuple(x.get("size") or OBJECTS[x["proxy"]][0])
            fr = object_track(x.get("action") or OBJECTS[x["proxy"]][2], s["duration"], s["fps"], size, s["heading"], ts)
            pts_fn = (lambda sz: (lambda f: object_points(sz, f)))(size)
        h, a0 = math.radians(s["heading"]), math.radians(cam_az0(s))
        dirv = [-math.sin(h) * math.cos(a0) + math.cos(h) * math.sin(a0), math.cos(h) * math.cos(a0) + math.sin(h) * math.sin(a0)]
        right = [-dirv[1], dirv[0]]  # camera right = cross(-dirv, up)
        for f in fr:
            f["root"] = [round(f["root"][0] + off * right[0], 4), round(f["root"][1] + off * right[1], 4), f["root"][2]]
        subs.append({"subject": x, "frames": fr, "points": pts_fn})

    def group_points(i):
        allp = {}
        for k_, sb in enumerate(subs):
            for name, p in sb["points"](sb["frames"][i]).items():
                allp[f"{k_}:{name}"] = p
        return allp

    group = [{"i": i, "env": subs[0]["frames"][i]["env"] if subs else "ground"} for i in range(int(round(s["duration"] * s["fps"])))]
    if not subs:  # camera-only reference: aim at a neutral point 4 m ahead
        flat = float(s["camera"].get("elevation", 0.0)) >= 45  # looking down on a table, a reef, a beach
        pts_fn = (lambda f: {"a": [-0.5, 4.0, 0.0], "b": [0.5, 4.0, 0.1]}) if flat else \
            (lambda f: {"a": [-0.5, 4.0, 0.0], "b": [0.5, 4.0, 1.5]})
        cam, d0 = camera_track(dict(s, framing="full"), group, pts_fn)
    else:
        for g in group:
            g["env"] = subs[0]["frames"][g["i"]]["env"]
        cam, d0 = None, None
        for scale_try in (1.0, 1.12, 1.25, 1.4, 1.6, 1.85):  # widen until the subject stays in frame every frame
            cam, d0 = camera_track(s, group, lambda g: group_points(g["i"]), dist_scale=scale_try)
            if not frame_problems(s, subs, cam, group_points) and view_rot(cam, s["fps"]) <= PEOPLE_ANG_SPEED:
                break  # further away = the same move turns the view more slowly
    return subs, cam, d0, group_points


def visible_keys(s, subs):
    """Points that must stay in frame: everything for full/wide, head+chest+pelvis for medium, head for close."""
    keep = {"full": None, "wide": None, "medium": {"head", "head_top", "neck", "spine", "shoulder_L", "shoulder_R"},
            "close": {"head", "head_top", "neck"}}[s["framing"]]
    return keep


def frame_problems(s, subs, cam, group_points, margin=0.03):
    if not subs:
        return []
    probs = []
    keep = visible_keys(s, subs)
    aspect_wh = RES[s["aspect"]][0] / RES[s["aspect"]][1]
    stop = len(cam)
    if subs[0]["frames"][0]["env"] == "water_edge":
        stop = min(stop, int(s["fps"] * 2.1))  # after the entry the diver is under water: out of view is expected
    bad = 0
    move, fps, dur = s["camera"]["move"], s["fps"], s["duration"]
    for i in range(stop):
        t = i / fps
        if (move == "tilt reveal" and t < dur * 0.75) or (move == "whip pan" and t > dur - 0.4):
            continue  # the subject is meant to be off-frame here (the reveal / the whip)
        c = cam[i]
        basis = look_basis(c["eye"], c["target"], c["roll"])
        for name, p in group_points(i).items():
            jn = name.split(":", 1)[1]
            if subs[int(name.split(":")[0])]["subject"].get("proxy", PERSON) == PERSON and keep and jn not in keep:
                continue
            pr = project(p, c["eye"], basis, c["lens"], aspect_wh)
            if pr is None or abs(pr[0]) > 1 - margin or abs(pr[1]) > 1 - margin:
                bad += 1
                if len(probs) < 3:
                    probs.append(f"frame {i}: {jn} outside the frame")
                break
    return probs if bad else []


def qa(spec, subs, cam, group_points):
    """Physical plausibility + framing + camera comfort. Returns (problems, metrics)."""
    s = spec
    probs, m = [], {}
    fps = s["fps"]
    for k_, sb in enumerate(subs):
        x = sb["subject"]
        fr = sb["frames"]
        if x.get("proxy", PERSON) == PERSON:
            for i, f in enumerate(fr):
                for j, (rx, _, _) in f["pose"].items():
                    for key, (lo, hi) in LIMITS.items():
                        if j.startswith(key) and not lo <= rx <= hi:
                            probs.append(f"{x.get('label', k_)} frame {i}: {j} {rx:.0f}° outside {lo}..{hi}")
                            break
                if f["env"] == "water" and max(p[2] for p in sb["points"](f).values()) < 0.02:
                    probs.append(f"{x.get('label', k_)} frame {i}: hidden under the blockout's opaque water")
                    break
                if f["grounded"] and f["env"] != "water":
                    pts = sb["points"](f)
                    low = min(pts[f"{w}_{sd}"][2] for w in ("toe", "heel") for sd in "LR")
                    if low < -0.02:
                        probs.append(f"{x.get('label', k_)} frame {i}: foot {low:.2f} m below the ground")
                        break
        sp = [math.dist(fr[i]["root"][:2], fr[i - 1]["root"][:2]) * fps for i in range(1, len(fr))]
        top = max(sp) if sp else 0.0
        m[f"subject{k_}_max_speed_mps"] = round(top, 2)
        lim = 4.5 if x.get("proxy", PERSON) == PERSON else 12.0
        if top > lim:
            probs.append(f"{x.get('label', k_)}: speed {top:.1f} m/s is not physically plausible (> {lim})")
    probs += frame_problems(s, subs, cam, group_points)
    # camera comfort for people: relative speed and view rotation
    vs, angs = [], []
    for i in range(1, len(cam)):
        vs.append(math.dist(cam[i]["off"], cam[i - 1]["off"]) * fps)  # the move itself, not the subject's walk
        f0 = norm(sub(cam[i - 1]["target"], cam[i - 1]["eye"]))
        f1 = norm(sub(cam[i]["target"], cam[i]["eye"]))
        angs.append(math.degrees(math.acos(max(-1.0, min(1.0, dot(f0, f1))))) * fps)
    m["camera_move_speed_mps"] = round(max(vs), 2) if vs else 0.0
    m["camera_view_rot_dps"] = round(max(angs), 1) if angs else 0.0
    m["min_camera_distance_m"] = round(min(math.dist(c["eye"], c["target"]) for c in cam), 2) if cam else 0.0
    if any(x.get("proxy", PERSON) == PERSON for x in s["subjects"]):
        if m["camera_move_speed_mps"] > PEOPLE_CAM_SPEED:
            probs.append(f"the camera move runs at {m['camera_move_speed_mps']} m/s (> {PEOPLE_CAM_SPEED}): not face-safe")
        if m["camera_view_rot_dps"] > PEOPLE_ANG_SPEED:
            probs.append(f"camera view turns {m['camera_view_rot_dps']}°/s (> {PEOPLE_ANG_SPEED}): not face-safe")
    if cam and m["min_camera_distance_m"] < 0.6:
        probs.append(f"camera comes within {m['min_camera_distance_m']} m of the subject")
    if not MIN_DUR <= s["duration"] <= MAX_DUR:
        probs.append(f"duration {s['duration']} s outside {MIN_DUR:.0f}-{MAX_DUR:.0f} s (Higgsfield reference-video "
                     f"limits; trim in the edit instead)")
    if len([x for x in s["subjects"] if x.get("proxy", PERSON) == PERSON]) > ROUTES[s["route"]]["max_subjects"]:
        probs.append(f"route {s['route']} takes at most {ROUTES[s['route']]['max_subjects']} subjects")
    return probs, m


# ================================================================== Blender script
BLENDER = r'''# MOTION REFERENCE {id}: {summary}
# Generated by motion_reference.py. Grey clay blockout for MOVEMENT ONLY (no textures, no text, no real faces).
# Run on your PC:   blender -b -P {id}_blender.py            (Blender 4.2+ / 5.x)
#   or with pip bpy: python3 {id}_blender.py
# Options after "--":  --no-render (build, save .blend, verify only)   --preview (3 PNG stills, no video)
import json, math, os, sys
import bpy, bmesh
from mathutils import Vector, Euler, Matrix

DATA = json.loads(r"""{data}""")
HERE = os.path.dirname(os.path.abspath(__file__))
ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]

bpy.ops.wm.read_factory_settings(use_empty=True)
scn = bpy.context.scene
scn.render.engine = "BLENDER_WORKBENCH"
scn.render.resolution_x, scn.render.resolution_y = DATA["res"]
scn.render.resolution_percentage = 100
scn.render.fps = DATA["fps"]
scn.frame_start, scn.frame_end = 1, DATA["frames"]
sh = scn.display.shading
sh.light = "FLAT" if DATA["plate"] else "STUDIO"
sh.color_type = "TEXTURE" if DATA["plate"] else "MATERIAL"
sh.show_shadows = not DATA["plate"]
sh.show_cavity = True
sh.show_object_outline = bool(DATA["plate"])
scn.render.film_transparent = False
world = bpy.data.worlds.new("bg")
world.color = (0.07, 0.07, 0.075)
scn.world = world
try:
    scn.view_settings.view_transform = "Standard"
except Exception:
    pass


def mat(name, rgb):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (rgb[0], rgb[1], rgb[2], 1.0)
    return m


CLAY_L, CLAY_R = mat("clay_left", (0.50, 0.50, 0.52)), mat("clay_right", (0.66, 0.66, 0.68))
CLAY, MARK = mat("clay", (0.60, 0.60, 0.62)), mat("front_marker", (0.28, 0.28, 0.30))


def mesh_obj(name, build, material, parent=None, loc=(0, 0, 0)):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    build(bm)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    ob = bpy.data.objects.new(name, me)
    scn.collection.objects.link(ob)
    ob.data.materials.append(material)
    if parent is not None:
        ob.parent = parent
    ob.location = loc
    return ob


def sphere(r):
    return lambda bm: bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=12, radius=r)


def limb(r, length):  # cylinder hanging down from the joint (local -Z)
    def b(bm):
        res = bmesh.ops.create_cone(bm, cap_ends=True, segments=16, radius1=r, radius2=r * 0.85, depth=length)
        bmesh.ops.translate(bm, verts=res["verts"], vec=(0, 0, -length / 2))
    return b


def box(sx, sy, sz):
    def b(bm):
        res = bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=(sx, sy, sz), verts=res["verts"])
    return b


def empty(name, parent=None, loc=(0, 0, 0)):
    e = bpy.data.objects.new(name, None)
    scn.collection.objects.link(e)
    e.empty_display_size = 0.05
    if parent is not None:
        e.parent = parent
    e.location = loc
    e.rotation_mode = "XYZ"
    return e


# ---- environment: checker floor (camera motion must be readable) + posts for parallax
def floor(z, colour_a, colour_b, size=60, tile=1.0, name="floor"):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    n = int(size / tile)
    for i in range(n):
        for j in range(n):
            x0, y0 = -size / 2 + i * tile, -size / 2 + j * tile
            vs = [bm.verts.new((x0, y0, z)), bm.verts.new((x0 + tile, y0, z)), bm.verts.new((x0 + tile, y0 + tile, z)),
                  bm.verts.new((x0, y0 + tile, z))]
            f = bm.faces.new(vs)
            f.material_index = (i + j) % 2
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    scn.collection.objects.link(ob)
    ob.data.materials.append(mat(name + "_a", colour_a))
    ob.data.materials.append(mat(name + "_b", colour_b))
    return ob


env = DATA["env"]
if DATA["plate"]:
    img = bpy.data.images.load(os.path.join(HERE, DATA["plate"]))
    pm = bpy.data.materials.new("plate")
    pm.use_nodes = True
    nt = pm.node_tree
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    nt.links.new(tex.outputs["Color"], nt.nodes["Principled BSDF"].inputs["Base Color"])
    w, h = img.size
    cam0 = DATA["camera"][0]
    eye, tgt = Vector(cam0["eye"]), Vector(cam0["target"])
    dist = (tgt - eye).length * 3.0
    vfov = 2 * math.atan(12.0 / cam0["lens"])
    ph = 2 * dist * math.tan(vfov / 2) * 1.15
    pw = ph * w / max(1, h)
    plane = mesh_obj("plate", box(pw, 0.001, ph), pm)
    plane.data.uv_layers.new()
    for poly in plane.data.polygons:
        for li in poly.loop_indices:
            co = plane.data.vertices[plane.data.loops[li].vertex_index].co
            plane.data.uv_layers.active.data[li].uv = (co.x / pw + 0.5, co.z / ph + 0.5)
    d = (tgt - eye).normalized()
    plane.location = eye + d * dist
    plane.rotation_euler = d.to_track_quat("-Y", "Z").to_euler()
else:
    if env in ("water", "water_edge"):
        floor(-3.0, (0.20, 0.21, 0.22), (0.26, 0.27, 0.28), name="pool_floor")
        water = mesh_obj("water_surface", box(60, 60, 0.002), mat("water", (0.30, 0.34, 0.38)),
                         loc=(0, 30.3 if env == "water_edge" else 0, 0.0))
        if env == "water_edge":
            mesh_obj("deck", box(60, 30, 0.6), mat("deck", (0.33, 0.33, 0.34)), loc=(0, -14.7, -0.3))
            floor(0.0005, (0.24, 0.24, 0.25), (0.30, 0.30, 0.31), size=30, name="deck_tiles").location = (0, -15.3, 0)
    else:
        floor(0.0, (0.22, 0.22, 0.23), (0.29, 0.29, 0.30))
    for k, (x, y, hgt) in enumerate(DATA["posts"]):
        mesh_obj(f"post{{k}}", box(0.12, 0.12, hgt), mat(f"post{{k}}", (0.42, 0.42, 0.44)), loc=(x, y, hgt / 2))
    for k, (x, y, hgt, wd) in enumerate(DATA["occluders"]):
        mesh_obj(f"foreground{{k}}", box(wd, wd, hgt), mat(f"fg{{k}}", (0.16, 0.16, 0.17)), loc=(x, y, hgt / 2))
    if DATA.get("bench"):
        bx, by, bz, bw, bd = DATA["bench"]
        mesh_obj("bench", box(bw, bd, bz), mat("bench", (0.36, 0.36, 0.38)), loc=(bx, by, bz / 2))
    if DATA.get("hammock_z"):
        pass

# ---- subjects
SK = DATA["skeleton"]
JOINT_R = {{"neck": 0.05, "shoulder": 0.055, "elbow": 0.045, "hand": 0.05, "hip": 0.075, "knee": 0.06, "ankle": 0.05}}
roots = []
for si, sub in enumerate(DATA["subjects"]):
    if sub["proxy"] == "mannequin":
        k = sub["height"] / 1.75
        J = {{}}
        for j in DATA["order"]:
            par, off = SK[j]
            J[j] = empty(f"S{{si}}_{{j}}", J.get(par), tuple(v * k for v in off))
        side = lambda j: CLAY_L if j.endswith("_L") else CLAY_R if j.endswith("_R") else CLAY
        mesh_obj(f"S{{si}}_pelvis_m", sphere(0.13 * k), CLAY, J["pelvis"], (0, 0, 0.02 * k))
        mesh_obj(f"S{{si}}_torso", box(0.32 * k, 0.19 * k, 0.42 * k), CLAY, J["spine"], (0, 0, 0.24 * k))
        mesh_obj(f"S{{si}}_chest_mark", box(0.10 * k, 0.03 * k, 0.12 * k), MARK, J["spine"], (0, 0.1 * k, 0.32 * k))
        mesh_obj(f"S{{si}}_neck_m", limb(0.045 * k, 0.1 * k), CLAY, J["head"], (0, 0, 0))
        mesh_obj(f"S{{si}}_head_m", sphere(0.105 * k), CLAY, J["head"], (0, 0, 0.1 * k))
        mesh_obj(f"S{{si}}_face_mark", box(0.12 * k, 0.04 * k, 0.05 * k), MARK, J["head"], (0, 0.095 * k, 0.12 * k))
        for s in "LR":
            mesh_obj(f"S{{si}}_upperarm_{{s}}", limb(0.045 * k, 0.30 * k), side("_" + s), J[f"shoulder_{{s}}"])
            mesh_obj(f"S{{si}}_forearm_{{s}}", limb(0.038 * k, 0.26 * k), side("_" + s), J[f"elbow_{{s}}"])
            mesh_obj(f"S{{si}}_hand_{{s}}", box(0.06 * k, 0.03 * k, 0.16 * k), side("_" + s), J[f"hand_{{s}}"],
                     (0, 0, -0.07 * k))
            mesh_obj(f"S{{si}}_thigh_{{s}}", limb(0.07 * k, 0.44 * k), side("_" + s), J[f"hip_{{s}}"])
            mesh_obj(f"S{{si}}_shin_{{s}}", limb(0.055 * k, 0.43 * k), side("_" + s), J[f"knee_{{s}}"])
            mesh_obj(f"S{{si}}_foot_{{s}}", box(0.09 * k, 0.24 * k, 0.07 * k), side("_" + s), J[f"ankle_{{s}}"],
                     (0, 0.06 * k, -0.035 * k))
            for jn, rr in JOINT_R.items():
                if f"{{jn}}_{{s}}" in J:
                    mesh_obj(f"S{{si}}_{{jn}}_ball_{{s}}", sphere(rr * k), side("_" + s), J[f"{{jn}}_{{s}}"])
        roots.append(("person", J))
    else:
        sx, sy, sz = sub["size"]
        r = empty(f"S{{si}}_root")
        if sub["shape"] == "sphere":
            mesh_obj(f"S{{si}}_body", sphere(max(sx, sy, sz) / 2), CLAY, r)
        elif sub["shape"] == "capsule":
            mesh_obj(f"S{{si}}_body", limb(sx / 2, sz), CLAY, r, (0, 0, sz / 2))
        elif sub["shape"] == "boat":
            mesh_obj(f"S{{si}}_hull", box(sx, sy * 0.8, sz), CLAY, r, (0, -sy * 0.1, 0))
            bow = mesh_obj(f"S{{si}}_bow", box(sx * 0.7, sy * 0.2, sz * 0.9), CLAY, r, (0, sy * 0.38, 0))
            bow.rotation_euler = (0, 0, math.radians(45))
        else:
            mesh_obj(f"S{{si}}_body", box(sx, sy, sz), CLAY, r)
        mesh_obj(f"S{{si}}_front", box(sx * 0.4, 0.02, sz * 0.4), MARK, r, (0, sy / 2 + 0.01, 0))
        roots.append(("object", r))

# ---- camera
cd = bpy.data.cameras.new("cam")
cd.sensor_fit = "VERTICAL"
cd.sensor_height = 24.0
cd.clip_start, cd.clip_end = 0.05, 500
cam = bpy.data.objects.new("cam", cd)
scn.collection.objects.link(cam)
scn.camera = cam
cam.rotation_mode = "QUATERNION"


def look(eye, tgt, roll):
    q = (Vector(tgt) - Vector(eye)).to_track_quat("-Z", "Y")
    if roll:
        q = q @ Euler((0, 0, math.radians(roll))).to_quaternion()
    return q


# ---- keys: every frame (no interpolation guesswork)
for fi in range(DATA["frames"]):
    f = fi + 1
    for (kind, obj), sub in zip(roots, DATA["subjects"]):
        fr = sub["frames"][fi]
        if kind == "person":
            J = obj
            J["pelvis"].location = fr["root"]
            J["pelvis"].rotation_euler = [math.radians(a) for a in fr["rot"]]
            J["pelvis"].keyframe_insert("location", frame=f)
            J["pelvis"].keyframe_insert("rotation_euler", frame=f)
            for j, ang in fr["pose"].items():
                J[j].rotation_euler = [math.radians(a) for a in ang]
                J[j].keyframe_insert("rotation_euler", frame=f)
        else:
            obj.location = fr["root"]
            obj.rotation_euler = [math.radians(a) for a in fr["rot"]]
            obj.keyframe_insert("location", frame=f)
            obj.keyframe_insert("rotation_euler", frame=f)
    c = DATA["camera"][fi]
    cam.location = c["eye"]
    cam.rotation_quaternion = look(c["eye"], c["target"], c["roll"])
    cd.lens = c["lens"]
    cam.keyframe_insert("location", frame=f)
    cam.keyframe_insert("rotation_quaternion", frame=f)
    cd.keyframe_insert("lens", frame=f)

# ---- verify inside Blender: the planned points are where the QA expected them
from bpy_extras.object_utils import world_to_camera_view
worst = 0.0
checks = []
for fi in DATA["verify_frames"]:
    scn.frame_set(fi + 1)
    bpy.context.view_layer.update()
    for (kind, obj), sub in zip(roots, DATA["subjects"]):
        if kind != "person":
            continue
        for jn, exp in sub["verify"][str(fi)].items():
            got = obj[jn].matrix_world.translation
            err = (got - Vector(exp)).length
            worst = max(worst, err)
    hp = None
    if roots and roots[0][0] == "person":
        hp = world_to_camera_view(scn, cam, roots[0][1]["head"].matrix_world.translation)
        checks.append([fi, round(hp.x, 3), round(hp.y, 3), round(hp.z, 3)])
cam_err = 0.0
for fi, x, y, z in checks:
    e = DATA.get("expect_head", {{}}).get(str(fi))
    if e:
        cam_err = max(cam_err, abs(x - e[0]), abs(y - e[1]))
json.dump({{"max_joint_error_m": round(worst, 4), "max_head_screen_error": round(cam_err, 4), "head_in_camera": checks}},
          open(os.path.join(HERE, DATA["id"] + "_verify.json"), "w"), indent=1)
print("verify: max joint error", round(worst, 4), "m")
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, DATA["id"] + "_motion.blend"))

if "--no-render" in ARGS:
    sys.exit(0)
if "--preview" in ARGS:
    scn.render.image_settings.file_format = "PNG"
    for fi in (0, DATA["frames"] // 2, DATA["frames"] - 1):
        scn.frame_set(fi + 1)
        scn.render.filepath = os.path.join(HERE, f"{{DATA['id']}}_preview_{{fi + 1:04d}}.png")
        bpy.ops.render.render(write_still=True)
    sys.exit(0)
ims = scn.render.image_settings
try:
    if hasattr(ims, "media_type"):
        ims.media_type = "VIDEO"
    ims.file_format = "FFMPEG"
    scn.render.ffmpeg.format = "MPEG4"
    scn.render.ffmpeg.codec = "H264"
    scn.render.ffmpeg.constant_rate_factor = "HIGH"
    scn.render.ffmpeg.audio_codec = "NONE"
    scn.render.filepath = os.path.join(HERE, DATA["id"] + "_motion.mp4")
    bpy.ops.render.render(animation=True)
except Exception as e:  # no FFmpeg in this Blender build: PNG frames + the command to encode them
    print("video output unavailable (", e, "): writing PNG frames")
    if hasattr(ims, "media_type"):
        ims.media_type = "IMAGE"
    ims.file_format = "PNG"
    scn.render.filepath = os.path.join(HERE, DATA["id"] + "_frames", "f_")
    bpy.ops.render.render(animation=True)
    print("encode: ffmpeg -framerate", DATA["fps"], "-i", os.path.join(HERE, DATA["id"] + "_frames", "f_%04d.png"),
          "-c:v libx264 -crf 18 -pix_fmt yuv420p", os.path.join(HERE, DATA["id"] + "_motion.mp4"))
'''


def scene_props(spec, subs, cam):
    """Posts for parallax (deterministic), foreground occluder for reveals, bench for sit_down."""
    import random
    rnd = random.Random(spec["id"])
    xs = [c["eye"] for c in cam] + [f["root"] for sb in subs for f in sb["frames"]]
    cx = sum(p[0] for p in xs) / len(xs)
    cy = sum(p[1] for p in xs) / len(xs)
    posts = []
    while len(posts) < 14:
        x, y = cx + rnd.uniform(-14, 14), cy + rnd.uniform(-14, 14)
        if all(math.dist((x, y), p[:2]) > 2.0 for p in xs[::6]):
            posts.append([round(x, 2), round(y, 2), round(rnd.uniform(1.2, 3.2), 2)])
    occ = []
    if spec["camera"]["move"] == "reveal from behind an object" and cam:
        c0, cN = cam[0], cam[-1]
        mid_eye = [(c0["eye"][i] + cN["eye"][i]) / 2 for i in range(3)]
        tgt = cam[len(cam) // 2]["target"]
        p = add(mid_eye, scale(sub(tgt, mid_eye), 0.35))
        rv = norm(cross(norm(sub(tgt, mid_eye)), [0, 0, 1]))
        p = add(p, scale(rv, -0.45))
        occ.append([round(p[0], 2), round(p[1], 2), 3.0, 0.45])
    bench = None
    for sb in subs:
        if sb["subject"].get("action") == "sit_down":
            last = sb["frames"][-1]
            pts = sb["points"](last)
            top = (pts["hip_L"][2] + pts["hip_R"][2]) / 2 - 0.1 * sb["subject"].get("height", 1.7) / 1.75
            h = math.radians(spec["heading"])
            bx, by = last["root"][0] + 0.12 * math.sin(h), last["root"][1] - 0.12 * math.cos(h)
            bench = [round(bx, 3), round(by, 3), round(top, 3), 1.4, 0.45]
    return posts, occ, bench


def blender_script(spec, subs, cam):
    s = spec
    posts, occ, bench = scene_props(s, subs, cam)
    n = len(cam)
    vf = sorted({0, n // 2, n - 1})
    data = {"id": s["id"], "fps": s["fps"], "frames": n, "res": list(RES[s["aspect"]]), "plate": s.get("plate"),
            "env": subs[0]["frames"][0]["env"] if subs else "ground", "posts": posts if not s.get("plate") else [],
            "occluders": occ, "bench": bench, "order": ORDER,
            "skeleton": {j: [p, o] for j, (p, o) in skeleton(1.75).items()},
            "camera": cam, "verify_frames": vf, "subjects": []}
    for sb in subs:
        x = sb["subject"]
        if x.get("proxy", PERSON) == PERSON:
            ver = {}
            for fi in vf:
                pts = sb["points"](sb["frames"][fi])
                ver[str(fi)] = {j: [round(c, 4) for c in pts[j]] for j in ("head", "hand_R", "ankle_L", "knee_R")}
            if not data["subjects"]:  # where the python camera model expects the head (Blender cross-check)
                aw = RES[s["aspect"]][0] / RES[s["aspect"]][1]
                for fi in vf:
                    c = cam[fi]
                    pr = project(sb["points"](sb["frames"][fi])["head"], c["eye"], look_basis(c["eye"], c["target"], c["roll"]),
                                 c["lens"], aw)
                    data.setdefault("expect_head", {})[str(fi)] = None if pr is None else [round((pr[0] + 1) / 2, 4),
                                                                                         round((pr[1] + 1) / 2, 4)]
            data["subjects"].append({"proxy": PERSON, "height": x.get("height", 1.7), "verify": ver,
                                     "frames": [{"root": f["root"], "rot": f["rot"], "pose": f["pose"]} for f in sb["frames"]]})
        else:
            size = list(x.get("size") or OBJECTS[x["proxy"]][0])
            data["subjects"].append({"proxy": x["proxy"], "shape": OBJECTS[x["proxy"]][1], "size": size,
                                     "frames": [{"root": f["root"], "rot": f["rot"]} for f in sb["frames"]]})
    summary = describe(s)
    return BLENDER.format(id=s["id"], summary=summary, data=json.dumps(data, separators=(",", ":")))


def describe(s):
    who = ", ".join(f"{x.get('label', x.get('proxy'))} ({x.get('proxy', PERSON)}: "
                    f"{x.get('action') or OBJECTS.get(x.get('proxy'), ('', '', ''))[2]})" for x in s["subjects"]) or \
          "no subject (camera only)"
    return (f"{who}; camera {s['camera']['move']} ({s['camera']['speed']}, {s['camera'].get('facing')}), "
            f"{s['framing']} framing, {s['duration']:g} s @ {s['fps']} fps, {s['aspect']}")


# ================================================================== Higgsfield request + prompt
MOTION_CLAUSE = ("The reference video is a grey clay Blender blockout used ONLY as a movement guide: copy the "
                 "{what} exactly (path, timing, speed, framing changes). Copy nothing else from it: no grey clay "
                 "surfaces, no checkerboard floor, no grey posts or blocks, no studio lighting, no dark background.")
MOTION_NEG = "grey clay skin, mannequin look, checkerboard floor, grey blockout shapes, studio backdrop"


def seedance_prompt(s, persons, note, place):
    people = [x for x in s["subjects"] if x.get("proxy", PERSON) == PERSON]
    what = ("mannequin's body movement and the camera movement" if people else
            "object's movement and the camera movement" if s["subjects"] else "camera movement")
    parts = [f"Photorealistic travel footage, one continuous {int(round(s['duration']))}-second shot, {s['aspect']}, "
             f"1080p, 24 fps, natural motion blur."]
    if s.get("start_image"):
        parts.append("The first frame is exactly the provided start photo.")
    parts.append(MOTION_CLAUSE.format(what=what))
    for i, x in enumerate(people):
        p = persons[i] if i < len(persons) else None
        parts.append(f"Replace mannequin {i + 1} with {x.get('label', AG.letter(i))} from the reference image"
                     + (f" ({AG.bible_block(p)})" if p else "") + ".")
    for x in s["subjects"]:
        if x.get("proxy", PERSON) != PERSON:
            parts.append(f"Replace the grey {x['proxy']} with the real {x.get('label') or x['proxy']} from the "
                         f"reference image, same size and material.")
    parts.append(f"Place, light and colour: exactly as in the reference photo{'s' if len(s.get('refs', [])) > 1 else ''}: "
                 f"{place}. No new landmarks, signs, text or logos.")
    if people:
        parts.append(AG.POSITIVE[0].upper() + AG.POSITIVE[1:] + ".")
        parts.append("Same enhancement level in every frame.")
        avoid = f"Avoid: {AG.NEGATIVE}, {MOTION_NEG}, new people, text, scene cuts."
    else:
        avoid = (f"Avoid: morphing, warped structures, flicker, new people or objects, text, scene cuts, CGI look, "
                 f"{MOTION_NEG}.")
    parts.append(avoid)
    text = " ".join(parts)
    limit = 1500
    if len(text) > limit:
        raise ValueError(f"{s['id']}: prompt {len(text)} chars > {limit}: shorten the place description")
    return text


def request(s, persons=(), note=None, place="as in the reference photos"):
    r = ROUTES[s["route"]]
    imgs = list(s.get("subject_images") or []) + [x for x in s.get("refs", []) if x not in (s.get("subject_images") or [])]
    vid = f"{s['id']}_motion.mp4"
    body = r["params"](imgs or ["<reference image>"], vid, s)
    if r["prompt"]:
        body["prompt"] = seedance_prompt(s, list(persons), note or {}, place)
    return {"tool": r["tool"], "model": r["model"], "body": body, "upload_first": [vid] + imgs}


# ================================================================== build
def build(spec, outdir, bible=None, approvals=None, notes_by=None, quiet=False):
    s = normalise(spec)
    os.makedirs(outdir, exist_ok=True)
    blocked = []
    persons = []
    bible = bible or {}
    who = s.get("who") or []
    if any(x.get("proxy", PERSON) == PERSON for x in s["subjects"]) and not s.get("subject_images"):
        blocked.append(f"{s['id']}: a person proxy needs the approved still of that person (subject_images), so "
                       f"consent, approval and identification can be checked; nothing is uploaded")
    if any(x.get("proxy", PERSON) == PERSON for x in s["subjects"]) and s.get("subject_images"):
        for img in s["subject_images"]:
            note = (notes_by or {}).get(img) or {"file": img, "people": len(who), "who": who}
            blocked += AG.check_people(note, bible, approvals or {})
        persons = [bible[p] for p in who if p in bible]
    for x, p in zip([x for x in s["subjects"] if x.get("proxy", PERSON) == PERSON], persons):
        x["label"] = p["label"]  # labels only: names never leave this machine
    subs, cam, d0, gp = tracks(s)
    probs, metrics = qa(s, subs, cam, gp)
    script = blender_script(s, subs, cam)
    path = os.path.join(outdir, f"{s['id']}_blender.py")
    open(path, "w").write(script)
    compile(script, path, "exec")
    req = None
    if not blocked:
        note = (notes_by or {}).get(s.get("start_image") or "")
        place = (note or {}).get("location_detail") or (note or {}).get("subject") or s.get("place") or \
            "as in the reference photos"
        req = request(s, persons, note, place)
    res = {"id": s["id"], "spec": {k: v for k, v in s.items()}, "summary": describe(s), "script": path,
           "distance_m": d0, "metrics": metrics, "problems": probs, "blocked": blocked, "request": req,
           "notes": s["notes"]}
    json.dump(res["spec"], open(os.path.join(outdir, f"{s['id']}_spec.json"), "w"), indent=1)
    if not quiet:
        print(f"{s['id']}: {res['summary']} -> {path} | route {s['route']} | "
              f"{'QA OK' if not probs else 'QA: ' + '; '.join(probs[:3])}"
              + (f" | BLOCKED: {blocked[0]}" if blocked else ""))
    return res


def card_md(r):
    s = r["spec"]
    L = [f"## {r['id']} · {s.get('shot_label', '')}".rstrip(" ·"), "",
         f"**Motion:** {r['summary']}", f"**Route:** {s['route']} ({ROUTES[s['route']]['model']}): "
                                       f"{ROUTES[s['route']]['needs']}",
         f"**Blender:** `blender -b -P {os.path.basename(r['script'])}` → `{s['id']}_motion.mp4` "
         f"({RES[s['aspect']][0]}x{RES[s['aspect']][1]}, {s['fps']} fps, {s['duration']:g} s). "
         f"Check first with `-- --preview` (3 stills) or `-- --no-render`.",
         f"**QA:** {'pass' if not r['problems'] else 'FAIL: ' + '; '.join(r['problems'])} · camera distance "
         f"{r['distance_m']} m · " + " · ".join(f"{k} {v}" for k, v in r["metrics"].items())]
    if r["notes"]:
        L.append("**Changed by the rules:** " + "; ".join(r["notes"]))
    if r["blocked"]:
        L += ["", "**BLOCKED (nothing is uploaded):**"] + [f"- {b}" for b in r["blocked"]]
    elif r["request"]:
        q = r["request"]
        L += ["", f"**Upload first** (media_upload → media_confirm): {', '.join(q['upload_first'])}",
              f"**Estimate before running:** `estimate_video_cost` with the same parameters (if the estimator does not "
              f"cover `{q['tool']}`, say so and show the price from Higgsfield before submitting). Wait for approval.",
              f"**Request** (`{q['tool']}`):", "```json", json.dumps(q["body"], indent=1), "```"]
    L += ["", "**Result check:** gate vs the approved still (identity ≥ 9) + `motion_reference.py check` (movement "
              "follows the blockout); grey or checker patterns in the result = regenerate; 3 failures = the real "
              "photo with a Blender 2.5D parallax move.", ""]
    return "\n".join(L)


def write_cards(results, path, title="Motion references (Blender → Higgsfield)"):
    L = [f"# {title}", "",
         "Each generated shot's movement is designed in Blender as a grey clay blockout (motion only), then sent to "
         "Higgsfield with the real reference image: the proxy is replaced by the person or object, the look comes from "
         "the photo. Nothing paid runs before the credit estimate is approved.", "",
         "| ID | Motion | Route | QA |", "|---|---|---|---|"]
    for r in results:
        L.append(f"| {r['id']} | {r['summary']} | {r['spec']['route']} | "
                 f"{'BLOCKED' if r['blocked'] else 'pass' if not r['problems'] else 'FAIL'} |")
    L.append("")
    L += [card_md(r) for r in results]
    open(path, "w").write("\n".join(L) + "\n")


# ================================================================== auto: one spec per generation request
def action_from(note):
    text = " ".join(str(note.get(k) or "") for k in ("action", "motion", "subject")).lower()
    for w, a in ACTION_WORDS:
        if w in text:
            return a
    return "stand_idle"


def auto_specs(requests, anim_log, notes, camera_plan, missing, aspect, fps=FPS_DEFAULT):
    """One motion spec per animated photo + one camera-only spec per missing shot."""
    note_by = {n["file"]: n for n in notes}
    cam_by = {}
    for c in camera_plan or []:
        cam_by.setdefault(c["file"], c)
    specs = []
    for q in requests:
        src = (anim_log.get(str(q["index"])) or {}).get("file") or q.get("file")
        if not src or src not in note_by:
            continue
        n = note_by[src]
        c = cam_by.get(src, {})
        dur = max(MIN_DUR, float(q["params"].get("duration", 5)))
        view = " ".join(str(n.get(k) or "") for k in ("subject", "camera_angle")).lower()
        elev = 70.0 if any(w in view for w in ("top-down", "from above", "overhead", "aerial", "bird's-eye")) else \
            30.0 if "high angle" in view else 0.0
        npeople = n.get("people") if isinstance(n.get("people"), int) else 0
        who = n.get("who") or []
        subj = [{"proxy": PERSON, "label": AG.letter(i), "height": 1.7, "action": action_from(n)} for i in range(npeople)]
        spec = {"id": f"MR{len(specs) + 1:02d}", "key": src, "shot_label": f"animate {src}", "duration": dur, "fps": fps,
                "aspect": aspect, "subjects": subj, "who": who,
                "camera": {"move": c.get("move", "push-in"), "speed": c.get("speed", "slow"),
                           "facing": "toward", "elevation": elev}, "start_image": src, "refs": [src]}
        if subj:
            spec["subject_images"] = [src]
        specs.append(spec)
    for m in missing or []:
        specs.append({"id": f"MR{len(specs) + 1:02d}", "key": m["id"], "shot_label": f"missing shot {m['id']} ({m['kind']})",
                      "duration": 5.0, "fps": fps, "aspect": aspect, "subjects": [], "refs": list(m.get("refs", [])),
                      "camera": {"move": "slider move" if "texture" in m.get("kind", "") else "drone-style rise",
                                 "speed": "slow"}, "framing": "wide", "route": "seedance_omni",
                      "place": "the same location as the reference photos"})
    return specs


# ================================================================== check: does the result follow the blockout?
def camera_curve(path, n=48):
    import cv2
    import numpy as np
    cap = cv2.VideoCapture(path)
    prev, dx, dy = None, [], []
    while True:
        ok, fr = cap.read()
        if not ok:
            break
        g = cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY)
        h, w = g.shape
        g = cv2.resize(g, (160, max(2, int(160 * h / w)))).astype("float32")
        if prev is not None:
            (x, y), _ = cv2.phaseCorrelate(prev, g)
            dx.append(x)
            dy.append(y)
        prev = g
    cap.release()
    if len(dx) < 4:
        return None
    cx, cy = np.cumsum(dx), np.cumsum(dy)
    idx = np.linspace(0, len(cx) - 1, n)
    return np.interp(idx, np.arange(len(cx)), cx), np.interp(idx, np.arange(len(cy)), cy)


def check(ref, result):
    import numpy as np
    a, b = camera_curve(ref), camera_curve(result)
    if a is None or b is None:
        return {"error": "too few frames"}

    def corr(u, v):
        if np.std(u) < 0.5 and np.std(v) < 0.5:
            return 1.0  # both nearly static
        if np.std(u) < 1e-6 or np.std(v) < 1e-6:
            return 0.0
        return float(np.corrcoef(u, v)[0, 1])
    wx = float(np.ptp(a[0])) + 1e-6
    wy = float(np.ptp(a[1])) + 1e-6
    score = (corr(a[0], b[0]) * wx + corr(a[1], b[1]) * wy) / (wx + wy)
    return {"motion_match": round(score, 3), "verdict": "follows the blockout" if score >= 0.7 else
            "does not follow the blockout: regenerate (or score it down in the gate)",
            "note": "an aid to Claude's visual gate score, never a replacement"}


# ================================================================== CLI
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    sp.add_parser("actions")
    b = sp.add_parser("build")
    b.add_argument("--spec", required=True, help="JSON spec or list of specs")
    b.add_argument("--out", required=True)
    b.add_argument("--story", help="story dir (character_bible.json, approvals.json, vision_notes.json)")
    au = sp.add_parser("auto")
    au.add_argument("--story", required=True)
    au.add_argument("--production", required=True)
    au.add_argument("--aspect", default=None)
    c = sp.add_parser("check")
    c.add_argument("--ref", required=True)
    c.add_argument("--result", required=True)
    a = ap.parse_args()
    if a.cmd == "actions":
        print("PEOPLE ACTIONS:\n" + "\n".join(f"  {k:12s} {v[0]} (framing {v[1]})" for k, v in ACTIONS.items()))
        print("OBJECTS:\n" + "\n".join(f"  {k:8s} {v[0]} m, default {v[2]}" for k, v in OBJECTS.items()))
        print("OBJECT ACTIONS:\n" + "\n".join(f"  {k:12s} {v}" for k, v in OBJECT_ACTIONS.items()))
        print("CAMERA:\n" + "\n".join(f"  {k:30s} {v}{'' if k in FACE_SAFE else '   [not for people]'}"
                                      for k, v in CAMERA.items()))
        print("ROUTES:\n" + "\n".join(f"  {k:22s} {v['model']}: {v['needs']}" for k, v in ROUTES.items()))
        return
    if a.cmd == "check":
        print(json.dumps(check(a.ref, a.result), indent=1))
        return
    story = a.story
    bible = AG.load_bible(os.path.join(story, "character_bible.json")) if story else {}
    apf = os.path.join(story, "approvals.json") if story else None
    approvals = json.load(open(apf)) if apf and os.path.exists(apf) else {}
    nf = os.path.join(story, "vision_notes.json") if story else None
    notes = json.load(open(nf))["photos"] if nf and os.path.exists(nf) else []
    notes_by = {n["file"]: n for n in notes}
    if a.cmd == "build":
        specs = json.load(open(a.spec))
        specs = specs if isinstance(specs, list) else [specs]
        out = a.out
    else:
        g = json.load(open(os.path.join(story, "generation_plan.json")))
        lf = os.path.join(story, "animation_log.json")
        log = json.load(open(lf)) if os.path.exists(lf) else {}
        cf = os.path.join(a.production, "camera_plan.json")
        cam = json.load(open(cf)) if os.path.exists(cf) else []
        mf = os.path.join(a.production, "missing_shots.json")
        miss = json.load(open(mf)).get("missing_shots", []) if os.path.exists(mf) else []
        aspect = a.aspect or (g["requests"][0]["params"].get("aspect_ratio") if g.get("requests") else "9:16")
        specs = auto_specs(g.get("requests", []), log, notes, cam, miss, aspect)
        out = os.path.join(a.production, "motion_refs")
    res = [build(s, out, bible, approvals, notes_by) for s in specs]
    write_cards(res, os.path.join(out, "motion_refs.md"))
    json.dump([{k: v for k, v in r.items() if k != "spec"} for r in res], open(os.path.join(out, "motion_refs.json"), "w"),
              indent=1)
    print(f"{len(res)} motion references -> {out}/motion_refs.md")


if __name__ == "__main__":
    main()
