"""船头看上海 · 一条航迹，两个时段。首帧为第 1 帧，t 从 0 秒起算。"""

import argparse
import csv
import json
import sys
from math import atan2, cos, degrees, exp, radians, sin, sqrt, tau
from pathlib import Path

CONFIG = Path(__file__).resolve().parents[1] / "config" / "voyage.json"
C = json.loads(CONFIG.read_text(encoding="utf-8"))
FPS, FRAMES, START = C["fps"], C["frames"], C["night_start"]
BOW = 5.74  # 船首距船体坐标原点的纵向距离，米


def track(t):
    """返回东移、北移（米）与船首方位（从正北顺时针，弧度）。"""
    start, middle = map(radians, C["bearing"])
    rate = (middle - start) / START
    angle = start + t * rate
    if rate == 0:
        return t * C["speed"] * sin(start), t * C["speed"] * cos(start), start
    x = (cos(start) - cos(angle)) * C["speed"] / rate
    y = (sin(angle) - sin(start)) * C["speed"] / rate
    return x, y, angle


def hull(t, star=0, forward=0):
    """把船上一个点投到江面坐标，右舷、船首方向为正。"""
    x, y, a = track(t)
    return x + cos(a) * star + sin(a) * forward, y - sin(a) * star + cos(a) * forward


def target(t, knots):
    """三次 Hermite 插值。每个控制点依次为时间、角度、角速度。"""
    for (a, x, d), (b, y, e) in zip(knots, knots[1:]):
        if t <= b:
            break
    u = (t - a) / (b - a)
    return x + (y - x) * u * u * (3 - 2*u) + (b - a) * u * (1 - u) * ((1 - u)*d - u*e)


def join(axis):
    # 夜段首点继承日段结束时的视线与切线，夜段其余控制点按局部秒数计。
    day = C["day"][axis]
    step = 0.0001
    slope = (target(START + step, day) - target(START - step, day)) / (2 * step)
    return [(0, target(START, day), slope)] + C["night"][axis]


NIGHT = {axis: join(axis) for axis in ("pan", "tilt")}


def gaze(t):
    """视线方位和仰角（度）。微小的手持摆动始终使用全片时间。"""
    curves, local = (C["day"], t) if t <= START else (NIGHT, t - START)
    pan = target(local, curves["pan"]) + 0.082*sin(1.27*t) + 0.044*sin(0.69*t + 2.1)
    tilt = target(local, curves["tilt"]) + 0.076*sin(1.56*t - 0.5) + 0.032*cos(2.41*t)
    return pan, tilt


# 工作艇转弯后，先前沿原航向留下的尾波仍在传播。
HIT = C["encounter"]
EX, EY = hull(HIT, 0, BOW)
SPEED = C["work_speed"]
HEADING, ANGLE = radians(C["work_heading"]), radians(C["wake_angle"])
KX, KY = cos(HEADING - ANGLE), -sin(HEADING - ANGLE)


def launch(t):
    """工作艇沿圆弧转过 38 度，随后直行。"""
    turn = radians(38)
    yaw = HEADING + turn * min(1, max(0, (t + 1.5) / 12))
    radius = 12 * SPEED / turn
    offset = 12 + (-1.5 - HIT) * SPEED
    x = EX + C["trail"] * sin(HEADING - ANGLE) + offset * sin(HEADING)
    y = EY + C["trail"] * cos(HEADING - ANGLE) + offset * cos(HEADING)
    drift = (max(0, t - 10.5) + min(0, t + 1.5)) * SPEED
    return (x + radius * (cos(HEADING) - cos(yaw)) + drift * sin(yaw),
            y + radius * (sin(yaw) - sin(HEADING)) + drift * cos(yaw))


def residual(x, y, t):
    """点到尾波主波峰线的有符号距离，米。"""
    return (x - EX)*KX + (y - EY)*KY - (t - HIT)*SPEED*sin(ANGLE)


def wave(length, amplitude, direction, phase):
    # 波长和振幅以米计，方向以度计，初相位以弧度计。
    k = tau / length
    a = radians(direction)
    omega = sqrt(9.806 * k) + 0.22 * k * cos(a)
    return k * sin(a), k * cos(a), omega, phase, amplitude


