# 标准钢琴演奏姿势 · Blender 实现方法

> 适用：动漫角色 / 风格化角色 / 真人比例角色 → Blender → VRChat (AV3 Humanoid)
> 前提：本文件是前面「MIDI → IK 管线」的**零位定义**。IK 目标 = 标准手位 + 音符偏移。
> 单位统一为米（Blender 默认），所有测量值为真实世界尺寸。

---

## 0. 核心方法论：从键盘反推人，而不是从人正推键盘

绝大多数失败案例（耸肩、够不到、塌腕）都源于同一个错误：
**先摆人，再让人去够琴键。**

正确顺序是反过来的：

```
① 键盘面离地 735mm        ← 唯一硬锚点，不可协商
② 肘关节目标 = 键盘面 + 15mm
③ 上肢长度已知 → 反解坐凳高度
④ 中指指尖必须落在中央C → 反解身体前移距离
⑤ 手位确定 → 身体朝向确定（躯干中线略偏右）
```

---

## 1. 参照数值

### 1.1 钢琴（88 键标准三角钢琴 / 立式，ISO 通用）

| 项目 | 数值 | 备注 |
|---|---|---|
| 键盘总宽 | 1222 mm | 52 白键 × 23.5 mm |
| 白键宽度 | 23.5 mm | 前端略窄，约 22.5–23.5 |
| 白键长（可弹区） | 150 mm | |
| 黑键长 | 90 mm | 露出琴键面约 50 mm |
| **键盘面离地高** | **735 mm** | ★ 唯一硬锚点 |
| 键程（可下沉深度） | 10 mm | 手指弯曲目标要受此约束 |
| 延音踏板中心离地 | 220 mm | 右脚或双脚踩踏 |
| 一个八度（C4→C5） | 164.5 mm | 7 个白键 |
| 三角琴键前缘到踏板水平距离 | 约 600 mm | 决定身体前倾量 |

### 1.2 人体测量学（务必按角色实际比例算，不要套标准成人）

设角色身高为 `H`（站姿头顶到脚底）：

| 部位 | 系数 | 说明 |
|---|---|---|
| 坐姿肩高（地面→肩关节） | 0.818 H | 略低于站姿 0.82 H |
| 上臂长（肩→肘） | 0.186 H | |
| 前臂长（肘→腕） | 0.146 H | |
| 手长（腕横纹→中指尖） | 0.108 H | |
| 手掌宽（不含拇指） | 0.054 H | |
| 拇指尖–小指尖最大跨度 | 0.108 H | ★ 见下方锚点校验 |
| 肩宽 | 0.25 H | |

**⚠️ 动漫角色特别提醒**：6 头身角色的手相对身体偏小。若 `拇指-小指跨度 < 164.5mm`，
说明**这只手张不开一个八度**——这不是姿势问题，是模型比例问题。
处理方式（按优先级）：
1. 适度放大手部（多数动漫角色本就这么干，不违和）
2. 选曲时避开宽跨度（超过十度的音程、展平八度）
3. 把角色身高调大直到够用

**校验公式**：`张手跨度 / 164.5 ≥ 1.0` 才算合格的手。

### 1.3 标准演奏姿势的具体要求

**坐姿**
- 坐凳面高度 h_bench：使 **肘关节中心略高于键盘面 10–20 mm**
- 前臂与键盘面平行或略高（不超过 5° 上翘）
- 身体**正对**键盘，躯干中线对齐中央 C4 右侧约一个白键宽（x ≈ +0.024 m），
  这样右手覆盖 C4–C6 更自然，左手不至于过度扭转躯干
- 上背挺直，**肩膀下沉放松**（这是最容易做错的，动画里几乎人手耸肩）
- 躯干整体前倾 5–10°（保持挺直，不是弯腰）
- 头部微抬平视远方，**不看手**

**脚**
- 双脚踏实地面，膝关节约 90° 或略大于
- 右脚（或双脚内侧）踩住延音踏板中心

