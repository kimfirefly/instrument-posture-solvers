# 乐器演奏姿势求解器套件（中文版）

> 让动漫/风格化角色**精准演奏乐器**的姿势与动作求解工具链。
> 覆盖：钢琴 / 坐姿吉他 / 小提琴 / 坐姿贝斯（4 种）。
> 全部为**本地纯几何计算**，无 Blender 依赖，可独立运行。

---

## 一分钟看懂：四个求解器，三种约束类型

| 乐器 | 自由度数 | 求解器性质 | 连续自由度是什么 | 主要瓶颈 |
|---|---|---|---|---|
| **钢琴** | 1 | **解算** | 坐凳高度 | 肘部几何可达性 |
| **坐姿吉他** | 1 | **解算** | 脚踏凳高度 | 琴颈仰角 → 左腕代偿 |
| **小提琴** | 0 | **检查** | ——（解剖固定了持琴位） | 右弓臂横跨身体 |
| **坐姿贝斯** | 0 | **检查** | ——（解剖固定了持琴位） | 手臂负担 vs 弦长 |

> 调用方式不同：
> ```text
> r = solve(H, hl)           # 钢琴 / 吉他：解出一组唯一参数
> c = check_posture(H, hl)   # 小提琴 / 贝斯：返回可行带 + 冲突提示
> ```

---

## 目录结构

```
instrument-posture-solvers/
├── README.md                         ← 英文版（总索引）
├── README.zh.md                      ← 本文件（中文版）
├── CHANGELOG.md                      ← ★ 修订记录：哪些结论可信、哪些被修过
├── core.py                           ← ★ 共享核心：指数几何 + 人体测量学 + 调弦表
├── selftest.py                       ← 一键自检，验证关键不变量（67 项）
├── docs/route-research/
│   └── technical-route-research.md  路线全景、Blender/VRChat/AI 三条路线的可行性对比、
│                                     VRChat 的工程坑、动捕数据集总表
├── piano/
│   ├── standard-piano-posture-blender.md  姿势标准 + 骨节角度表 + Blender 脚本
│   ├── posture-solver-continuous.md       连续求解器原理 + 标定流程
│   └── solver.py                         求解器（纯几何，可独立运行）
├── guitar/
│   ├── seated-guitar-posture-solver.md    指数几何 + 脚踏凳推导 + 把位调度
│   └── guitar_solver.py
├── violin/
│   ├── violin-posture-solver.md           弦选择 + 弓法几何 + 弓臂检查
│   └── violin_solver.py
└── bass/
    ├── seated-bass-posture-solver.md       长弦长 + 琴身位移模型 + 手臂负担
    └── bass_solver.py

```

> **为什么有 `core.py`**：加第四种乐器时发现，三种乐器各自复制了一份指数几何
> 和人体测量学常数，重复率超 40%，且历史上出过"某个模块漏改常数"的事故。
> 抽出共享核心后，新增乐器只需写仪器专属部分。

---

## 快速开始

### 四个求解器都是独立模块

```bash
python3 piano/solver.py           # 钢琴：跑一遍 7 组角色档案
python3 guitar/guitar_solver.py   # 吉他：姿势 + 弦选择 + 把位调度示例
python3 violin/violin_solver.py   # 小提琴：姿势检查 + 弦落点 + 弓法几何
python3 bass/bass_solver.py       # 贝斯：姿势检查 + 覆盖量 + 琴身位移
python3 selftest.py               # 一键自检：验证全部关键不变量（67 项）
```

### 直接调用

```python
from piano.solver import solve as piano_solve
from guitar.guitar_solver import solve_seated, plan_positions
from violin.violin_solver import check_posture, string_for, stop_point
from bass.bass_solver import check_posture as bass_check, body_shift

# 钢琴
r = piano_solve(H=1.70, hl=0.184)
print(r['bench_h'])          # 坐凳面高 0.551 m
print(r['semi'])             # 单手 16 半音（大九度）

# 吉他
g = solve_seated(H=1.55, hl=0.158)
print(g['stool_h'])          # 脚踏凳高 0.164 m
print(g['coverage'])         # 每把位覆盖品数

# 小提琴
v = check_posture(H=1.70, hl=0.184)
print(v['bands'])            # 仰角可行带 (15°, 30°)

# 贝斯
b = bass_check(H=1.70, hl=0.184, L=0.864)
print(b['coverage'][1])      # 34" 第一把位只覆盖 2 个品
print(body_shift(1, 19, 0.864))   # 琴身摆 30.4°、位移 133mm
```

### 接进 Blender

`selftest.py` 验证通过后，求解器的输出可直接驱动 Blender：

| 输出字段 | 驱动什么 |
|---|---|
| `bench_h` / `stool_h` | 琴凳 / 脚踏凳物体的 z |
| `y_body` / `y_elbow` | 角色根物体 y、肘部 IK 目标 |
| `lean_deg` | 骨盆 pitch |
| `arm_swing_deg` | 上臂局部旋转 |
| `note_lo` / `note_hi` | 指尖 IK 目标的合法范围钳制 |
| `stop_point()` / `key_center_x()` | 指尖 IK 目标的世界坐标（**精确**） |

---

