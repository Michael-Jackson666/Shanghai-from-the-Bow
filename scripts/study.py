"""迎浪 · 从船上看 12 至 17 秒。仅在 Blender 后台运行，输出到一个新的 .blend 文件。"""

import sys
from math import cos, pi, radians, sin
from pathlib import Path

import bpy

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import motion as mv


def add(name, data=None, parent=None):
    ob = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(ob)
    ob.parent = parent
    return ob


def surface(ob, color, roughness, metal=0):
    mat = bpy.data.materials.new(ob.name)
    mat.diffuse_color = (*color, 1)
    bsdf = next(node for node in mat.node_tree.nodes if node.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = mat.diffuse_color
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metal
    ob.data.materials.append(mat)


def mesh(name, vertices, faces, parent=None):
    data = bpy.data.meshes.new(name)
    data.from_pydata(vertices, [], faces)
    return add(name, data, parent)


def deck(body):
    # 船体局部 +Y 向前，甲板高 1.17 米。外缘和两道扶手共用同一条船首曲线。
    def point(a, z, k=0.946):
        return 2.03*k*sin(a), 2.74 + 2.98*k*cos(a)*(1 - 0.17*sin(a)**2), 1.17 + z

    angles = [i*pi/96 for i in range(48, -49, -1)]
    top = [(-1.92, -5.84, 1.17), (1.92, -5.84, 1.17)] + [point(a, 0, 1) for a in angles]
    n = len(top)
    bottom = [(0.73*x, 0.73*y, -0.75) for x, y, _ in top]
    walls = [(i, (i+1) % n, (i+1) % n+n, i+n) for i in range(n)]
    floor = mesh("甲板", bottom + top, walls + [tuple(range(n, n*2))], body)
    surface(floor, (0.49, 0.26, 0.12), 0.55)

    def pipe(name, points, radius):
        data = bpy.data.curves.new(name, "CURVE")
        data.dimensions, data.bevel_depth, data.bevel_resolution = "3D", radius, 3
        line = data.splines.new("POLY")
        line.points.add(len(points)-1)
        for knot, xyz in zip(line.points, points):
            knot.co = (*xyz, 1)
        surface(add(name, data, body), (0.84, 0.89, 0.91), 0.19, 0.85)

    for h, rise, radius in [(0.412, 0.355, 0.022), (0.268, 0.144, 0.011), (0.07, 0, 0.08)]:
        rail = [point(a, h + rise*sin(a)**2) for a in angles]
        pipe("栏杆", [(1.92, -5.7, 1.17+h+rise)] + rail + [(-1.92, -5.7, 1.17+h+rise)], radius)
    for a in (-1.5, -1.035, -0.665, -0.232, 0.232, 0.665, 1.035, 1.5):
        pipe("立柱", [point(a, 0), point(a, 0.412 + 0.355*sin(a)**2)], 0.019)


def river():
    # 沿航迹铺固定网格，近处每隔 17 厘米采样，远处逐渐拉开。
    half = [0.17*i for i in range(101)]
    for i in range(65):
        half.append(half[-1] + 0.17*1.1**i)
    axis = [-u for u in half[:0:-1]] + half
    vertices = [(*mv.hull(14.5, x, y), 0) for y in axis for x in axis]
    n = len(axis)
    faces = [(i, i+1, i+n+1, i+n) for i in range(n*(n-1)) if i % n < n-1]
    water = mesh("江面", vertices, faces)
    surface(water, (0.015, 0.064, 0.078), 0.073)
    water.data.polygons.foreach_set("use_smooth", [True]*len(faces))

    # 同一条 height()，在 CPU 上驱动船身，在几何节点里驱动水面。
    tree = bpy.data.node_groups.new("波高场", "GeometryNodeTree")
    for io in ("INPUT", "OUTPUT"):
        tree.interface.new_socket(name="Geometry", in_out=io, socket_type="NodeSocketGeometry")
    water.modifiers.new("风浪与尾波", "NODES").node_group = tree
    levels = {}

    def node(kind, inputs=(), op=None):
        obj = tree.nodes.new(kind)
        if op:
            obj.operation = op
        level = 0
        for i, value in enumerate(inputs):
            if isinstance(value, Field):
                tree.links.new(value.socket, obj.inputs[i])
                level = max(level, value.level+1)
            elif value is not None:
                obj.inputs[i].default_value = value
        obj.location = (level*200, -levels.get(level, 0)*220)
        levels[level] = levels.get(level, 0)+1
        return [Field(socket, level) for socket in obj.outputs]

    class Field:
        def __init__(self, socket, level):
            self.socket, self.level = socket, level

        def __add__(self, b): return node("ShaderNodeMath", (self, b), "ADD")[0]
        def __sub__(self, b): return node("ShaderNodeMath", (self, b), "SUBTRACT")[0]
        def __mul__(self, b): return node("ShaderNodeMath", (self, b), "MULTIPLY")[0]
        def __truediv__(self, b): return node("ShaderNodeMath", (self, b), "DIVIDE")[0]
        __radd__ = __add__
        __rmul__ = __mul__

    def cosine(x): return node("ShaderNodeMath", (x,), "COSINE")[0]
    def gaussian(x): return node("ShaderNodeMath", (-1*x*x,), "EXPONENT")[0]

    x, y, _ = node("ShaderNodeSeparateXYZ", node("GeometryNodeInputPosition"))
    seconds = (node("GeometryNodeInputSceneTime")[1] - 1) / mv.FPS
    height = mv.height(x, y, seconds, cosine, gaussian)
    offset = node("ShaderNodeCombineXYZ", (0, 0, height))[0]
    waves = node("GeometryNodeSetPosition", (node("NodeGroupInput")[0], None, None, offset))
    node("NodeGroupOutput", waves)


def animate(scene):
    # 航迹、起伏、转头、仰角分别记在四级父子对象上，机位随船一起摇。
    track = add("航迹")
    body = add("船身", parent=track)
    deck(body)
    head = add("转头", parent=body)
    head.location = (0, 2.82, 1.17 + 1.18)
    cam = scene.camera = add("视线", bpy.data.cameras.new("船头"), head)
    cam.data.lens, cam.data.sensor_width, cam.data.clip_end = 25, 36, 2000
    for r in mv.bake()[scene.frame_start-1:scene.frame_end]:
        track.location = (r["x"], r["y"], 0)
        track.rotation_euler.z = -radians(r["heading"])
        body.location.z = r["heave"]
        body.rotation_euler = (radians(r["pitch"]), radians(r["roll"]), 0)
        head.rotation_euler.z = radians(r["heading"] - r["pan"])
        cam.rotation_euler.x = pi/2 + radians(r["tilt"])
        for ob in (track, body, head, cam):
            ob.keyframe_insert("rotation_euler", frame=r["frame"])
            if ob in (track, body):
                ob.keyframe_insert("location", frame=r["frame"])


def sky(scene):
    # 地平线留一线暖色，让行进的波峰在反光里显形。
    scene.world = bpy.data.worlds.new("天光")
    scene.world.color = (0.53, 0.72, 0.87)
    tree = scene.world.node_tree
    bg = next(node for node in tree.nodes if node.type == "BACKGROUND")
    coords = tree.nodes.new("ShaderNodeTexCoord")
    z = tree.nodes.new("ShaderNodeSeparateXYZ")
    ramp = tree.nodes.new("ShaderNodeValToRGB")
    coords.location, z.location, ramp.location = (-960, 0), (-740, 0), (-520, 0)
    warm, cool = ramp.color_ramp.elements
    warm.color, cool.color, cool.position = (1.5, 0.84, 0.42, 1), (0.16, 0.41, 0.7, 1), 0.28
    tree.links.new(coords.outputs["Generated"], z.inputs[0])
    tree.links.new(z.outputs[2], ramp.inputs[0])
    tree.links.new(ramp.outputs[0], bg.inputs[0])
    sun = add("日光", bpy.data.lights.new("日光", "SUN"))
    sun.data.energy, sun.rotation_euler = 1.4, (1.38, 0, -0.62)
    sun.data.color = (1, 0.63, 0.28)


def build():
    if not bpy.app.background or "--factory-startup" not in sys.argv or "--" not in sys.argv:
        raise SystemExit("请用 Blender --background --factory-startup 调用，末尾加 -- 输出文件.blend")
    output, = sys.argv[sys.argv.index("--")+1:]
    dest = Path(output)
    if dest.suffix != ".blend" or dest.exists() or dest.is_symlink():
        raise ValueError("请指定一个新的 .blend 文件名")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.frame_start, scene.frame_end = 12*mv.FPS+1, 17*mv.FPS+1
    scene.render.fps = mv.FPS
    scene.render.engine = "CYCLES"
    scene.render.use_stamp_filename = False  # 导出静帧时不携带本机工程路径
    scene.cycles.samples, scene.cycles.max_bounces = 4, 2
    scene.render.resolution_x, scene.render.resolution_y = 960, 540
    sky(scene)
    animate(scene)
    river()
    encounter = round(mv.HIT*mv.FPS)+1
    scene.timeline_markers.new("迎浪", frame=encounter)
    scene.frame_set(encounter)
    for area in bpy.context.screen.areas:
        if area.type == "VIEW_3D":
            view = area.spaces.active
            view.shading.background_type = "WORLD"
            view.overlay.show_overlays = False
            view.region_3d.view_perspective = "CAMERA"
    bpy.ops.wm.save_as_mainfile(filepath=str(dest.resolve()))


if __name__ == "__main__":
    build()