**手型（最难的部分，见第 3 节）**
- 掌指关节（MCP）拱起成穹顶，形如虚握一枚小球
- 指尖站立接触键面，指甲不压键
- 拇指以**第一指节侧面**接触键面，拇指与手掌之间留 5–10 mm 空隙
- 小指有支撑不塌陷（第三关节支撑）
- 手腕与前臂基本平齐——**既不塌腕，也不上翘**
- 指尖接触点位于白键**距演奏者侧前端 25–35 mm** 处

---

## 2. Blender 实现：坐姿解算

### 2.1 坐标约定

```
        +X →  琴键向右（C4 = x 0，G4 偏右）
        +Y →  远离演奏者（指向琴身内侧）
        +Z →  上

键盘前缘在 y = 0；角色坐在 y < 0 一侧
C4 白键中心在 x = 0
```

### 2.2 坐凳高度解算

坐姿下，地面到肩关节的垂直距离 ≈ `0.818 H − (0.30 H)` 的躯干贡献…
更实用的是直接用经验式（已验证：H=1.70 m 时得 54.6 cm，与真实可调琴凳 48–56 cm 吻合）：

```
h_bench = 键盘面高 + 0.015 − 0.12 × H
```

推导链：
```
肘高目标   = 0.735 + 0.015 = 0.750 m
肘高       ≈ 坐姿肩高 − 上臂长 × cos(15°前倾)
          ≈ (h_bench + 0.30 H) − 0.186 H × 0.966
          ≈ h_bench + 0.30 H − 0.180 H
          = h_bench + 0.12 H
∴ h_bench  = 0.750 − 0.12 H
```

**示例**：H = 1.70 → h_bench = 0.750 − 0.204 = **0.546 m** ✔
**示例**：H = 1.55（较矮动漫角色）→ h_bench = **0.564 m**

### 2.3 身体前移距离解算

约束条件：中指尖能舒适落在 C4，且肩关节**不外展**（外展 = 耸肩）。

```
舒适前伸距离（肩关节→中指尖）≈ 0.44 H × 0.78 ≈ 0.34 H
```

肩关节位于躯干中线两侧 `0.125 H` 处（即半肩宽），故：

```
躯干中线 y 位置 = 0.34 H − 0.125 H − 0.03（指尖到键面横向偏移）
```

**H = 1.70 时**：躯干中线 y ≈ −0.37 m。即臀点约在键盘前缘后方 37 cm。

### 2.4 躯干朝向

- 躯干中线 x 对齐 `+0.024 m`（中央 C4 右侧一个白键宽）
- 若做正面镜头，角色略微侧向会让构图更自然；纯对称姿势更利于批量生成

---

## 3. Blender 实现：手型（最关键、也最难自动化的部分）

### 3.1 为什么手型不能全靠 IK

IK 能把**指尖送到正确的键**，但 IK 解不出**好看的手**。原因：
IK 只最小化指尖位置误差，中间关节怎么摆是次要的——结果通常是手指笔直戳下去，或者关节反折。

**分工原则**：
- **指尖位置** → IK 决定（必须精准）
- **掌指关节（MCP）拱起** → 手动/预设决定（决定美观）
- **中节、末节弯曲** → 手动/约束决定（决定自然度）

真实弹琴时，**近端指骨（MCP→PIP）几乎不主动弯曲**，弯曲主要发生在 PIP 和 DIP。
同时 MCP 会整体上抬形成穹顶。动画里只做"指尖戳"，就会丢掉这个特征。

### 3.2 标准 C4 手位的骨节角度参考

以右手、掌心朝下、拇指搭 C4 为基准（角度为相对 rest pose 的局部旋转）：

| 关节 | 参考旋转 | 说明 |
|---|---|---|
| 手腕（Wrist） | 掌屈 8°，尺偏 0° | 几乎平齐，不塌不翘 |
| 拇指 CMC 外展 | 25° | 拇指与手掌留缝 |
| 拇指 MCP 屈 | 12° | |
| 拇指 IP 屈 | 10° | |
| 食指 MCP 伸展 | −14°（上抬） | ★ 穹顶由此起 |
| 食指 PIP 屈 | 32° | |
| 食指 DIP 屈 | 18° | |
| 中指 MCP 伸展 | −20°（上抬最高） | ★ 中指最长，MCP 最高 |
| 中指 PIP 屈 | 28° | |
| 中指 DIP 屈 | 16° | |
| 无名指 MCP 伸展 | −18° | |
| 无名指 PIP 屈 | 35° | |
| 无名指 DIP 屈 | 20° | |
| 小指 MCP 伸展 | −16° | |
| 小指 PIP 屈 | 38° | |
| 小指 DIP 屈 | 22° | |

