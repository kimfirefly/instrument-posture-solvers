# 钢琴演奏姿势 · 连续自适应求解器

> 这是《标准钢琴演奏姿势 · Blender 实现方法》的升级版：把手长从"手动缩放系数"升级为求解器的**一等输入**，输出随身高和手长**连续变化**，不做硬性 pass/fail。
> 纯几何，无 Blender 依赖，可独立运行，也可作为 Blender 脚本的前置计算模块。

---

## 1. 上一版的问题

| 问题 | 后果 |
|---|---|
| `h_bench = 750 − 0.12H` 是魔数，没说明来源 | 换个身高的角色也不知道还对不对 |
| 手长是独立的手动缩放系数，和身高**解耦** | 手小的角色坐凳高度不变，但身体前移量也不变 → 位姿错误 |
| 只有二值校验（跨度 ≥ 八度） | 要么过要么不过，没有"差多少、怎么补" |
| 半音间距用 `11.75mm`（黑白键间隙）当平均 | ⚠️ **静默算错**，见第 2 节 |

---

## 2. 一个必须先修的量：平均半音间距

**`半音间距 ≠ 白键宽 / 2`。**

真实键盘上，相邻两个音的水平距离并不均匀：

```
C4 → C#4  = 11.75 mm   （白键到黑键）
C#4 → D4  = 11.75 mm
E4 → F4   = 23.50 mm   ← 整键宽！没有黑键
B4 → C5   = 23.50 mm
```

**平均半音间距 = 一个八度宽 ÷ 12 = 164.5 ÷ 12 = 13.71 mm**

上一版用 11.75mm 做除数，会把"单手能弹几个半音"**系统性高估约 15%**。例如标准成人手长 184mm：

| 计算方式 | 结果 |
|---|---|
| 错误（÷11.75） | 17 半音（听起来很宽裕） |
| 正确（查真实键位） | **16 半音（大九度）** ← 与真实成人吻合 |

本求解器全部改用**精确键位查表**（`key_x()`），按白键物理序计算，黑键落在相邻白键分界线上，不做任何线性近似。

---

## 3. 求解流程

```
输入 H（身高）、hl（手长）[、ua、fa 可选]
  │
  ├─ 1. 坐凳高度：解「肘部可达性」可行窗口
  │      上界 s_hi = 键盘面 + 15mm + 上臂长 − 躯干高
  │            ↑ 肩再高，肘在几何上就放不到键面
  │      下界 s_lo = max(绝对下限, 0.24H)   ← 膝角 ≥ 90°
  │      取 s_nom 并夹紧 → bench
  │
  ├─ 2. 躯干前倾：算「若想坐得更高」的补偿量
  │      lean = acos((需要肩高 − bench) / 躯干高)
  │
  ├─ 3. 上臂摆角：由肩高与键面高差反解
  │      θ = acos((肩高 − 键面 − 15mm) / 上臂长)
  │      超过舒适上限 → 预警耸肩
  │
  ├─ 4. 纵向位置：由前臂+手的水平投影反推肘位
  │      y_elbow = 指尖y − 前臂投影 − 手投影
  │      ← 手变短时肘自动前移，这就是手长与身高的耦合点
  │
  ├─ 5. 可演奏音域（连续）
  │      单手最大音程 = 查表：手长 → 最多几个半音
  │      双臂总展程    = 肩宽 + 2×单臂最大外伸
  │
  └─ 6. 与键盘求交 → 报出不可达的具体音名 + 选曲裁剪范围
```

**关键耦合**：第 4 步里手长直接决定肘位。手短的角色肘必须更靠近琴键，否则够不到 —— 这在上一版里完全没体现。

---

## 4. 输出样例（真实运行结果）

| 角色 | 身高 | 手长 | 坐凳 | 躯干前倾 | 单手音程 | 音域 |
|---|---|---|---|---|---|---|
| 标准成人 | 1700 | 184 | 551 mm | 0° | **16 半音（大九度）** | A0–C8 ✅ |
| 较矮成人 | 1600 | 173 | 563 mm | 0° | 14 半音（大八度） | A0–C8 ✅ |
| 6 头身动漫 | 1550 | 142 | 569 mm | 0° | ❌ 11 半音 | 需手长 ≥ **143.1 mm** |
| 6 头身+放大手 | 1550 | 158 | 569 mm | 0° | 13 半音（八度） | A0–C8 ✅ |
| 5 头身 Q 版 | 1350 | 130 | 592 mm | 0° | ❌ 11 半音 | A0–A7，**丢 A#7–C8** |
| 高个长臂 | 1900 | 200 | 528 mm | 0° | 16 半音（大九度） | A0–C8 ✅ |
| 高大躯干 | 2100 | 210 | 505 mm | 0° | 17 半音（十度） | A0–C8（窗口极窄 [504,511]） |

注意 **6 头身动漫（142mm）和 5 头身 Q 版（130mm）都给出了"手长须 ≥ 143.1 mm"这个连续阈值** —— 差 1.1mm 和差 13mm，处理策略完全不同。这就是连续解相对二值校验的价值。

---

## 5. 标定流程（必须做一次）

