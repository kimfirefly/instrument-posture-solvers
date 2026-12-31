"""
标准钢琴演奏姿势 · 连续自适应求解器
纯几何，无 Blender 依赖，可独立运行。

输入：身高 H、可选手长 hl、可选上臂/前臂长（缺省由 H 推算）
输出：坐姿参数 + 每手连续可演奏音域 + 可达音符区间 + 降级提示
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core import (                    # noqa: E402  共享核心
    C_TORSO, C_UA, C_FA, C_HL, C_SHW, ivl, nn,
)

# ── 钢琴专属常量（米）──
KEY_H      = 0.735
ELBOW_CLR  = 0.015
KEY_TRAVEL = 0.010
TIP_Y      = 0.025
WHITE_W  = 0.0235           # 白键宽
SEMI_AVG = WHITE_W * 7 / 12   # 平均半音间距 = 164.5mm / 12 ≈ 13.71mm
KB_W       = 1.222

# 精确键位索引（白键物理序，非等分近似）
WHITE_INDEX = {}
for _n in range(21, 109):
    if _n % 12 in (0, 2, 4, 5, 7, 9, 11):
        WHITE_INDEX[_n] = len(WHITE_INDEX)


def key_center_x(note):
    """MIDI note → 键中心 x（米），C4=60 精确落在 0。"""
    if note % 12 in (0, 2, 4, 5, 7, 9, 11):
        return (WHITE_INDEX[note] - 23) * WHITE_W
    return (WHITE_INDEX[note - 1] - 23 + 0.5) * WHITE_W


def note_span_mm(n_from, n_to):
    """两个音之间的实际水平距离（mm）——用真实键位，不用线性近似。"""
    return abs(key_center_x(n_to) - key_center_x(n_from)) * 1000


def max_interval(hl, cal):
    """手长 → 最多能同时按下的半音数（连续值取整）。"""
    reach = cal.thumb_span * hl * 1000
    n = 1
    while n < 24:
        if note_span_mm(60, 60 + n) > reach:
            break
        n += 1
    return n - 1

# 人体测量学默认系数

ARM_TARGET_DEG = 10.0   # 目标上臂摆角（静息）


class Cal:
    """标定系数：针对你具体骨架的修正，一次标定、全流程复用。"""
    hand_fwd_ratio  = 0.60   # 手腕→指尖水平投影 / 手长
    thumb_span      = 1.15   # 拇指-小指最大张距 / 手长
    forearm_pitch   = 0.17   # 前臂下倾角 rad
    arm_forward_max = 0.60   # 上臂最大舒适前摆 rad (≈34°)
    bench_min       = 0.38


NAMES = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B']


def nn(note):
    """MIDI note → 音名，如 60 → C4"""
    return f"{NAMES[note % 12]}{note // 12 - 1}"


_IVL = {0: '纯一', 1: '小二', 2: '大二度', 3: '小三度', 4: '大三度', 5: '纯四',
        6: '三全音', 7: '纯五', 8: '小六度', 9: '大六度', 10: '小七度',
        11: '大七度', 12: '八度', 13: '小八度', 14: '大八度', 15: '九度',
        16: '大九度', 17: '十度', 18: '小十度', 19: '大十度'}


def ivl(n):
    return _IVL.get(n, f'{n} 半音')


def screen_midi(notes, r):
    """按求解出的音域筛除不可弹的音符——选曲裁剪的直接入口。"""
    bad = sorted({n for n in notes if not (r['note_lo'] <= n <= r['note_hi'])})
    return bad


def solve(H, hl=None, ua=None, fa=None, cal=Cal(), center_on='keyboard'):
    ua = C_UA * H if ua is None else ua
    fa = C_FA * H if fa is None else fa
    hl = C_HL * H if hl is None else hl
    tau, shw = C_TORSO * H, C_SHW * H
    th_t = math.radians(ARM_TARGET_DEG)
    notes = []

    # ── 1. 坐凳高度：肘部可达性定义可行窗口 ──
    s_hi = KEY_H + ELBOW_CLR + ua - tau                      # 肩再高肘就放不下
    s_lo = max(cal.bench_min, 0.24 * H)                      # 坐姿膝角下限
    s_nom = KEY_H + ELBOW_CLR - tau + ua * math.cos(th_t)
    if s_lo > s_hi:
        notes.append("❌ 躯干/上肢比例冲突：可行坐凳高度区间为空")
    bench = min(max(s_nom, s_lo), s_hi)
    if bench == s_hi and s_hi < s_nom:
        notes.append("坐凳被肘部可达性压到上界，上臂将明显前摆")

    # ── 2. 躯干前倾：仅用于「想坐得比上界更高」时的补偿 ──
    need = KEY_H + ELBOW_CLR + ua * math.cos(th_t)
    lean = 0.0
    lean_alt = None
    if bench + tau * math.cos(lean) < need:
        c = (need - bench) / tau
        if -1.0 <= c <= 1.0:
            lean = math.acos(c)
    if True:
        bench_pref = bench + 0.03          # 偏好坐高 30mm（更不容易塌腰）
        c = (need - bench_pref) / tau
        if -1.0 <= c < 1.0:
            lean_alt = math.degrees(math.acos(c))
    z_sh = bench + tau * math.cos(lean)

    # ── 3. 上臂摆角 ──
    c_th = max(-1.0, min(1.0, (z_sh - KEY_H - ELBOW_CLR) / ua))
    arm_swing = math.acos(c_th)
    if arm_swing > cal.arm_forward_max:
        notes.append(f"⚠️ 上臂需前摆 {math.degrees(arm_swing):.0f}° 超过舒适上限 "
                     f"{math.degrees(cal.arm_forward_max):.0f}° → 肩部代偿会耸肩")

    # ── 4. 纵向位置 ──
    hand_proj = cal.hand_fwd_ratio * hl
    arm_proj  = fa * math.cos(cal.forearm_pitch)
    y_elbow    = TIP_Y - arm_proj - hand_proj
    y_shoulder = y_elbow - ua * math.sin(arm_swing)
    y_hip      = y_shoulder - tau * math.sin(lean)
    y_body     = 0.5 * (y_hip + y_shoulder)

    # ── 5. 可演奏音域 ──
    semitones = max_interval(hl, cal)
    R = ua * math.sin(cal.arm_forward_max) + arm_proj + hand_proj   # 单臂最大外伸
    total_reach = shw + 2 * R

    # ── 6. 与键盘求交，报出真正被裁掉的具体音符 ──
    c_x = 1.5 * WHITE_W if center_on == 'keyboard' else 0.0
    lo_x, hi_x = c_x - shw / 2 - R, c_x + shw / 2 + R
    n_lo = next((n for n in range(21, 109) if key_center_x(n) >= lo_x), 108)
    n_hi = next((n for n in range(108, 20, -1) if key_center_x(n) <= hi_x), 21)
    def _rng(a, b):
        return nn(a) if a == b else f"{nn(a)}–{nn(b)}"
    lost = ([_rng(21, n_lo - 1)] if n_lo > 21 else []) + \
           ([_rng(n_hi + 1, 108)] if n_hi < 108 else [])

    octave_ok = semitones >= 12
    if not octave_ok:
        # 连续解：手长要多大才能刚好够八度
        need_hl = note_span_mm(60, 72) / 1000 / cal.thumb_span
        notes.append(f"❌ 单手仅 {semitones} 半音，弹不了八度 → "
                     f"手长须 ≥ {need_hl*1000:.0f} mm（当前 {hl*1000:.0f}），"
                     f"或放大手部 / 改选取曲范围")
    elif semitones < 16:
        notes.append(f"⚠️ 单手最大音程 {semitones} 半音（{ivl(semitones)}）"
                     f" → 八度可用，超过 {semitones} 半音的音程会露馅")
    if lost:
        notes.append(f"⚠️ 音域不可达（{', '.join(lost)}）→ 选曲时须裁掉或移调")

    return dict(H=H, hl=hl, ua=ua, fa=fa,
                bench_h=bench, window=(s_lo, s_hi), lean_deg=math.degrees(lean),
                lean_alt_deg=lean_alt, shoulder_z=z_sh,
                arm_swing_deg=math.degrees(arm_swing),
                y_elbow=y_elbow, y_body=y_body,
                span_mm=cal.thumb_span * hl * 1000,
                semi=semitones, octave_ok=octave_ok,
                total_mm=total_reach * 1000,
                note_lo=n_lo, note_hi=n_hi, lost=lost,
                covers=total_reach >= KB_W, notes=notes)


def fmt(r):
    L = [f"身高 {r['H']*1000:.0f} mm   手长 {r['hl']*1000:.0f} mm",
         f"坐凳面高   {r['bench_h']*1000:6.1f} mm   "
         f"窗口 [{r['window'][0]*1000:.0f}, {r['window'][1]*1000:.0f}]",
         f"躯干前倾   {r['lean_deg']:5.1f}°"
         + (f"   （若坐高 30mm 需前倾 {r['lean_alt_deg']:.1f}°）"
            if r['lean_alt_deg'] is not None else ""),
         f"肩高       {r['shoulder_z']*1000:6.1f} mm   上臂摆 {r['arm_swing_deg']:4.1f}°",
         f"肘位 y     {r['y_elbow']*1000:6.1f} mm     体中线 y {r['y_body']*1000:6.1f} mm",
         f"张手跨度   {r['span_mm']:6.1f} mm → 单手 {r['semi']:2d} 半音（{ivl(r['semi'])}）",
         f"双臂总展   {r['total_mm']:6.0f} mm vs 1222 mm "
         f"{'✅' if r['covers'] else '❌'}",
         f"可达音域   {nn(r['note_lo'])} – {nn(r['note_hi'])}  (MIDI {r['note_lo']}–{r['note_hi']})"]
    if r["notes"]:
        L.append("─" * 52)
        L += ["  " + n for n in r["notes"]]
    return "\n".join(L)


if __name__ == "__main__":
    for name, H, hl in [
        ("标准成人", 1.70, None), ("较矮成人", 1.60, None),
        ("6头身动漫", 1.55, 0.142), ("6头身+放大手", 1.55, 0.158),
        ("5头身Q版", 1.35, 0.130), ("高个长臂", 1.90, 0.200),
        ("矮+短手", 1.45, 0.128), ("高大躯干", 2.10, 0.210),
    ]:
        print(f"\n{'═'*54}\n【{name}】\n{fmt(solve(H, hl))}")