**规律记忆**：从食指到小指，PIP 屈曲**递增**（32→28→35→38）、DIP 递增、MCP 上抬先增后减。
这个弧度是手看起来"像手"而不是"像爪子"的唯一原因。

### 3.3 验证方法（一眼看出手对不对）

| 视角 | 正确的样子 | 错误的样子 |
|---|---|---|
| **手背正上方俯视** | 五指轮廓是一条**平滑的下凸弧线**，无折角 | 直线 / 锯齿 / 张牙舞爪 |
| **侧面平视（从拇指侧）** | 指尖呈**瀑布状弧线**，中指最高、小指最低 | 全部平齐 / 中间凹进去 |
| **腕部侧视** | 手背与前臂一条线，手掌不塌 | 腕部下塌形成折角 |
| **手指与键面夹角** | 指尖**站立**在键面，接近垂直 | 指尖平放贴着键面（指甲压键） |
| **掌指关节高度差** | 中指 MCP 比小指 MCP 高 6–10 mm | 齐平（手掌放平 = 没拱起） |

---

## 4. 与 MIDI → IK 管线的衔接

标准姿势定义了**零位**，IK 只需要在这个零位上做偏移：

```
fingertip_target(note, time):
    1. MIDI note → 键的 (x, y) 世界坐标
         x = key_center_x(note)     # 白键按物理索引算，黑键落在白键分界线
                                   # ★ 不是 (note-60)×11.75mm 的线性近似
         y = 0.025                   # 距键盘前缘 25mm（指尖接触点）
         z = 键盘面高 − 键程 × velocity/127    # 按键下沉
    2. 判断手（左手 / 右手）
    3. 指尖目标 = 键位 + 该手指的固定偏移
         偏移量来自标准手型里该手指的 MCP 位置差（见 3.2）
    4. 手腕位置 = 由指尖 IK 反解，或固定在"基准手位"做缓慢跟随
    5. 压键深度上限 = 10mm（真实键程）
```

**关键**：第 1 步的 `y = 0.025` 和 `z` 的下沉量，就是姿势标准 1.3 里那两个数字的直接落地。
**标准姿势不是额外的美术活，它就是 IK 目标函数的偏置项。**

---

## 5. 可运行脚本