WAVES = [wave(*row) for row in C["swell"]]


def gaussian(u):
    return exp(-u * u)


def height(x, y, t, cosine=cos, gaussian=gaussian, wake_only=False):
    """14 列行波与工作艇的两道尾波共同决定水位（米）。可传入几何节点运算。"""
    r = residual(x, y, t)
    wake = (0.139 * gaussian(r / 2.93) * cosine(0.865 * r)
            + 0.062 * gaussian((r - 4.6) / 2.1) * cosine(1.37 * (r - 4.6)))
    if wake_only:
        return wake
    return wake + sum(a * cosine(x*i + y*j - w*t + p) for i, j, w, p, a in WAVES)


def equilibrium(t):
    """八个采样点给出船体的目标升沉、纵摇和横摇。"""
    def sample(u, v):
        return height(*hull(t, u, v), t)

    def side(u):
        return 0.50 * sample(u, 0) + 0.25 * (sample(u, -2.6) + sample(u, 2.6))

    fore, aft = sample(0, 4.65), sample(0, -4.65)
    left, right = side(-1.98), side(1.98)
    heave = (fore + aft + left + right) / 4
    pitch = atan2(fore - aft, 9.3) * 0.79
    roll = atan2(left - right, 3.96) * (0.526 + 0.25 * exp(-((t - HIT - 1.1) / 1.71)**2))
    return heave, pitch, roll


def bake():
    """以 120 Hz 积分，预跑 8 秒，再按成片帧率采样。换光时不重置船体。"""
    hz = 120
    if hz % FPS:
        raise ValueError("帧率须整除 120 Hz")
    stride, dt = hz // FPS, 1 / hz
    # 各轴依次为固有角频率和阻尼比。先更新速度，再用新速度更新位置。
    response = ((3.7, 0.73), (3.32, 0.71), (2.67, 0.70))
    state, velocity = [0.0] * 3, [0.0] * 3
    rows = []
    for tick in range(-8 * hz, FRAMES * stride):
        t = tick * dt
        goal = equilibrium(t)
        for i, (rate, damping) in enumerate(response):
            force = rate * rate * (goal[i] - state[i]) - 2 * rate * damping * velocity[i]
            velocity[i] += dt * force
            state[i] += dt * velocity[i]
        if tick < 0 or tick % stride:
            continue

        x, y, az = track(t)
        pan, tilt = gaze(t)
        work_x, work_y = launch(t)
        splash = exp(-((t - HIT - 0.22) / 0.39)**2) + 0.51 * exp(-((t - HIT - 1.14) / 0.56)**2)
        rows.append(dict(
            frame=tick // stride + 1, t=t, x=x, y=y, heading=degrees(az),
            heave=state[0], pitch=degrees(state[1]), roll=degrees(state[2]),
            pan=pan, tilt=tilt, crest=residual(*hull(t, 0, BOW), t),
            foam=min(1, 0.35 + 0.49*splash + 0.8*abs(velocity[0])),
            splash=splash, wind=0.92 + 0.075*sin(t*1.43) + 0.13*sin(t*0.62 + 0.1),
            work_x=work_x, work_y=work_y,
        ))
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", action="store_true", help="将全片运动表输出为 CSV")
    args = parser.parse_args()
    rows = bake()
    if args.csv:
        writer = csv.DictWriter(sys.stdout, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
        return
    print(" 帧号    时间/s   航向/°   升沉/m   纵摇/°   横摇/°   视线/°")
    # 静帧、遇浪与延迟的摇摆、钟响与换光，共用同一张全局时间表。
    for frame in (1, 121, 289, round(HIT*FPS)+1, 377, 402, 416, 708,
                  718, 720, 721, 733, 1057, 1321, 1417, FRAMES):
        row = rows[frame-1]
        print(("{frame:5}  {t:8.3f}  {heading:7.2f}  {heave:+7.3f}  {pitch:+7.3f}"
               "  {roll:+7.3f}  {pan:7.2f}").format(**row))


if __name__ == "__main__":
    main()