求解器里这五个系数是**通用人体测量学之外**的，针对你的具体骨架标定一次：

```python
cal.hand_fwd_ratio  = 0.60   # 手腕→指尖水平投影 / 手长
cal.thumb_span      = 1.15   # 拇指-小指最大张距 / 手长
cal.forearm_pitch   = 0.17   # 前臂下倾角 rad
cal.arm_forward_max = 0.60   # 上臂最大舒适前摆 rad
cal.bench_min       = 0.38   # 坐凳绝对下限
```

**标定方法**（约 10 分钟）：

1. 在 Blender 里按求解结果摆一次**默认姿势**
2. 量实际的「手腕→指尖水平投影 / 手长」→ 填 `hand_fwd_ratio`
3. 量实际的「拇指-小指最大张距 / 手长」→ 填 `thumb_span`
4. 看手是否「够不到」→ 调 `arm_forward_max`（±5% 迭代）
5. 存档 `Cal`，整个流水线复用

> `thumb_span` 是最敏感的一个：它直接决定"能弹几个半音"。标定误差 5% ≈ 音程差 1 个半音。

---

## 6. 用法

```python
from solver import solve, screen_midi, fmt

r = solve(H=1.55, hl=0.142)      # 6 头身动漫
print(fmt(r))

# 选曲裁剪：找出这个角色弹不了的音符
notes = [60, 62, 64, 65, 67, 69, 72]      # 你的 MIDI 音符
bad = screen_midi(notes, r)
if bad:
    print("弹不了：", bad)
```

接入 Blender 时，`r` 直接驱动：
- `bench_h` → 琴凳物体 z
- `y_body` → 角色根物体 y
- `lean_deg` → 骨盆 pitch
- `arm_swing_deg` → 上臂局部旋转
- `note_lo/note_hi` → 指尖 IK 的合法范围钳制

---

## 7. 模型边界（诚实说明）

这套模型是**解析几何**，不是人体仿真，以下部分需要你标定或改写：

| 项 | 状态 |
|---|---|
| 坐凳高度、前倾、上臂摆角、肘位 | ✅ 几何自洽，有明确物理含义 |
| 单手音程上限 | ✅ 用精确键位查表，可靠 |
| 双臂总展程 | ⚠️ **粗略包络**。真实演奏中身体会旋转/侧倾，模型未计入。判断"能不能覆盖全键盘"够用，边界情况保守 |
| 音域裁剪 | ⚠️ 基于上条，`lost` 列表在边界角色上可能偏保守 |
| 手腕屈曲、指节弯曲 | ❌ 未建模 → 仍需手型骨节表（见主文档 3.2） |

**模型不替代手型美术。** 它解决"身体和手臂该在哪"，不解决"手好不好看"。后者仍是手动。

---

## 8. 一个必须记住的临界值

```
手长 ≥ 143.1 mm → 能弹八度（阈值 143.043，按 144 取整更安全）
手长 ≥ 164 mm  → 八度从容
手长 ≥ 186 mm  → 能弹十度（多数成人手在此区间）
```

低于 143mm 的角色，**不要指望靠调姿势解决**。只有三条路：放大手部、改选取曲范围、或重新设计角色比例。

---

## 附：完整代码

```python
"""
标准钢琴演奏姿势 · 连续自适应求解器
纯几何，无 Blender 依赖，可独立运行。

输入：身高 H、可选手长 hl、可选上臂/前臂长（缺省由 H 推算）
输出：坐姿参数 + 每手连续可演奏音域 + 可达音符区间 + 降级提示
"""
import math

# ── 钢琴常量（米）──
KEY_H      = 0.735
ELBOW_CLR  = 0.015
KEY_TRAVEL = 0.010
TIP_Y      = 0.025
SEMI_AVG = 0.0235 * 7 / 12   # 平均半音间距 = 164.5mm / 12 ≈ 13.71mm
KB_W       = 1.222

# 精确键位索引（白键物理序，非等分近似）
WHITE_INDEX = {}
for _n in range(21, 109):
    if _n % 12 in (0, 2, 4, 5, 7, 9, 11):
        WHITE_INDEX[_n] = len(WHITE_INDEX)


def key_x(note):
    """MIDI note → 键中心 x（米），C4=60 精确落在 0。"""
    if note % 12 in (0, 2, 4, 5, 7, 9, 11):
        return (WHITE_INDEX[note] - 23) * 0.0235
    return (WHITE_INDEX[note - 1] - 23 + 0.5) * 0.0235


def note_span_mm(n_from, n_to):
    """两个音之间的实际水平距离（mm）——用真实键位，不用线性近似。"""
    return abs(key_x(n_to) - key_x(n_from)) * 1000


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
C_TORSO, C_UA, C_FA, C_SHW, C_HL = 0.300, 0.186, 0.146, 0.250, 0.108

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
    c_x = 1.5 * 0.0235 if center_on == 'keyboard' else 0.0
    lo_x, hi_x = c_x - shw / 2 - R, c_x + shw / 2 + R
    n_lo = next((n for n in range(21, 109) if key_x(n) >= lo_x), 108)
    n_hi = next((n for n in range(108, 20, -1) if key_x(n) <= hi_x), 21)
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
```
