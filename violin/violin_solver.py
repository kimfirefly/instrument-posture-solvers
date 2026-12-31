"""
小提琴演奏姿势 · 连续自适应求解器（坐姿）

与 solver.py（钢琴）/ guitar_solver.py（坐姿吉他）同架构。

★ 关键差异：小提琴没有"坐凳高度"那样的单一自由度。
  琴身搁在锁骨上，解剖结构直接固定了位置。
  所以本求解器的性质是 —— 几何部分是「精确解算」，姿势部分是「可行性检查」。
  这与前两个乐器不同，不要期待同样的"解出一个唯一值"。
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core import semi_at as core_semi_at   # noqa: E402
from core import (                    # noqa: E402  共享核心
    Anthropometry, exp_pos, string_for as core_string_for,
    nn, NAMES, VIOLIN_TUNING,
    C_UA, C_FA, C_HL, C_SHW,
)

# ── 乐器专属常量（米）──
SCALE_LEN  = 0.328     # 弦长：弦枕→琴桥（标准小提琴 328mm）
NECK_LEN   = 0.130     # 琴身顶端→弦枕
BODY_LEN   = 0.356     # 琴身全长
FB_LEN     = 0.270     # 指板可用长度（弦枕→末端）
BRIDGE_CLR = 0.050     # 弓毛距琴桥的甜区距离 40–60mm
BOW_LEN    = 0.729     # 弓长

TUNING = [('G', 55), ('D', 62), ('A', 69), ('E', 76)]   # 纯五度
NAMES = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B']

C_SHW      = 0.250   # 肩宽 / H
C_UA = 0.186           # 上臂 / H
C_FA = 0.146           # 前臂 / H
C_HL = 0.108           # 手长 / H


# ══════════════════════════════════════════════════════════
# 指数核心：与吉他同公式，仅 L 不同
# ══════════════════════════════════════════════════════════
def stop_point(n_semi, L=SCALE_LEN):
    """空弦上 +n 半音的按弦点距弦枕距离（米）"""
    return exp_pos(n_semi, L)


def semi_at(x, L=SCALE_LEN):
    """弦上距弦枕 x 处的音高偏移（半音，连续解）"""
    return core_semi_at(x, L)


def semitones_spanning(dx, L=SCALE_LEN):
    """弦上 dx 长度对应多少半音（连续解，不取整）"""
    return semi_at(dx, L) - semi_at(0, L) if dx <= 0 else 0


# ══════════════════════════════════════════════════════════
# 弦选择 + 手位
# ══════════════════════════════════════════════════════════
def string_for(note, prefer='high'):
    """选弦：返回 (弦名, 空弦音高, 弦上偏移半音)

    prefer='high' → 尽量用低弦（音准稳定、换弦少）
    prefer='low'  → 尽量用高弦（音色亮）
    """
    return core_string_for(note, TUNING, prefer)


def hand_frame(notes_seq, hl, cal=None):
    """手位调度：左手沿指板滑动的位置序列。

    小提琴的换手位是「滑动」而非「跳跃」，所以这里输出的是
    连续的手位偏移量（弦上 mm），不是离散的把位号。
    """
    span = (0.42 * hl) if hl else 0.08     # 四指沿弦的跨度（标定）
    frames, cur = [], None
    for nt in notes_seq:
        sname, open_note, off = string_for(nt)
        x = stop_point(off)
        if cur is None:
            cur = x
        # 手位须让 0 指能落在目标点附近；超出指尖跨度则平移手位
        target = x
        while target < span * 0.25:          # 目标太靠近弦枕 → 手位下移
            target += span
        while target > FB_LEN - 0.01 and target > 0:
            target -= span
        frames.append((nt, sname, off, x, target))
    return frames


# ══════════════════════════════════════════════════════════
# 姿势检查（不是解算）
# ══════════════════════════════════════════════════════════
class ViolinCal:
    tilt_ok      = (0.26, 0.52)    # 琴颈仰角舒适窗 rad (15°–30°)
    tilt_pref    = 0.38            # 偏好 22°
    yaw_ok       = (0.31, 0.61)    # 琴身相对正左方向的前倾 rad (18°–35°)
    fb_tilt      = 0.11            # 指板相对琴身面板的抬角 rad (~6°)
    bow_arm_ok   = 0.35            # 右弓臂外展上限 rad
    bow_ext      = 0.72            # 弓臂伸展系数（弓臂长期伸展，比钢琴肘大）


def check_posture(H, hl=None, cal=ViolinCal()):
    """小提琴姿势 = 可行性检查。返回可行带 + 冲突提示。"""
    hl = C_HL * H if hl is None else hl
    shw = C_SHW * H * 0.5
    ua = C_UA * H
    notes, bands = [], {}

    # ── 琴颈仰角：宽可行带 + 弓臂间隙约束 ──
    lo, hi = cal.tilt_ok
    bands['tilt'] = (math.degrees(lo), math.degrees(hi))
    if lo > cal.bow_arm_ok:
        notes.append("⚠️ 仰角下限超出弓臂外展能力")
    if not (lo <= cal.tilt_pref <= hi):
        notes.append("⚠️ 偏好角落在舒适窗外，需检查弓的弦间间隙")

    # ── 左手够到弦枕：几乎恒成立，但极小角色可能吃紧 ──
    neck_reach = shw * 0.35 + NECK_LEN          # 肩→弦枕水平距近似
    arm_reach = (ua + 0.45 * hl) * 0.80         # 舒适伸展
    if neck_reach > arm_reach:
        notes.append(f"❌ 左手够不到弦枕（需 {neck_reach*1000:.0f} mm，"
                     f"舒适伸展仅 {arm_reach*1000:.0f} mm）→ 需微调持琴角")

    # ── 弓臂横跨身体的量级检查（筛查用，非标定测量）──
    # 小提琴唯一的体态瓶颈：右手必须横跨身体去够左肩上的弓根。
    # 这里只做「量级」判断——绝对毫米数未经真实参考标定，仅用于筛掉明显不可行的角色。
    cross = 1.55 * shw                                  # 右肩 → 琴身中线的横向距
    bow_cap = (ua + C_FA * H + 0.40 * hl) * cal.bow_ext
    bow_ok = cross <= bow_cap
    bow_slack = (bow_cap - cross) / bow_cap
    if not bow_ok:
        notes.append(f"❌ 弓臂横跨距离 {cross*1000:.0f} mm 超过伸展上限 "
                     f"{bow_cap*1000:.0f} mm → 必然抬肩/夹腋，需改持琴位或改用更小的琴")
    elif bow_slack < 0.12:
        notes.append(f"⚠️ 弓臂余量仅 {bow_slack*100:.0f}% → 极限运弓会抬肩，"
                     f"建议降低琴颈仰角或前移持琴点")

    # ── 手位滑动范围（连续）──
    finger_span = 0.42 * hl
    frames_slide = max(1, int((FB_LEN - finger_span) / max(finger_span, 1e-6)))
    slide_semis = semi_at(FB_LEN - finger_span) - semi_at(finger_span)

    return dict(H=H, hl=hl, bands=bands, tilt_deg=math.degrees(cal.tilt_pref),
                neck_reach_mm=neck_reach * 1000, arm_reach_mm=arm_reach * 1000,
                bow_cross_mm=cross * 1000, bow_cap_mm=bow_cap * 1000,
                bow_slack=bow_slack, bow_ok=bow_ok,
                finger_span_mm=finger_span * 1000, frames=frames_slide,
                slide_semis=slide_semis, notes=notes)


# ══════════════════════════════════════════════════════════
# 弓法几何
# ══════════════════════════════════════════════════════════
def bow_geometry(yaw_deg=26, clearance=BRIDGE_CLR):
    """弓长轴方向：水平面内、垂直于琴轴。指向弓根（右手侧）。

    琴轴水平投影为 (-cos yaw, sin yaw)，其垂向即弓长轴。
    弓角（相对弦）应接近 90°——这是运弓的基本几何要求。
    """
    y = math.radians(yaw_deg)
    ax_h = (-math.cos(y), math.sin(y))
    d = (ax_h[1], -ax_h[0])                  # 垂向 → 指向弓根
    return dict(bow_dir=(d[0], d[1], 0.0),   # 单位向量
                bow_len=BOW_LEN,
                frog_travel=BOW_LEN * 0.62,  # 实用弓段
                clearance=clearance)


def bow_travel(bpm, note_val=1.0, contact_frac=0.62):
    """速度 → 单弓行程（米）。慢弓行程长，快弓行程短。"""
    beat = 60.0 / bpm
    dur = beat * note_val
    speed = 0.20 + 0.32 * min(2.5, 4.0 / max(bpm, 1))   # m/s，随速度衰减
    return min(BOW_LEN * contact_frac, speed * dur)


def fmt_posture(r):
    L = [f"身高 {r['H']*1000:.0f} mm   手长 {r['hl']*1000:.0f} mm",
         f"琴颈仰角   可行带 {r['bands']['tilt'][0]:.0f}°–{r['bands']['tilt'][1]:.0f}°"
         f"   建议 {r['tilt_deg']:.0f}°",
         f"左手伸展   肩→弦枕需 {r['neck_reach_mm']:.0f} mm  "
         f"vs 舒适 {r['arm_reach_mm']:.0f} mm  "
         f"{'✅' if r['neck_reach_mm'] <= r['arm_reach_mm'] else '❌'}",
         f"★弓臂横跨  需 {r['bow_cross_mm']:.0f} mm  上限 {r['bow_cap_mm']:.0f} mm  "
         f"余量 {r['bow_slack']*100:.0f}%  {'✅' if r['bow_ok'] else '❌ 抬肩代偿'}",
         f"四指沿弦跨距 {r['finger_span_mm']:.0f} mm  →  "
         f"指板上可滑 {r['frames']} 个指跨，单次滑 {r['slide_semis']:.0f} 半音"]
    if r["notes"]:
        L.append("─" * 52)
        L += ["  " + n for n in r["notes"]]
    return "\n".join(L)


if __name__ == "__main__":
    print("═" * 56)
    print("姿势检查（连续可行带，不是单值解）")
    for name, H, hl in [("标准成人", 1.70, None), ("6头身动漫", 1.55, 0.142),
                        ("5头身Q版", 1.35, 0.130), ("儿童比例", 1.25, 0.118)]:
        print(f"\n【{name}】\n{fmt_posture(check_posture(H, hl))}")

    print(f"\n{'═'*56}\n弦选择与落点（精确）")
    print(f"{'音高':6s} {'弦':3s} {'弦上偏移':>9s} {'落点距弦枕':>11s}")
    for nt in [60, 64, 67, 69, 72, 76, 79, 83, 88, 93, 100, 103]:
        s, o, off = string_for(nt)
        print(f"{nn(nt):6s} {s:3s} +{off:3d}半音 {stop_point(off)*1000:8.1f} mm")

    print(f"\n{'═'*56}\n弓法几何")
    g = bow_geometry(26)
    d = g['bow_dir']
    print(f"  弓方向向量  ({d[0]:+.3f}, {d[1]:+.3f}, {d[2]:+.3f})")
    print(f"  实用弓段    {g['frog_travel']*1000:.0f} mm（弓长 {g['bow_len']*1000:.0f}）")
    for bpm, val, lbl in [(60, 1.0, "♩=60 全弓"), (120, 1.0, "♩=120 全弓"),
                          (120, 0.5, "♪=120 半音符"), (40, 1.0, "♩=40 极慢")]:
        print(f"  {lbl:14s} 单弓行程 {bow_travel(bpm, val)*1000:5.0f} mm")

    print(f"\n{'═'*56}\n手位滑动（连续量，非离散把位）")
    fr = hand_frame([67, 69, 71, 72, 74, 76, 79, 81, 83, 84], 0.158)
    for nt, s, off, x, tgt in fr[:6]:
        print(f"  {nn(nt):5s} {s}弦 +{off:2d}  落点 {x*1000:5.1f} mm  "
              f"手位居 {tgt*1000:5.1f} mm")
