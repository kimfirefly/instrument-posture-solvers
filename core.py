"""
乐器演奏姿势求解器套件 · 共享核心

被 solver.py（钢琴）/ guitar_solver.py / violin_solver.py / bass_solver.py 共用。

抽出共享核心的原因：第四种乐器（贝斯）加入时发现，
三种乐器的重复代码已经超过 40%，且每次新增乐器都会引入
"某个模块漏改常数"的风险（历史上已发生过，见 CHANGELOG #2 / #7）。

共享的是**与乐器无关**的部分：
  - 指数几何   x = L(1 − 2^(−n/12))       弦长/键距的通用模型
  - 人体测量学 上肢长度比例
  - 调弦表     音高 → 弦 → 品号

乐器专属的部分（弦长、命名规范、琴体几何）留在各自模块。
"""

import math

# ══════════════════════════════════════════════════════════
# 人体测量学系数（通用，成人参考值）
# ══════════════════════════════════════════════════════════
C_TORSO = 0.300   # 坐姿躯干垂直高 / 身高
C_UA    = 0.186   # 上臂长 / 身高
C_FA    = 0.146   # 前臂长 / 身高
C_HL    = 0.108   # 手长 / 身高
C_SHW   = 0.250   # 肩宽 / 身高
C_THIGH = 0.245   # 大腿长 / 身高


class Anthropometry:
    """按身高反推所有比例。不要套用标准成人尺寸。"""

    def __init__(self, height, hand_scale=1.0):
        self.H = height
        self.hs = hand_scale
        self.ua = C_UA * height
        self.fa = C_FA * height
        self.hl = C_HL * height * hand_scale
        self.torso = C_TORSO * height
        self.thigh = C_THIGH * height
        self.shoulder_w = C_SHW * height
        self.shw_half = self.shoulder_w / 2
        self.palm_w = 0.054 * height * hand_scale
        self.span = 0.108 * height * hand_scale

    def reach(self, factor=0.80, extra_hand=0.40):
        """肩关节到指尖的舒适伸展距离（米）"""
        return (self.ua + self.fa + extra_hand * self.hl) * factor


# ══════════════════════════════════════════════════════════
# 指数几何 —— 全部乐器的共同内核
# ══════════════════════════════════════════════════════════
def exp_pos(n, L):
    """第 n 品（+n 半音）距弦枕的距离（米）。

    等比数列，非等差。吉他/贝斯/小提琴共用，只差弦长 L。
    """
    return L * (1 - 2 ** (-n / 12))


def octave_span(n, L):
    """第 n 品到第 n+12 品的物理跨度 = 0.5·L·2^(−n/12)，每升八度减半"""
    return 0.5 * L * 2 ** (-n / 12)


def semi_at(x, L):
    """弦上距弦枕 x 处的半音偏移（连续解）"""
    return -12 * math.log2(1 - x / L)


def max_frets(span_m, start, L, cap=24):
    """按弦跨距 → 在第 start 品把位能覆盖的品数"""
    k = 0
    while k < cap and (exp_pos(start + k + 1, L) - exp_pos(start, L)) <= span_m:
        k += 1
    return k


def string_gap(fret_n, nut_w, scale_ratio, L):
    """第 fret_n 品的弦间距（米）。

    琴颈宽度从弦枕宽线性过渡到 12 品处的 scale_ratio × 弦枕宽。
    （仅建模 12 品以下的颈部收窄，不含弦枕→琴桥的扇形张开）
    """
    d = 1 - 2 ** (-fret_n / 12)
    width = nut_w * (1 - d) + nut_w * scale_ratio * d
    return width / 5


# ══════════════════════════════════════════════════════════
# 调弦表 → 音高 → 弦 → 品号
# ══════════════════════════════════════════════════════════
GUITAR_TUNING = [('E2', 40), ('A2', 45), ('D3', 50), ('G3', 55), ('B3', 59), ('E4', 64)]
BASS_TUNING_4 = [('E1', 28), ('A1', 33), ('D2', 38), ('G2', 43)]
BASS_TUNING_5 = [('B0', 23), ('E1', 28), ('A1', 33), ('D2', 38), ('G2', 43)]
VIOLIN_TUNING = [('G3', 55), ('D4', 62), ('A4', 69), ('E5', 76)]

NAMES = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B']


def nn(note):
    """MIDI 音高 → 音名，如 60 → C4"""
    return f"{NAMES[note % 12]}{note // 12 - 1}"


def fret_of(note, tuning, octave=0):
    """MIDI 音高 → 自然把位（该音在最低品的那根弦上）

    返回 (品号, 弦名)。弦名带八度，如 'E2'。
    """
    n = note + 12 * octave
    best = None
    for nm, o in tuning:
        f = n - o
        if f >= 0 and (best is None or f < best[0]):
            best = (f, nm)
    return best if best else (None, None)


def string_for(note, tuning, prefer='high'):
    """选弦：'high' = 尽量用低音弦（音准稳），'low' = 尽量用高音弦"""
    cands = [(note - o, nm, o) for nm, o in tuning if note >= o]
    if not cands:
        nm, o = tuning[0]
        return (nm, o, note - o)
    best = min(cands) if prefer == 'high' else max(cands)
    return (best[1], best[2], best[0])


# ══════════════════════════════════════════════════════════
# 音程命名
# ══════════════════════════════════════════════════════════
_IVL = {0: '纯一', 1: '小二', 2: '大二度', 3: '小三度', 4: '大三度', 5: '纯四',
        6: '三全音', 7: '纯五', 8: '小六度', 9: '大六度', 10: '小七度',
        11: '大七度', 12: '八度', 13: '小八度', 14: '大八度', 15: '九度',
        16: '大九度', 17: '十度', 18: '小十度', 19: '大十度'}


def ivl(n):
    """半音数 → 音程名"""
    return _IVL.get(n, f'{n} 半音')
