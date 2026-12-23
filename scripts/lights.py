"""钟响亮灯 · 在终端逐帧查看混音与灯组的时序。仅计算控制值。"""

from bisect import bisect_right
from math import floor, hypot

from motion import FPS, START

BELL = START - 3 / FPS
# 48 kHz 混音中，原有配乐与环境声一起为钟响让出空间。单位为秒和 dB。
DUCK = [(29.12, 0), (29.45, -0.48), (29.81, -2.95), (BELL, -4.9),
        (30.18, -4.5), (30.47, -3.12), (30.84, -1.58), (31.67, -0.25), (32.12, 0)]
LEAD = {"Shore": -0.088, "Tree": -0.043, "Line": -0.043}


def clip(x):
    return min(1, max(0, x))


def duck_db(t):
    """原混音的电平变化，钟声另加。"""
    i = bisect_right([time for time, _ in DUCK], t)
    if i == 0 or i == len(DUCK):
        return 0
    (a, v), (b, w) = DUCK[i-1:i+1]
    return v + (w-v) * (t-a) / (b-a)


def blend(t, a, b):
    u = clip((t-a) / (b-a))
    return u*u * (3-2*u)


def layers(t):
    """同一时刻的日景调色、暮色补渲、夜景三层画面权重。"""
    dusk = blend(t, 29.0, 29.91)
    night = blend(t, 30.50, 30.70)
    return 1-dusk, dusk-night, night


def sector(x, y, z):
    """按世界坐标划分七组，画面从右到左。镜面反射也使用发光点的坐标。"""
    dx, dy = x-52, y+110
    length = hypot(dx, dy, z)
    dot = (-0.811*dx - 0.585*dy) / length if length else 0
    return floor(6.98 * clip((0.59-dot) / 1.18))


def light(t, group, z=4, kind="Office"):
    """从暗部底色到夜景材质的混合权重，复现 Blender Map Range 的 Smoother Step。"""
    rise = 0.063 * clip((z-4) / 166)
    onset = START + LEAD.get(kind, -0.016) + 0.053*group + rise
    u = clip((t-onset) / 0.163)
    return u**3 * (10 - 15*u + 6*u*u)


def main():
    print("帧号    时间/s   原混音/dB    岸灯       低窗       高窗   （每列从画面右侧向左）")
    shades = "·░▒▓█"
    for frame in range(round(BELL*FPS)+1, START*FPS+15):
        t = (frame-1) / FPS
        rows = []
        for z, kind in [(4, "Shore"), (4, "Office"), (170, "Office")]:
            rows.append("".join(shades[round(4*light(t, n, z, kind))] for n in range(7)))
        lamps = "    ".join(rows)
        mark = {BELL: "钟响", START: "重拍"}.get(t, "")
        print(f"{frame:4}   {t:7.3f}     {duck_db(t):5.2f}      {lamps}  {mark}".rstrip())


if __name__ == "__main__":
    main()
