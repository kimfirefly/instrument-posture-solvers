"""
坐姿吉他演奏姿势 · 连续自适应求解器
与 solver.py（钢琴）共享框架，仪器专属几何独立。

核心洞察：坐姿吉他和钢琴一样，有且仅有一个可连续求解的自由度——
    钢琴 = 坐凳高度（决定肘能否够到键面）
    吉他 = 脚踏凳高度（决定琴颈仰角，进而决定左腕代偿）
其余参数全部由它推导。
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core import (                    # noqa: E402  共享核心
    Anthropometry, exp_pos,
    string_for, nn, ivl, NAMES,
    GUITAR_TUNING, C_THIGH, C_FA, C_UA, C_HL,
)
from core import (                       # noqa: E402
    octave_span as core_octave_span, max_frets as core_max_frets,
    string_gap as core_string_gap, fret_of as core_fret_of,
)

# ── 乐器专属常量（米）──
SCALE_LEN  = 0.645     # 标准 25.4" 弦长
BODY_LEN   = 0.505     # 琴身总长（含琴头，近似）
NUT_W      = 0.0428    # 上弦枕宽度
SCALE_R    = 0.55      # 12品处琴宽 / 上弦枕宽

def fret_pos(n, L=SCALE_LEN):
    """第 n 品距上弦枕的距离（米）。等比数列，非等差。"""
    return exp_pos(n, L)


def octave_span(n, L=SCALE_LEN):
    """第 n 品到第 n+12 品的物理跨度 = 0.5·L·2^(-n/12)，每升八度减半"""
    return core_octave_span(n, L)


def max_frets(span_m, start, L=SCALE_LEN, cap=24):
    """按弦跨距 → 在第 start 品把位能覆盖的品数"""
    return core_max_frets(span_m, start, L, cap)


def string_gap(n, nut_w=NUT_W, scale_r=SCALE_R, L=SCALE_LEN):
    """第 n 品处的弦间距（米）"""
    return core_string_gap(n, nut_w, scale_r, L)


# ══════════════════════════════════════════════════════════
# 标定系数：通用人体测量学之外，针对具体骨架/角色
# ══════════════════════════════════════════════════════════
class GuitarCal:
    # 手型
    index_pinky = 0.70      # 食指→小指最大张距 / 手长（注意：不是拇指）
    wrist_gain  = 0.80      # 琴颈仰角不足时，由手腕承担的代偿比例
    # 琴体
    body_tilt   = 0.21      # 琴身相对大腿平面的额外仰角 rad (≈12°)
    # 舒适区
    neck_ok     = (0.52, 0.79)   # 琴颈仰角舒适窗 rad (30°–45°)
    wrist_ok    = 0.61            # 左腕最大容许屈曲 rad (≈35°)
    stool_min   = 0.08
    stool_max   = 0.30


def solve_seated(H, hl=None, seated_gap=0.0, cal=GuitarCal()):
    """坐姿吉他解算。seated_gap = 目标琴颈仰角与几何值的容差修正。"""
    hl = C_HL * H if hl is None else hl
    thigh = C_THIGH * H
    notes = []

    # ── 1. 脚踏凳高度：唯一自由度 ──
    # 大腿绕髋部刚性抬起 → 抬升角 = asin(h / L_thigh)
    # 琴颈仰角 = 大腿角 + 琴身额外仰角
    def neck_of(stool):
        return math.asin(min(1.0, stool / thigh)) + cal.body_tilt

    lo, hi = cal.stool_min, min(cal.stool_max, thigh * 0.98)
    stool = (lo + hi) / 2
    neck = neck_of(stool) + seated_gap
    for _ in range(40):                       # 二分：把仰角解到舒适区中心
        if neck < sum(cal.neck_ok) / 2:
            lo = stool
        else:
            hi = stool
        stool = (lo + hi) / 2
        neck = neck_of(stool) + seated_gap

    neck_lo, neck_hi = cal.neck_ok
    neck_clamped = max(neck_lo, min(neck_hi, neck))
    if neck < neck_lo:
        notes.append(f"⚠️ 脚踏已到上限 {stool*1000:.0f} mm，琴颈仰角仅 "
                     f"{math.degrees(neck):.0f}°（舒适下限 {math.degrees(neck_lo):.0f}°）"
                     f" → 左腕需代偿，或改用腿托/抬高座椅")
    elif neck > neck_hi:
        notes.append(f"⚠️ 脚踏 {stool*1000:.0f} mm 偏高，琴颈仰角 "
                     f"{math.degrees(neck):.0f}° 超舒适上限 → 左肘会外展")

    # ── 2. 左腕代偿 ──
    wrist = max(0.0, (neck_lo - neck)) * cal.wrist_gain
    wrist_ok = wrist <= cal.wrist_ok
    if not wrist_ok:
        notes.append(f"❌ 左腕需屈曲 {math.degrees(wrist):.0f}°（上限 "
                     f"{math.degrees(cal.wrist_ok):.0f}°）→ 低品位会够不到")

    # ── 3. 按弦覆盖（指数几何，确定）──
    span = cal.index_pinky * hl
    cov = {p: max_frets(span, p) for p in (1, 5, 9, 12, 15)}
    # 12 品八度覆盖检查
    oct_need = octave_span(12) / span if span else 99
    if oct_need > 1:
        notes.append(f"ℹ️ 单手无法覆盖一个八度（12 品处八度跨 "
                     f"{octave_span(12)*1000:.0f} mm，需 {oct_need:.1f}×当前手跨距）"
                     f" → 属正常，换把处理即可")

    # ── 4. 弦间距参考（右手拨弦 / 扫弦轨迹）──
    gaps = {p: string_gap(p) for p in (1, 5, 12)}

    return dict(H=H, hl=hl, span_mm=span * 1000,
                stool_h=stool, neck_deg=math.degrees(neck_clamped),
                neck_raw_deg=math.degrees(neck),
                wrist_deg=math.degrees(wrist), wrist_ok=wrist_ok,
                coverage=cov, string_gaps=gaps,
                notes=notes)


# ══════════════════════════════════════════════════════════
# 把位调度表：把一段音符序列分配到可演奏的把位
# ══════════════════════════════════════════════════════════
def fret_of(note, octave=0):
    """MIDI 音高 → 自然把位（最低品号的那根弦上按最低品）"""
    return core_fret_of(note, GUITAR_TUNING, octave)


def plan_positions(notes_seq, r, start_fret=1):
    """贪心把位调度：音符超出当前把位的手指覆盖就整体移把。

    把位 pos 的语义 = 食指所在的品号。
    可覆盖品 = [pos, pos + max_frets(span, pos)]  ← 用真实指数几何，不是音数
    返回 [(把位起始品, 把位结束品, [音符...]), ...]
    """
    span = r['span_mm'] / 1000.0

    def reach(p):                       # 该把位手指能到的最高品
        return p + max_frets(span, p)

    out, group, g_pos = [], [], None

    def flush():
        nonlocal group, g_pos
        if group:
            out.append((g_pos, g_pos + max_frets(span, g_pos), group))
            group = []

    for nt in notes_seq:
        f, sname = fret_of(nt)
        if f is None:
            continue
        pos = g_pos if g_pos is not None else start_fret
        guard = 0
        while not (pos <= f <= reach(pos)):
            # 直接跳到能覆盖该音的最近把位，避免逐品步进造成折返抖动
            pos = (f - max_frets(span, f) + 1) if f > reach(pos) else f
            pos = max(0, pos)
            guard += 1
            if guard > 8:
                break
        if g_pos is None:
            g_pos = pos
        if pos != g_pos:                # 移把 → 结算旧组
            flush()
            g_pos = pos
        group.append((nt, sname))
    flush()
    return out


def fmt(r):
    L = [f"身高 {r['H']*1000:.0f} mm   手长 {r['hl']*1000:.0f} mm   "
         f"按弦跨距 {r['span_mm']:.0f} mm",
         f"脚踏凳高     {r['stool_h']*1000:6.1f} mm",
         f"琴颈仰角     {r['neck_deg']:6.1f}°   "
         f"(原始 {r['neck_raw_deg']:.1f}°，舒适窗 30–45°)",
         f"左腕代偿     {r['wrist_deg']:6.1f}°  {'✅' if r['wrist_ok'] else '❌ 过大'}",
         "每把位覆盖品数:",
         "   " + "  ".join(f"{p}品:{c}品" for p, c in sorted(r['coverage'].items())),
         "弦间距:      " + "  ".join(
             f"{p}品:{g*1000:.1f}mm" for p, g in sorted(r['string_gaps'].items()))]
    if r["notes"]:
        L.append("─" * 52)
        L += ["  " + n for n in r["notes"]]
    return "\n".join(L)


if __name__ == "__main__":
    cases = [("标准成人", 1.70, None), ("高个长臂", 1.90, None),
             ("6头身动漫", 1.55, 0.142), ("6头身+放大手", 1.55, 0.158),
             ("5头身Q版", 1.35, 0.130), ("儿童比例", 1.25, 0.118)]
    for name, H, hl in cases:
        print(f"\n{'═'*54}\n【{name}】\n{fmt(solve_seated(H, hl))}")

    print(f"\n{'═'*54}\n【把位调度示例 · 6头身+放大手（手长158mm）】")
    r = solve_seated(1.55, 0.158)
    # 音阶 C4→E5 上行再下行（自然音，真实曲式形态）
    seq = [60,62,64,65,67,69,71,72,74,76,77,79,81,83,84,
           83,81,79,77,76,74,72,71,69,67,65,64,62,60]
    groups = plan_positions(seq, r, 1)
    for s, e, ns in groups:
        a, b = ns[0][0], ns[-1][0]
        print(f"  食指 {s:2d}品  覆盖至 {e:2d}品   {len(ns):2d} 音   "
              f"{NAMES[a%12]}{a//12-1} … {NAMES[b%12]}{b//12-1}")
    shifts = sum(1 for a, b in zip(groups, groups[1:]) if a[0] != b[0])
    print(f"\n  总移把次数: {shifts}   音符数: {len(seq)}")