```python
# 标准钢琴演奏姿势 · Blender 参考工具
# Blender 3.6+ / 4.x，在 Scripting 工作区粘贴运行
# 单位：米。执行后会在场景中生成：真实尺寸钢琴参考 + 测量辅助物 + 校验摄像机

import bpy
import math

# ══════════════════════════════════════════════════════════
# 1. 常量：真实世界尺寸（米）
# ══════════════════════════════════════════════════════════
WHITE_W      = 0.0235    # 白键宽
WHITE_L      = 0.150     # 白键长
KEYBOARD_H   = 0.735     # ★ 键盘面离地高（唯一硬锚点）
KEY_TRAVEL   = 0.010     # 键程
PEDAL_H      = 0.220     # 延音踏板中心高
TIP_Y        = 0.025     # 指尖接触点距键盘前缘
# ⚠️ 白键宽的一半(11.75mm) 不是平均半音间距！
#    真实键盘 E→F、B→C 之间是整键宽,平均 = 164.5/12 = 13.71mm
SEMI_AVG     = WHITE_W * 7 / 12   # 平均半音间距(仅用于估算,勿用于定位)

WHITE_PITCHES = [0,2,4,5,7,9,11]          # C D E F G A B
BLACK_SEMIS   = {1:0,3:1,6:3,8:4,10:5}     # 音名 -> 在八度内的白键索引


# ══════════════════════════════════════════════════════════
# 2. 人体测量学
# ══════════════════════════════════════════════════════════
class Anthropometry:
    """按角色身高反推所有比例。不要套用标准成人尺寸。"""

    def __init__(self, height, hand_scale=1.0):
        self.H = height
        self.hs = hand_scale

        self.upper_arm = 0.186 * height   # 肩→肘
        self.forearm   = 0.146 * height   # 肘→腕
        self.hand_len  = 0.108 * height * self.hs
        self.palm_w    = 0.054 * height * self.hs
        self.span      = 0.108 * height * self.hs   # 拇指尖-小指尖
        self.shoulder_w = 0.25 * height

    def bench_height(self):
        """解算坐凳面高度：使肘关节略高于键盘面 15mm"""
        return KEYBOARD_H + 0.015 - 0.12 * self.H

    def hip_y(self):
        """躯干中线相对键盘前缘（y=0）的位置，负值"""
        reach = 0.34 * self.H          # 肩关节→中指尖舒适距离
        return -(reach - 0.125 * self.H - TIP_Y)

    def shoulder_center_z(self):
        return self.bench_height() + 0.30 * self.H

    def hand_ok(self):
        """手能否张开一个八度（164.5mm）"""
        return self.span >= WHITE_W * 7

    def report(self):
        return (
            f"身高 H        : {self.H*1000:6.1f} mm\n"
            f"坐凳面高      : {self.bench_height()*1000:6.1f} mm  "
            f"(标准琴凳 480–560)\n"
            f"躯干中线 y    : {self.hip_y()*1000:6.1f} mm\n"
            f"肩关节中心 z  : {self.shoulder_center_z()*1000:6.1f} mm\n"
            f"张手跨度      : {self.span*1000:6.1f} mm  "
            f"(需 ≥ {WHITE_W*7*1000:.1f} mm)\n"
            f"八度检查      : {'✅ 通过' if self.hand_ok() else '❌ 手太小，需放大或换曲'}"
        )


# ══════════════════════════════════════════════════════════
# 3. MIDI 音符 → 世界坐标指尖目标
# ══════════════════════════════════════════════════════════
# 白键在键盘上的物理索引（自左向右，A0 = 索引 0）
WHITE_INDEX = {}
for _n in range(21, 109):
    if _n % 12 in (0, 2, 4, 5, 7, 9, 11):
        WHITE_INDEX[_n] = len(WHITE_INDEX)


def key_center_x(note):
    """MIDI note → 键中心的世界 x 坐标。中央 C (60) 精确落在 x = 0。

    真实钢琴并非每半音等宽：白键宽 23.5mm，黑键夹在相邻白键的分界线上。
    因此这里按白键物理索引计算，而不是 (note-60) × 半音宽 的线性近似。
    """
    if note % 12 in (0, 2, 4, 5, 7, 9, 11):
        return (WHITE_INDEX[note] - 23) * WHITE_W      # C4 白键索引为 23 → x = 0
    else:
        # 黑键：位于其下方白键与右邻白键的分界
        return (WHITE_INDEX[note - 1] - 23 + 0.5) * WHITE_W


def note_to_key_xy(note):
    """MIDI note → 该琴键在键盘面上的 (x, y)。"""
    return key_center_x(note), TIP_Y


def key_press_depth(velocity):
    """力度 → 键下沉深度（米），受真实键程 10mm 限制"""
    return KEY_TRAVEL * (max(0, min(127, velocity)) / 127.0)


def fingertip_target(note, velocity):
    """完整指尖 IK 目标。直接填进 Blender 的 IK constraint target。"""
    x, y = note_to_key_xy(note)
    return (x, y, KEYBOARD_H - key_press_depth(velocity))


def hand_side(note):
    """粗略判断手归属。注意：这是兜底，正式流程请用指法估计或真人录制。"""
    return 'L' if note < 60 else 'R'


# ══════════════════════════════════════════════════════════
# 4. 构建场景参考物
# ══════════════════════════════════════════════════════════
def make_box(name, size, location, collection):
    """极简立方体工具"""
    mesh = bpy.data.meshes.new(name)
    bm_verts = [(sx*size[0]/2, sy*size[1]/2, sz*size[2]/2)
                for sx in (-1,1) for sy in (-1,1) for sz in (-1,1)]
    faces = [(0,1,3,2),(4,6,7,5),(0,2,6,4),(1,5,7,3),(0,4,5,1),(2,3,7,6)]
    mesh.from_pydata(bm_verts, [], faces)
    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)
    obj.location = location
    return obj


def build_piano_reference(collection):
    """生成 88 键真实尺寸参考。只用于对位，不用于最终渲染。"""
    print("── 88 键参考键盘 ──")
    total_w = WHITE_W * 52

    # 几何中心在 C4 右侧约 1.5 个白键宽（A0→C8 共 52 白键，C4 是第 24 个）
    center_x = WHITE_W * 2.5
    make_box("REF_PianoBody",
             (total_w + 0.14, 0.95, 0.12),
             (center_x, 0.55, KEYBOARD_H - 0.06), collection)

    # 白键
    for note, i in WHITE_INDEX.items():
        make_box(f"REF_White_{note}",
                 (WHITE_W, WHITE_L, 0.022),
                 ((i - 23) * WHITE_W, WHITE_L / 2, KEYBOARD_H - 0.011),
                 collection)

    # 黑键
    blacks = 0
    for note in range(21, 109):
        if note % 12 in (0, 2, 4, 5, 7, 9, 11):
            continue
        make_box(f"REF_Black_{note}",
                 (WHITE_W * 0.55, 0.090, 0.030),
                 ((WHITE_INDEX[note - 1] - 23 + 0.5) * WHITE_W,
                  0.090 / 2, KEYBOARD_H + 0.004),
                 collection)
        blacks += 1

    whites = len(WHITE_INDEX)
    print(f"  白键 {whites} / 黑键 {blacks}  （标准应为 52 / 36）")
    print(f"  键盘跨度 x ∈ [{-(24)*WHITE_W:.4f}, {(51-24)*WHITE_W:.4f}]"
          f"，总宽 {total_w*1000:.1f} mm（标准 1222 mm）")
    print(f"  C4 中心 x = {key_center_x(60):.6f}（应为 0）")

    # 琴凳（仅示意高度）
    make_box("REF_Bench", (0.46, 0.32, 0.05), (center_x, -0.36, 0.0), collection)
    # 踏板
    make_box("REF_Pedal", (0.16, 0.22, 0.03), (center_x, 0.10, PEDAL_H), collection)


def build_measurement_helpers(collection, anth):
    """放置几个关键高度的参考平面/线，用于肉眼校验"""
    center_x = WHITE_W * 2.5
    for name, z in [("REF_KeyTop", KEYBOARD_H),
                    ("REF_ElbowTarget", KEYBOARD_H + 0.015),
                    ("REF_BenchSeat", anth.bench_height()),
                    ("REF_ShoulderCenter", anth.shoulder_center_z())]:
        plane = make_box(name, (1.30, 1.30, 0.002), (center_x, -0.10, z), collection)
        plane.display_type = 'WIRE'
        plane.hide_render = True

    # 指尖接触线（距前缘 25mm）
    line = make_box("REF_TipContactLine", (1.24, 0.002, 0.002),
                    (center_x, TIP_Y, KEYBOARD_H), collection)
    line.display_type = 'WIRE'


def build_check_camera(collection):
    """校验摄像机：三个正交视角，用来执行第 3.3 节的手型检查"""
    specs = [
        ("CAM_Top",    (0.0,  -0.25, 1.60), (0.0, -0.25, 0.73), 0.45),
        ("CAM_Side",   (-0.45, -0.10, 0.95), (0.0, -0.10, 0.80), 0.45),
        ("CAM_TWIST",  (0.32,  -0.45, 1.05), (0.0, -0.30, 0.80), 0.30),
    ]
    for name, loc, target, scale in specs:
        cam_data = bpy.data.cameras.new(name)
        cam_data.type = 'ORTHO'
        cam_data.ortho_scale = scale
        cam = bpy.data.objects.new(name, cam_data)
        collection.objects.link(cam)
        cam.location = loc
        # 简易 look-at
        dx = target[0]-loc[0]; dy = target[1]-loc[1]; dz = target[2]-loc[2]
        cam.rotation_euler = (math.atan2(math.hypot(dx,dy), dz), 0,
                              math.atan2(dy, dx) + math.pi/2)
    print("✓ 已生成 3 个正交校验摄像机：CAM_Top / CAM_Side / CAM_TWIST")


# ══════════════════════════════════════════════════════════
# 5. 主流程
# ══════════════════════════════════════════════════════════
def main():
    CHAR_HEIGHT = 1.70          # ← 改成你的角色实际身高
    HAND_SCALE  = 1.0           # ← 手太小就调大

    coll = bpy.data.collections.new("PIANO_REF")
    bpy.context.scene.collection.children.link(coll)

    anth = Anthropometry(CHAR_HEIGHT, HAND_SCALE)
    print("\n══ 坐姿解算 ══")
    print(anth.report())

    build_piano_reference(coll)
    build_measurement_helpers(coll, anth)
    build_check_camera(coll)

    # 示例：C4 中央 C 中央力度
    tx, ty, tz = fingertip_target(60, 100)
    print(f"\n══ IK 目标示例 ══")
    print(f"  MIDI 60 (中央C) 力度100 → ({tx:.4f}, {ty:.4f}, {tz:.4f})")
    print(f"  归手：{hand_side(60)}")
    print(f"  中央C 键面 z = {KEYBOARD_H:.4f}，按压后下沉 "
          f"{key_press_depth(100)*1000:.1f} mm")

    print("\n✓ 完成。切换到 CAM_Top / CAM_Side / CAM_TWIST 做手型检查。")


if __name__ == "__main__":
    main()
```

