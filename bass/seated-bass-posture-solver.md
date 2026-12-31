# 坐姿贝斯演奏姿势 · 连续自适应求解器

> 第四种乐器。它逼出了共享核心 `core.py` —— 前三种乐器各自复制了一份
> 指数几何和人体测量学常数，加第四种时重复率已超 40%，且历史上出过
> "某个模块漏改常数"的事故（见 CHANGELOG #2 / #7）。

---

## 1. 贝斯带来两个吉他没有的东西

### ① 长弦长 → 手覆盖的品位骤减

```
1→5 品间距：  吉他 25.5" = 126mm    贝斯 34" = 168mm
```

**同样一只手，第一把位覆盖品数：**

| 弦长 | 第一把位 | 12 品位 |
|---|---|---|
| 吉他 25.5" | **4 品** | 7 品 |
| 贝斯 30" | 3 品 | 6 品 |
| **贝斯 34"** | **2 品** | 5 品 |
| 贝斯 35" | 2 品 | 4 品 |

贝斯第一把位只够按 2 个品 —— 这是长弦长的直接后果，不是手小。

### ② 上高把位靠移动琴身，不只滑手

贝斯的 **12 品就在琴颈/琴身接合处**（这是贝斯的定义性设计，`fret_pos(12, L) = L/2`）。
要够到 20 品，琴身必须绕支点摆动。

**吉他的手滑、琴不动；贝斯是手和琴一起动。** 这是本模块独有的输出：

| 把位移动 | 琴身转角 | 琴身位移 |
|---|---|---|
| 1品 → 5品 | 11.8° | 52 mm |
| 1品 → 12品 | 23.8° | 104 mm |
| 1品 → 19品 | **30.4°** | **133 mm** |

模型：贝斯绕琴身支点摆动，Δθ = Δ弦长 / 力臂，琴身位移 = 支点距 × Δθ。

---

## 2. 与其他三种乐器的约束类型对比

| 乐器 | 自由度数 | 性质 | 连续自由度 | 瓶颈 |
|---|---|---|---|---|
| 钢琴 | 1 | 解算 | 坐凳高度 | 肘部几何可达性 |
| 坐姿吉他 | 1 | 解算 | 脚踏凳高度 | 琴颈仰角 → 左腕代偿 |
| 小提琴 | 0 | 检查 | ——（解剖固定） | 右弓臂横跨身体 |
| **坐姿贝斯** | **0** | **检查** | ——（解剖固定） | **手臂负担 vs 弦长** |

贝斯和小提琴一样没有单一自由度 —— 琴身搁在右大腿上，持琴位由解剖和习惯决定。
但贝斯多了一个**随把位连续变化**的负担指标。

---

## 3. 手臂负担模型

**贝斯与吉他的关键差异：左手肘是抬起的**，前臂大致平行于琴颈。
所以不能像吉他那样假设上臂自由下垂。

改用「肩→手连线偏离垂直下垂的角度」衡量：

```
0°  = 手臂完全下垂（最省力，但够不到）
90° = 手臂水平伸直
```

标准成人 34"：

| 品位 | 1 | 3 | 5 | 7 | 9 | 12 | 15 | 17 | 19 |
|---|---|---|---|---|---|---|---|---|---|
| 偏离下垂 | 110° | 103° | 93° | 82° | 70° | 56° | 47° | 44° | **41°** |

**单调递减 —— 弦枕端最吃力，往琴身方向反而省力。**
这与实际演奏体感完全一致：贝斯低把位是最难的，弹到 12 品反而轻松。

贝斯琴颈仰角越大，低把位越费力（整体抬高手臂）。

---

## 4. 几何布置

```
世界坐标：+X 右，+Y 前，+Z 上

琴身中心 (0.10, 0.05, 坐凳高+0.09)      ← 搁在右大腿上
   ↓ +0.40 × neck_dir
琴颈接合处（= 12 品位置）
   ↓ +0.5L × neck_dir
弦枕（0 品）
   ↓ −exp_pos(f) × neck_dir
第 f 品上的手指

左肩 (−半肩宽, 0, 坐凳高 + 躯干高)
```

坐凳高度随角色缩放：`seat_h = 0.265 × H`（H=1.70 → 0.45m）。
**不缩放会让小角色被无条件判为不可行** —— 这是开发中修掉的一个错误。

---