## 共享的指数核心

三个乐器共用同一个公式，**只差弦长 L**：

```
x(n) = L · (1 − 2^(−n/12))
```

| 乐器 | L | 含义 |
|---|---|---|
| 吉他 | 645 mm | 弦枕→琴桥 |
| 贝斯 | 864 mm | 弦枕→琴桥（34"） |
| 小提琴 | 328 mm | 弦枕→琴桥 |
| 钢琴 | — | 键位用**白键物理序查表**（黑白键宽度不同，不能用线性近似） |

**贝斯的 12 品恰好在琴颈/琴身接合处** —— `fret_pos(12, L) = L/2`，
这是贝斯的定义性设计，也是它需要「琴身位移」而吉他不需要的原因。

> ⚠️ 钢琴侧的等价陷阱：平均半音间距是 **13.71 mm**（164.5÷12），不是白键宽的一半 11.75 mm。
> E→F、B→C 是整键宽。这条曾经导致"单手音程"被系统性高估 15%，详见 CHANGELOG。

---

## 三个乐器需要三套手型骨节表

**一行都不能复用**：

| 乐器 | 左手形态 |
|---|---|
| 钢琴 | 垂直于键面的**穹顶**（虚握小球） |
| 吉他 | 沿琴颈方向的**拱形指距**（食指最低、小指最高） |
| 贝斯 | 同吉他（按弦拱形），但**拨弦手是第四套** |
| 小提琴 | 按弦拱形 + **握弓** |

钢琴的骨节角度表在 `piano/standard-piano-posture-blender.md` 第 3.2 节。

---

## 标定是必做的一步

三个求解器都区分了两类系数：

- **人体测量学系数**（`C_UA`、`C_FA`、`C_HL` 等）—— 通用，直接可用
- **标定系数**（各 `Cal` 类）—— **针对你的具体骨架，必须标定一次**

最敏感的三个：

| 系数 | 乐器 | 影响 |
|---|---|---|
| `thumb_span = 1.15` | 钢琴 | 拇指→小指 / 手长，**不是**按弦跨距 |
| `index_pinky = 0.70` | 吉他 / 贝斯 | 食指→小指 / 手长，**不含拇指** |
| `bow_ext = 0.72` | 小提琴 | 弓臂伸展系数，**未标定，最不确定** |
| `pivot_from_joint = 0.25` | 贝斯 | 支点位置，直接决定琴身位移量 |

用错第一个/第二个会高估约 40%，直接导致覆盖量算多两品。

---

## 已知边界（诚实清单）

| 模块 | 状态 |
|---|---|
| 钢琴坐姿几何、手位求解 | ✅ 可信 |
| 钢琴手型骨节表 | ✅ 可信（需手工套用） |
| 吉他品位几何、弦选择 | ✅ 可信 |
| 吉他把位调度 | ⚠️ **贪心基线**，非优化指法 |
| 小提琴弦选择、落点、弓法几何 | ✅ 可信 |
| 小提琴弓臂检查 | ⚠️ **量级筛查，未标定** |
| 吉他 `body_tilt` | ⚠️ 猜的默认值，需标定 |
| 三者的手型骨节表 | ❌ 只有钢琴有 |
| 右手动作（拨弦/握弓） | ❌ 未建模 |
| 贝斯琴身摆动的动画过渡 | ❌ 未建模（但位移量已给出） |
| 换把/移把过渡动画 | ❌ 未建模 |

---

## 一条使用原则

> **几何能解的部分交给求解器，手好不好看只能手工调。**
> 求解器回答"身体和手臂该在哪"，不回答"手好不好看"。

---

## 主要外部参考

| 用途 | 来源 |
|---|---|
| VRChat 手指追踪覆盖动画 | [VRChat Creator Docs — Animator Parameters](https://creators.vrchat.com/avatars/animator-parameters) |
| Write Defaults 规则 | [VRC School 中文文档](https://docs.vrcd.org.cn/books/vrc-school-vrchat/page/write-defaults) |
| Quest 组件禁用清单 | [Android Content Limitations](https://vrc-beta-docs.netlify.app/platforms/android/quest-content-limitations) |
| MIDI→手部动作模型 | [PianoMotion10M (ICLR'25)](https://github.com/agnJason/PianoMotion10M) ｜ [S2C (ACM MM'25)](https://github.com/monkek123King/S2C) |
| 真实弹奏动捕数据 | [FürElise (SIGGRAPH Asia'24)](https://www.arxiv.org/abs/2410.05791) |
| 指法数据集 | [PIG](https://github.com/JuliaMusic/PianoFingering.jl) ｜ [Automatic-Piano-Fingering](https://github.com/PRamoneda/Automatic-Piano-Fingering) |
| MIDI→Blender 插件 | [blender-midi-motion](https://github.com/whoisryosuke/blender-midi-motion) ｜ [KeyCraft MIDI](https://extensions.blender.org/add-ons/keycraft-midi) |
| VRChat MIDI/OSC 接线 | [MIDI and OSC in VRChat](https://www.vrcreators.net/docs/vrchat/midi-and-osc-trigger-tutorial) |

完整来源清单见 `docs/route-research/technical-route-research.md` 附录。
