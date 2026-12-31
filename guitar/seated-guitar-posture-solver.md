# 坐姿吉他演奏姿势 · 连续自适应求解器

> 框架与 `solver.py`（钢琴）同构，仪器专属几何独立。
> 核心洞察：**坐姿吉他和钢琴一样，有且仅有一个可连续求解的自由度**。
>
> | | 自由度 | 决定什么 |
> |---|---|---|
> | 钢琴 | 坐凳高度 | 肘能否够到键面 |
> | **坐姿吉他** | **脚踏凳高度** | **琴颈仰角 → 左腕代偿** |

---

## 1. 推导链

```
脚踏凳高度 h
  → 右大腿绕髋抬起 α = asin(h / L_thigh)        刚性几何，确定
  → 琴颈仰角 = α + 琴身额外仰角
  → 仰角不足 → 左腕必须屈曲代偿（代偿量 = 缺口 × wrist_gain）
  → 仰角过高 → 左肘外展
```

求解器用二分法把仰角解到舒适窗中心；若脚踏已到物理上限仍不足，则如实报告剩余缺口。

---

## 2. 与钢琴的本质差异

| | 钢琴 | 坐姿吉他 |
|---|---|---|
| 乐器姿态 | 水平面，被支撑 | 竖直面，搁在腿上 |
| 主要约束 | **几何**（够不够得到） | **几何 + 耐力**（撑不撑得住） |
| 两只手 | 同一套手型（穹顶） | **两套**：左手按弦拱形 / 右手拨弦放松 |
| 覆盖范围 | 固定 | **随把位变化**（品距等比收缩） |
| 动画需求 | 连续移动 | **跳把**，需过渡动画 |

坐姿的好处是免掉了站姿的"持续外展耐力"建模——这是它比站姿容易的地方。

---

## 3. 指数几何（确定，无假设）

```
fp(n) = L(1 − 2^(−n/12))          品 n 距上弦枕距离，L = 645mm 标准
八度跨度(n) = 0.5·L·2^(−n/12)     每升一个八度减半
弦间距(n) = [w_nut(1−d) + w_nut·0.55·d] / 5
覆盖品数 = 最大 k 使 fp(pos+k) − fp(pos) ≤ span
```

**把位 `pos` 的语义 = 食指所在品号**，可覆盖 `[pos, pos + 覆盖品数]`。

### 覆盖量随把位变化

同样 150mm 的手：

| | 1 品 | 5 品 | 9 品 | 12 品 |
|---|---|---|---|---|
| 标准成人 | 4 品 | 6 品 | 8 品 | **10 品** |

越往琴桥走品越挤，同样手能管越多。**钢琴手覆盖范围固定，吉他必须输出把位调度表。**

---

## 4. 跑出来的结果

| 角色 | 身高 | 手长 | 脚踏凳 | 琴颈仰角 | 1品覆盖 | 12品覆盖 |
|---|---|---|---|---|---|---|
| 标准成人 | 1700 | 184 | 179 mm | 37.5° | 4 品 | 8 品 |
| 高个长臂 | 1900 | 205 | 200 mm | 37.5° | 4 品 | 10 品 |
| 6 头身动漫 | 1550 | 142 | 164 mm | 37.5° | 3 品 | 6 品 |
| 6 头身+放大手 | 1550 | 158 | 164 mm | 37.5° | 3 品 | 7 品 |
| 5 头身 Q 版 | 1350 | 130 | 142 mm | 37.5° | 2 品 | 5 品 |
| 儿童比例 | 1250 | 118 | 132 mm | 37.5° | 2 品 | 5 品 |

脚踏高度随腿长连续缩放（大腿 = 0.245H），都落在真实脚踏凳范围内。

---

## 5. 把位调度表（选曲/演奏辅助）

```python
groups = plan_positions(note_seq, r)
# → [(食指品号, 覆盖至品号, [(音高, 弦名), ...]), ...]
```

一段 C4→C6 再下行的音阶（29 音），不同手长：

| 手长 | 跨距 | 移把次数 |
|---|---|---|
| 小手 158mm | 111 mm | 13 |
| 标准成人 184mm | 129 mm | 11 |
| 大手 205mm | 144 mm | 10 |

单调关系正确，说明几何在驱动行为。

> ⚠️ **这是贪心基线，不是优化后的演奏指法。** 真实乐手会在八度处移把，而贪心遇到超界就跳，可能每音都动。接进 Blender 前建议人工过一遍。

---

## 6. 必须标定的系数