## 5. 跑出来的结果

| 角色 | 身高 | 手长 | 弦长 | 第一把位覆盖 | 够到最高品 | 够不到的品 |
|---|---|---|---|---|---|---|
| 标准成人 | 1700 | 184 | 34" | 2 品 | 19 品 | 无 |
| 高个长臂 | 1900 | 205 | 35" | 3 品 | 19 品 | 无 |
| 6 头身动漫 | 1550 | 142 | 34" | 2 品 | 19 品 | 无 |
| 6 头身+放大手 | 1550 | 158 | 34" | 2 品 | 19 品 | 无 |
| 5 头身 Q 版 | 1350 | 130 | 30" | 2 品 | 19 品 | **1 品（弦枕）** |
| 5 弦配置 | 1700 | 184 | 34" | 2 品 | 19 品 | 无 |

> 5 头身 Q 版够不到弦枕 —— **这不是手小，是贝斯太大**。
> 弦枕是离肩最远的点，够不到它就无法演奏低把位。
> 唯一解是换短弦长（shorty / 25 寸规格），无法靠移把或姿势解决。

---

## 6. 必须标定的系数

```python
class BassCal:
    index_pinky = 0.70           # 食指→小指 / 手长（与吉他相同）
    body_tilt   = 0.21           # 琴身相对大腿平面的额外仰角
    pivot_from_joint = 0.250     # 支点距琴颈接合处
    neck_ok     = (0.52, 0.96)   # 琴颈仰角舒适窗 30°–55°
    neck_pref   = 0.79           # 建议 45°
    reach_ok    = 0.80           # 左手伸展系数
```

**`pivot_from_joint` 最敏感** —— 它直接决定琴身位移量。
**`SCALE_R = 0.55`（12 品处琴宽比）待标定** —— 贝斯琴颈收窄比吉他平缓，
这个值可能偏小。

---

## 7. 模型边界

| 项 | 状态 |
|---|---|
| 品位几何、弦选择、覆盖品数 | ✅ 精确，指数几何 |
| 琴身位移模型 | ✅ 几何自洽（支点模型） |
| 手臂负担（偏离下垂角） | ✅ 给定持琴布置后精确 |
| 弦颈/琴身接合处 = 12 品 | ✅ 贝斯定义性设计 |
| 持琴布置（琴身位置、仰角、偏航） | ⚠️ **参数化假设，需标定** |
| 左腕具体角度 | ❌ 未建模（贝斯腕部本就有明显折角） |
| 右手拨弦轨迹、动态 | ❌ 未建模 |
| 琴身摆动的动画过渡 | ❌ 未建模（但位移量已给出） |

**贝斯手型骨节表同样需要另写** —— 按弦拱形与吉他类似，但拨弦手是第四种。

---

## 附：关键数值

```
弦长 L          762 / 864 / 889 / 914 mm（30"/34"/35"/36"）
12 品位置       = L / 2（琴颈接合处）
琴身全长        750 mm，下侧宽 470 mm
琴颈接合→弦枕   = L/2
支点距接合处    250 mm（⚠️ 待标定）
拨弦点          距弦枕 L/2 − 55mm
坐凳面高        0.265 × 身高
```

---

## 附：完整代码