---

## 6. 常见错误对照表

| 错误 | 表现 | 原因 | 修正 |
|---|---|---|---|
| 耸肩 | 肩线明显抬高、上方有缝隙 | 坐凳过高 / 身体前移不足 | 降凳 3–5 cm，或身体再前移 |
| 够不到中央C | 手臂伸直才碰到、躯干后仰 | 距离太远 / 角色臂长不足 | 身体前移，或选跨度小的曲子 |
| 弯腰驼背 | 躯干前倾过大 | 距离太近 | 后撤 5–8 cm |
| 塌腕 | 手背与前臂成折角 | IK 只管指尖不分手腕 | 单独约束腕关节，加 rotation limit |
| 手掌放平 | 看不到穹顶，MCP 齐平 | 只做了指尖 IK | 手动抬 MCP，参考 3.2 表 |
| 手指戳键 | 指尖平贴键面 | 指尖目标 z 设得太浅 | 目标下沉到 `键面 − 10mm × velocity` |
| 穿模 | 手指穿过键面 | 目标 z 低于键底 | 限制 `z ≥ 键盘面 − 键程` |
| 手腕上翘 | 前臂后段下沉明显 | 凳子偏高 + 手腕目标太前 | 降凳，或把手腕目标前移 |
| 脚不踏实 | 身体重心飘 | IK 没做脚部接地 | 脚部单独打关键帧或加 IK 到地面 |