```python
cal.index_pinky = 0.70    # ★ 食指→小指张距 / 手长（注意不是拇指！）
cal.wrist_gain  = 0.80    # 仰角缺口的腕部分担比例
cal.body_tilt   = 0.21    # 琴身相对大腿平面的额外仰角
cal.neck_ok     = (0.52, 0.79)   # 琴颈仰角舒适窗 30°–45°
cal.wrist_ok    = 0.61    # 左腕最大容许屈曲 35°
```

**`index_pinky` 是最敏感的**——它直接决定覆盖品数，且**和钢琴的 `thumb_span = 1.15` 不是一回事**（吉他拇指在琴颈背面，不参与品距跨度）。用错会高估约 40%。

---

## 7. 模型边界

| 项 | 状态 |
|---|---|
| 品位几何、弦间距、覆盖品数 | ✅ 精确，闭式解 |
| 脚踏高度 ↔ 琴颈仰角 | ✅ 刚性几何 |
| 左腕代偿量 | ⚠️ 代偿比例是标定假设，非推导 |
| 把位调度 | ⚠️ 贪心基线 |
| 右手拨弦轨迹、扫弦弧线 | ❌ 未建模 |
| 左手按弦手型（拱形指距） | ❌ 需另写骨节表（与钢琴那套不同） |

**吉他手型和钢琴手型是两套，不能复用。** 左手是沿琴颈方向的拱形排列（食指最低、小指最高），钢琴是垂直于键面的穹顶。

---

## 附：关键数值

```
弦长 L          645 mm（标准 25.4"）
八度跨度        322.5 mm（开放）→ 每升八度减半
12 品处八度跨   161 mm
脚踏凳高        约 0.12 × 身高（经典推荐 200–250mm）
琴颈仰角舒适窗   30°–45°
食指→小指跨距    ≈ 0.70 × 手长
```

---

## 附：完整代码

```python
"""
坐姿吉他演奏姿势 · 连续自适应求解器
与 solver.py（钢琴）共享框架，仪器专属几何独立。

核心洞察：坐姿吉他和钢琴一样，有且仅有一个可连续求解的自由度——
    钢琴 = 坐凳高度（决定肘能否够到键面）
    吉他 = 脚踏凳高度（决定琴颈仰角，进而决定左腕代偿）
其余参数全部由它推导。
"""
import math

# ── 乐器常量（米）──
SCALE_LEN  = 0.645     # 标准 25.4" 弦长
BODY_LEN   = 0.505     # 琴身总长（含琴头，近似）
NUT_W      = 0.0428    # 上弦枕宽度
SCALE_R    = 0.55      # 12品处琴宽 / 上弦枕宽

C_THIGH    = 0.245     # 大腿长 / 身高
C_FOREARM  = 0.146     # 前臂 / 身高
C_UA       = 0.186     # 上臂 / 身高
C_HL       = 0.108     # 手长 / 身高


# ══════════════════════════════════════════════════════════
# 指数几何：品位位置（这部分是确定的，不含假设）
# ══════════════════════════════════════════════════════════
def fret_pos(n, L=SCALE_LEN):
    """第 n 品距上弦枕的距离（米）。等比数列，非等差。"""
    return L * (1 - 2 ** (-n / 12))


def octave_span(n, L=SCALE_LEN):
    """从第 n 品到第 n+12 品的物理跨度 = 0.5·L·2^(-n/12)，每升八度减半"""
    return 0.5 * L * 2 ** (-n / 12)


def string_gap(n, nut_w=NUT_W, scale_r=SCALE_R, L=SCALE_LEN):
    """第 n 品处的弦间距（米）"""
    d_n = 1 - 2 ** (-n / 12)
    width = nut_w * (1 - d_n) + nut_w * scale_r * d_n
    return width / 5


def max_frets(span_m, start, L=SCALE_LEN, cap=24):
    """按弦跨距 → 在第 start 品把位能覆盖的品数"""
    k = 0
    while k < cap and (fret_pos(start + k + 1, L) - fret_pos(start, L)) <= span_m:
        k += 1
    return k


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
NAMES = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B']
OPEN_STRINGS = [40, 45, 50, 55, 59, 64]     # 标准调弦 E2 A2 D3 G3 B3 E4 (MIDI)
STR_NAME = ['E2', 'A2', 'D3', 'G3', 'B3', 'E4']


def fret_of(note, octave=0):
    """MIDI 音高 → 自然把位（最低品号的那根弦上按最低品）

    返回 (品号, 弦名)。octave=1 表示整体升八度（高把位）。
    """
    n = note + 12 * octave
    best = None
    for o, nm in zip(OPEN_STRINGS, STR_NAME):
        f = n - o
        if f >= 0 and (best is None or f < best[0]):
            best = (f, nm)
    return best if best else (None, None)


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

```