```python
"""
坐姿贝斯演奏姿势 · 连续自适应求解器

与 solver.py（钢琴）/ guitar_solver.py / violin_solver.py 共用 core.py。

★ 贝斯带来两个吉他没有的东西：

1. 【长弦长 → 手覆盖的品位骤减】
   34" 贝斯的 1→5 品间距是 168mm（吉他 126mm）。
   同样一只手，第一把位只覆盖 2 个品位（吉他 4 个）。

2. 【上高把位靠移动琴身，不只滑手】
   贝斯的 12 品就在琴颈/琴身接合处（这正是贝斯的定义性设计）。
   要够到 20 品，琴身必须绕支点摆动 —— 吉他的手滑、琴不动，
   贝斯是手和琴一起动。这个「琴身位移量」是本模块独有的输出。
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core import (                    # noqa: E402  共享核心
    Anthropometry, exp_pos, max_frets as core_max_frets, string_gap,
    fret_of as core_fret_of, string_for as core_string_for,
    nn, ivl, NAMES, BASS_TUNING_4, BASS_TUNING_5, C_UA, C_FA, C_HL, C_SHW,
)

# ── 贝斯专属常量（米）──
SCALES = {                      # 弦长（弦枕→琴桥）
    '30"': 0.762, '34"': 0.864, '35"': 0.889, '36"': 0.914,
}
NUT_W_4   = 0.0381              # 4 弦上弦枕宽 1.5"
NUT_W_5   = 0.0445              # 5 弦上弦枕宽 1.75"
SCALE_R   = 0.55                # 12 品处琴宽 / 弦枕宽（近似，⚠️ 待标定）

BODY_LEN  = 0.750               # 琴身全长
BODY_D    = 0.130               # 琴身厚度（口袋处）
LOWER_B   = 0.470               # 下侧琴身宽
UPPER_B   = 0.360               # 上侧琴身宽

TUNINGS = {4: BASS_TUNING_4, 5: BASS_TUNING_5, '4': BASS_TUNING_4, '5': BASS_TUNING_5}


class BassCal:
    # 手型
    index_pinky = 0.70           # 食指→小指跨距 / 手长（同吉他）
    # 琴体
    body_tilt   = 0.21           # 琴身相对大腿平面的额外仰角 rad
    pivot_from_joint = 0.250     # 支点距琴颈接合处的距离（沿琴身方向）
    # 舒适区
    neck_ok     = (0.52, 0.96)   # 琴颈仰角舒适窗 rad (30°–55°)
    neck_pref   = 0.79           # 建议 45°（pistol grip 偏高，traditional 偏低）
    reach_ok    = 0.80           # 左手伸展系数


def fret_pos(n, L):
    return exp_pos(n, L)


def octave_span(n, L):
    return 0.5 * L * 2 ** (-n / 12)


def max_frets(span_m, start, L, cap=24):
    return core_max_frets(span_m, start, L, cap)


def gap(n, nut_w=NUT_W_4, L=0.864):
    return string_gap(n, nut_w, SCALE_R, L)


def fret_of(note, nstrings=4, octave=0):
    return core_fret_of(note, TUNINGS[nstrings], octave)


def string_for(note, nstrings=4, prefer='high'):
    return core_string_for(note, TUNINGS[nstrings], prefer)


# ══════════════════════════════════════════════════════════
# 琴身位移模型（贝斯独有）
# ══════════════════════════════════════════════════════════
def body_shift(pos_from, pos_to, L, cal=BassCal()):
    """从一个把位移到另一个把位，琴身需要摆动多少。

    模型：贝斯绕「琴身支点」摆动（支点在琴身上，靠近琴颈接合处）。
    左手沿弦滑动 Δd，琴身转过 Δθ = Δd / r（r = 支点到手的距离），
    琴身中心因此位移 = pivot_from_joint × Δθ。

    返回 (转角 rad, 琴身位移 mm)
    """
    p_from_nut = 0.5 * L + cal.pivot_from_joint     # 支点到弦枕的距离
    d_from = exp_pos(pos_from, L)
    d_to = exp_pos(pos_to, L)
    r = p_from_nut + 0.5 * (d_from + d_to)          # 平均力臂
    dtheta = (d_to - d_from) / r
    return dtheta, cal.pivot_from_joint * abs(dtheta)


# ══════════════════════════════════════════════════════════
# 姿势检查（贝斯没有单一自由度 → 检查为主）
# ══════════════════════════════════════════════════════════
def check_posture(H, hl=None, L=0.864, nstrings=4, cal=BassCal(),
                  seat_h=None, pitch=45.0, yaw=30.0):
    """贝斯姿势检查。

    真正的几何布置：
      琴身中心搁在右大腿上 → 琴颈/琴身接合处 → 弦枕 → 手指沿琴颈滑动
    左手够得到与否 = |手 − 左肩| ≤ 舒适臂展
    左腕代偿 = 前臂方向与手指方向（沿琴颈指向琴桥）的夹角
    """
    hl = C_HL * H if hl is None else hl
    a = Anthropometry(H)
    if seat_h is None:
        seat_h = 0.265 * H      # 坐凳面高随身高缩放（H=1.70 → 0.45m）
    notes = []

    # ── 世界坐标布置（+X 右，+Y 前，+Z 上）──
    t, y = math.radians(pitch), math.radians(yaw)
    neck_dir = (-math.cos(y) * math.cos(t), math.sin(y) * math.cos(t), math.sin(t))

    body_center = (0.10, 0.05, seat_h + 0.09)         # 右大腿上方
    joint = tuple(body_center[i] + 0.40 * neck_dir[i] for i in range(3))
    nut = tuple(joint[i] + 0.5 * L * neck_dir[i] for i in range(3))   # 12 品在接合处
    shoulder = (-a.shw_half, 0.0, seat_h + a.torso)

    def hand_at(f):
        """第 f 品上手指位置（弦上距弦枕 exp_pos(f) 处，朝琴桥方向）"""
        d = exp_pos(f, L)
        return tuple(nut[i] - d * neck_dir[i] for i in range(3))

    reach_max = a.reach(cal.reach_ok)
    ua, fa = a.ua, a.fa

    # ── 手臂姿态指标 ──
    # 贝斯与吉他的关键差异：左手肘是【抬起】的，前臂大致平行于琴颈。
    # 因此用「肩→手连线偏离垂直下垂的角度」衡量负担：
    #   0° = 手臂完全下垂（最省力，但够不到）
    #   90° = 手臂水平伸直
    # 低把位（弦枕端）手离肩最远、角度最接近水平 → 最吃力；
    # 往琴身方向走反而更省力。这与实际演奏体感一致。
    reach_by_fret, arm_by_fret = {}, {}
    for f in (1, 3, 5, 7, 9, 12, 15, 17, 19):
        Hf = hand_at(f)
        dx = tuple(Hf[i] - shoulder[i] for i in range(3))
        dist = math.sqrt(sum(c * c for c in dx))
        reach_by_fret[f] = (dist, dist <= reach_max)
        # 与竖直向下方向的夹角
        cosang = max(-1.0, min(1.0, -dx[2] / dist)) if dist > 1e-6 else 0.0
        arm_by_fret[f] = math.degrees(math.acos(cosang))

    max_f = max((f for f, (_, ok) in reach_by_fret.items() if ok), default=0)
    over = [f for f, (_, ok) in reach_by_fret.items() if not ok]
    if max_f == 0:
        notes.append("❌ 连第 1 品都够不到 → 持琴位置需大幅调整（琴体太靠右/太高）")
    elif 1 in over:
        notes.append("❌ 够不到弦枕（1品）→ 弦长超出角色臂展，"
                     "需换短弦长（shorty / 25 寸规格）或改持琴方式，此项无法靠移把解决")
    elif over:
        notes.append(f"ℹ️ 超出臂展的品：{over} → 需靠【琴身摆动】上把位")

    # 最吃力的把位 = 手臂角度最大的
    hardest = max(arm_by_fret, key=lambda f: arm_by_fret[f])
    notes.append(f"ℹ️ 手臂负担最重在第 {hardest} 品"
                 f"（肩→手偏离下垂 {arm_by_fret[hardest]:.0f}°）"
                 f" → 越靠近弦枕越吃力，这正是贝斯低把位最难的原因")
    notes.append(f"ℹ️ 弦颈仰角 {pitch:.0f}° 会整体抬高手臂负担："
                 f"角度越大，低把位越费力")

    # ── 琴身/腿适配 ──
    notes.append(f"ℹ️ 琴身全长 {BODY_LEN*1000:.0f}mm，下侧宽 {LOWER_B*1000:.0f}mm，"
                 f"尾端距地 {body_center[2]*1000:.0f}mm（需悬空，避免压腿/触地）")

    # ── 拨弦手锚点：颈拾音器位置 ──
    pluck_from_nut = 0.5 * L - 0.055
    notes.append(f"ℹ️ 拨弦点（颈拾音器）距弦枕 {pluck_from_nut*1000:.0f}mm，"
                 f"右前臂搁在上侧琴身")

    lo, hi = cal.neck_ok
    bands = {'neck': (math.degrees(lo), math.degrees(hi))}
    span = cal.index_pinky * hl
    cov = {p: max_frets(span, p, L) for p in (1, 3, 5, 7, 9, 12, 15)}

    return dict(H=H, hl=hl, L=L, nstrings=nstrings,
                bands=bands, neck_deg=pitch,
                span_mm=span * 1000, coverage=cov,
                reach_max=reach_max, reach_by_fret=reach_by_fret,
                arm_by_fret=arm_by_fret, hardest_fret=hardest,
                over_frets=over,
                max_fret=max_f, pluck_from_nut=pluck_from_nut,
                body_len=BODY_LEN, lower_b=LOWER_B,
                body_center=body_center, neck_dir=neck_dir,
                notes=notes)


# ══════════════════════════════════════════════════════════
# 把位调度 + 琴身位移
# ══════════════════════════════════════════════════════════
def plan_positions(notes_seq, r, cal=BassCal(), start_fret=1):
    """贪心把位调度，同时输出每段的【琴身摆动量】（贝斯独有）。

    返回 [(食指品号, 覆盖至品号, [(音高, 弦名)...], 琴身转角rad, 琴身位移mm)]
    """
    L = r['L']
    span = r['span_mm'] / 1000.0

    def reach(p):
        return p + max_frets(span, p, L)

    segments = []                       # [(pos, [notes])]
    g_pos = None
    for nt in notes_seq:
        f, sname = fret_of(nt, r['nstrings'])
        if f is None:
            continue
        pos = g_pos if g_pos is not None else start_fret
        guard = 0
        while not (pos <= f <= reach(pos)):
            pos = (f - max_frets(span, f, L) + 1) if f > reach(pos) else f
            pos = max(0, pos)
            guard += 1
            if guard > 8:
                break
        if g_pos is None:
            g_pos = pos
        if not segments:
            segments.append((pos, []))
        elif pos != segments[-1][0]:
            segments.append((pos, []))
        segments[-1][1].append((nt, sname))

    out = []
    for i, (pos, ns) in enumerate(segments):
        prev = segments[i - 1][0] if i > 0 else pos
        dt, dm = body_shift(prev, pos, L, cal)
        out.append((pos, pos + max_frets(span, pos, L), ns, dt, dm))
    return out


def fmt(r):
    L = [f"身高 {r['H']*1000:.0f} mm   手长 {r['hl']*1000:.0f} mm   "
         f"弦长 {r['L']*1000:.0f} mm   {r['nstrings']} 弦",
         f"琴颈仰角   可行带 {r['bands']['neck'][0]:.0f}°–{r['bands']['neck'][1]:.0f}°"
         f"   建议 {r['neck_deg']:.0f}°",
         f"按弦跨距   {r['span_mm']:.0f} mm",
         "每把位覆盖品数:",
         "   " + "  ".join(f"{p}品:{c}品" for p, c in sorted(r['coverage'].items())),
         f"左手伸展   上限 {r['reach_max']*1000:.0f} mm  →  够到第 {r['max_fret']} 品",
         "手臂角度(偏离下垂):  " + "  ".join(
             f"{f}品:{w:.0f}°" for f, w in sorted(r['arm_by_fret'].items()))]
    if r['notes']:
        L.append("─" * 56)
        L += ["  " + n for n in r['notes']]
    return "\n".join(L)


if __name__ == "__main__":
    print("═" * 58)
    print("贝斯姿势检查（检查为主，无单一自由度）")
    for name, H, hl, L, ns in [
            ("标准成人 34\"", 1.70, None, 0.864, 4),
            ("高个 35\"", 1.90, None, 0.889, 4),
            ("6头身动漫 34\"", 1.55, 0.142, 0.864, 4),
            ("6头身+放大手", 1.55, 0.158, 0.864, 4),
            ("5头身Q版 30\"", 1.35, 0.130, 0.762, 4),
            ("5弦配置", 1.70, None, 0.864, 5)]:
        print(f"\n【{name}】")
        print(fmt(check_posture(H, hl, L, ns)))

    print(f"\n{'═'*58}\n弦选择与落点（34\" 4弦）")
    for nt in [28, 33, 38, 40, 43, 45, 50, 55, 60, 64]:
        s, o, off = string_for(nt, 4)
        print(f"  {nn(nt):5s} {s:3s} 弦  +{off:2d} 半音  落点 {fret_pos(off,0.864)*1000:6.1f} mm")

    print(f"\n{'═'*58}\n琴身位移模型（贝斯独有）")
    print(f"{'把位移动':>12s} {'琴身转角':>10s} {'琴身位移':>10s}")
    for a, b in [(1, 5), (1, 12), (5, 12), (12, 17), (1, 19)]:
        dt, dm = body_shift(a, b, 0.864)
        print(f"  {a:2d}品 → {b:2d}品 {math.degrees(dt):8.1f}° {dm*1000:8.0f} mm")
```