---

## 7. VRChat 导出注意

1. **烘焙优先**：IK 一律在 Blender 侧解算并烘焙成骨骼关键帧。Quest 上 FinalIK 被完全禁用，依赖它的方案在移动端会失效。
2. **手指骨骼数**：Quest 上限 150 根骨骼。标准 Humanoid 手部约 5 手指 × 3 节 × 2 手 = 30 根，加上小指/拇指根骨约 34 根，留给身体 115 根，够用。
3. **动画分段**：按乐句切 clip，不要整曲一个长 clip（理由见前一份调研的对齐章节）。
4. **手指 Tracking 切换**：VRChat 侧用 `Tracking Control` state behavior 把手指从 Tracking 切到 Animation，否则本地玩家放下手时你的动画会被追踪覆盖。

---

## 附：数值速查

```
键盘面高        735 mm     ← 锚点
键程            10 mm
八度宽度        164.5 mm
指尖接触点      距前缘 25 mm
坐凳面高        735 + 15 − 0.12×H  (mm)
躯干中线前移    0.34H − 0.125H − 25  (mm)
MCP 高度差      中指比小指高 6–10 mm
拇指 CMC 外展   25°
```

**核心校验**：`张手跨度 ≥ 164.5 mm`。这一条不过，其他都不用调了。
