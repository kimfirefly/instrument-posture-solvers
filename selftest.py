#!/usr/bin/env python3
"""
乐器演奏姿势求解器套件 · 一键自检

验证三个求解器的关键不变量。任何一个失败都会以非零码退出。

    python3 selftest.py          # 完整自检
    python3 selftest.py -v       # 附带打印各求解器的完整输出
"""
import os
import sys
import math

HERE = os.path.dirname(os.path.abspath(__file__))
for sub in ("piano", "guitar", "violin", "bass"):
    p = os.path.join(HERE, sub)
    if os.path.isdir(p) and p not in sys.path:
        sys.path.insert(0, p)

PASS, FAIL = [], []


def check(name, got, want, tol=None):
    if tol is None:
        ok = got == want
        detail = f"got={got!r} want={want!r}"
    else:
        ok = abs(got - want) <= tol
        detail = f"got={got!r} want={want!r} tol={tol}"
    (PASS if ok else FAIL).append(name)
    print(f"  {'✅' if ok else '❌'} {name:38s} {detail}")
    return ok


def section(t):
    print(f"\n── {t} " + "─" * max(0, 46 - len(t)))


# ══════════════════════════════════════════════════════════
section("模块可导入")
try:
    import solver as P
    import guitar_solver as G
    import violin_solver as V
    import bass_solver as B
    check("四个模块全部导入成功", True, True)
except Exception as e:
    print(f"  ❌ 导入失败: {e}")
    sys.exit(1)


# ══════════════════════════════════════════════════════════
section("钢琴：键位几何")
check("中央 C (MIDI 60) x 坐标", P.key_center_x(60), 0.0, 1e-12)
check("白键数量", len(P.WHITE_INDEX), 52)
check("黑键数量", 108 - 21 + 1 - len(P.WHITE_INDEX), 36)
check("键盘总宽 (mm)", (P.key_center_x(108) - P.key_center_x(21)) * 1000
      + P.WHITE_W * 1000, 1222.0, 0.5)
check("八度 C4→C5 (mm)", P.note_span_mm(60, 72), 164.5, 0.5)
check("E4→F4 键距 (mm)（整键宽）", P.note_span_mm(64, 65), 23.5, 0.01)
check("C4→C#4 键距 (mm)", P.note_span_mm(60, 61), 11.75, 0.01)
check("平均半音间距 (mm)", P.SEMI_AVG * 1000, 13.708, 0.01)


section("钢琴：求解器")
r = P.solve(H=1.70, hl=0.184)
check("标准成人坐凳面高 (mm)", r['bench_h'] * 1000, 551.4, 0.5)
check("标准成人单手音程 (半音)", r['semi'], 16)
check("音程名", P.ivl(r['semi']), "大九度")
check("手长 150mm → 刚好八度", P.max_interval(0.150, P.Cal()), 12)
check("手长 143.0mm → 差 0.1mm 不够", P.max_interval(0.1430, P.Cal()), 11)
check("手长 143.1mm → 刚够八度", P.max_interval(0.1431, P.Cal()), 12)
check("手长 128mm → 不足八度", P.max_interval(0.128, P.Cal()), 11)
# 连续性：手长单调
check("音程随手长单调不减",
      P.max_interval(0.140, P.Cal()) <= P.max_interval(0.170, P.Cal())
      <= P.max_interval(0.200, P.Cal()), True, True)


# ══════════════════════════════════════════════════════════
section("吉他：指数几何")
check("第 12 品距弦枕 (mm)", G.fret_pos(12) * 1000, 322.5, 0.1)
check("第 1 品距弦枕 (mm)", G.fret_pos(1) * 1000, 36.2, 0.1)
check("八度跨度 1→13 (mm)", G.octave_span(1) * 1000, 304.4, 0.2)
check("八度跨度 12→24 (mm)", G.octave_span(12) * 1000, 161.2, 0.2)
check("八度跨度每升八度减半",
      G.octave_span(12) / G.octave_span(0), 0.5, 0.01)
check("fret_of(C4)", G.fret_of(60)[0], 1)
check("fret_of(C4) 弦名", G.fret_of(60)[1], "B3")
check("fret_of(E4) 空弦", G.fret_of(64)[0], 0)
check("fret_of(C6)", G.fret_of(84)[0], 20)
check("1 品弦间距 (mm)", G.string_gap(1) * 1000, 8.3, 0.1)


section("吉他：求解器")
g = G.solve_seated(1.70, 0.184)
check("脚踏凳高 (mm)", g['stool_h'] * 1000, 179.3, 1.0)
check("琴颈仰角落在舒适窗内",
      30.0 <= g['neck_deg'] <= 45.0, True, True)
check("覆盖品数随手长单调不减",
      G.solve_seated(1.70, 0.158)['coverage'][1]
      <= G.solve_seated(1.70, 0.184)['coverage'][1]
      <= G.solve_seated(1.70, 0.205)['coverage'][1], True, True)
# 把位调度不得死循环，且结果覆盖全部音符
seq = [60, 62, 64, 65, 67, 69, 71, 72, 74, 76, 77, 79, 81, 83, 84]
groups = G.plan_positions(seq, g, 1)
check("把位调度音符数守恒", sum(len(x[2]) for x in groups), len(seq))
check("把位调度不产生空组", all(len(x[2]) > 0 for x in groups), True, True)


# ══════════════════════════════════════════════════════════
section("小提琴：几何")
check("E5 弦 +2 半音落点 (mm)", V.stop_point(2) * 1000, 35.8, 0.2)
check("E5 弦 +7 半音落点 (mm)", V.stop_point(7) * 1000, 109.1, 0.2)
check("E6 落点 (mm)", V.stop_point(12) * 1000, 164.0, 0.2)
check("弦选择 C4 → G 弦", V.string_for(60)[0], "G")
check("弦选择 A4 → A 弦", V.string_for(69)[0], "A")
check("弦选择 E5 → E 弦", V.string_for(76)[0], "E")
check("半音反解 round-trip", V.semi_at(V.stop_point(5)), 5.0, 1e-9)


section("小提琴：弓法")
check("♩=120 全弓行程 (mm)", V.bow_travel(120, 1.0) * 1000, 105.0, 15.0)
check("慢弓行程 > 快弓行程",
      V.bow_travel(60, 1.0) > V.bow_travel(120, 1.0), True, True)
check("行程不超过实用弓段",
      V.bow_travel(20, 2.0) <= V.BOW_LEN * 0.62 + 1e-9, True, True)


section("跨模块一致性")
check("吉他与小提琴共享指数核心（同一公式不同 L）",
      abs((G.fret_pos(12) / 0.645) - (V.stop_point(12) / 0.328)) < 1e-12,
      True, True)
check("四个求解器均产出坐/立姿数值",
      all(isinstance(x, (int, float))
          for x in (P.solve(1.7, 0.184)['bench_h'],
                    G.solve_seated(1.7, 0.184)['stool_h'],
                    V.check_posture(1.7, 0.184)['tilt_deg'],
                    B.check_posture(1.7, 0.184)['neck_deg'])), True, True)
check("四模块共享同一指数核心（仅 L 不同）",
      abs(G.fret_pos(12) / 0.645 - V.stop_point(12) / 0.328) < 1e-12
      and abs(G.fret_pos(12) / 0.645 - B.fret_pos(12, 0.864) / 0.864) < 1e-12,
      True, True)


# ══════════════════════════════════════════════════════════
section("贝斯：长弦长几何")
check("34\" 第 12 品距弦枕 (mm)", B.fret_pos(12, 0.864) * 1000, 432.0, 0.1)
check("34\" 第 1 品距弦枕 (mm)", B.fret_pos(1, 0.864) * 1000, 48.5, 0.1)
check("34\" 八度跨度 1→13 (mm)", B.octave_span(1, 0.864) * 1000, 407.8, 0.3)
check("30\" 第 12 品 (mm)", B.fret_pos(12, 0.762) * 1000, 381.0, 0.1)
check("贝斯 12 品 = 半个弦长（定义性设计）",
      B.fret_pos(12, 0.864), 0.5 * 0.864, 1e-9)
check("fret_of(E1) 空弦", B.fret_of(28, 4)[0], 0)
check("fret_of(G2) 空弦", B.fret_of(43, 4)[0], 0)
check("fret_of(E2)", B.fret_of(40, 4)[0], 2)
check("fret_of(G3) → G2弦 12品", B.fret_of(55, 4)[1], "G2")


section("贝斯：覆盖量随弦长骤减（贝斯 vs 吉他）")
_bass_cov = B.max_frets(0.129, 1, 0.864)
_gtr_cov = G.max_frets(0.129, 1, 0.645)
check("34\" 贝斯第一把位覆盖品数", _bass_cov, 2)
check("25.5\" 吉他第一把位覆盖品数", _gtr_cov, 4)
check("贝斯覆盖量严格少于吉他", _bass_cov < _gtr_cov, True, True)


section("贝斯：琴身位移模型")
_dt, _dm = B.body_shift(1, 19, 0.864)
check("1→19品 琴身转角 (rad)", round(_dt, 4), 0.5307, 0.005)
check("1→19品 琴身位移 (mm)", round(_dm * 1000, 0), 133, 2)
check("位移随把位距离单调不减",
      B.body_shift(1, 5, 0.864)[1] <= B.body_shift(1, 12, 0.864)[1]
      <= B.body_shift(1, 19, 0.864)[1], True, True)


section("贝斯：姿势检查")
_br = B.check_posture(1.70, 0.184, 0.864, 4)
check("标准成人够到 19 品", _br['max_fret'], 19)
check("手臂负担最重在弦枕端(1品)", _br['hardest_fret'], 1)
check("手臂角度随把位递减",
      _br['arm_by_fret'][1] > _br['arm_by_fret'][12] > _br['arm_by_fret'][19],
      True, True)
check("贝斯 4 弦 / 5 弦均可解算",
      B.check_posture(1.70, 0.184, 0.864, 5)['max_fret'] > 0, True, True)
# 小角色 + 标准贝斯：够不到弦枕（1品），但中高把位仍可达
_small = B.check_posture(1.35, 0.130, 0.864, 4)
check("5头身Q版够不到弦枕(1品)", 1 in _small['over_frets'], True, True)
check("5头身Q版仍够得到中高把位", _small['max_fret'], 19)
check("标准成人够得到全部(无超出品)", _br['over_frets'], [])


# ══════════════════════════════════════════════════════════
print("\n" + "═" * 56)
print(f"  通过 {len(PASS)}   失败 {len(FAIL)}")
if FAIL:
    print("\n  失败项：")
    for f in FAIL:
        print(f"    ❌ {f}")
print("═" * 56)

if "-v" in sys.argv:
    print("\n\n████ 钢琴 ████")
    print(P.fmt(P.solve(1.70, 0.184)))
    print("\n████ 吉他 ████")
    print(G.fmt(G.solve_seated(1.70, 0.184)))
    print("\n████ 小提琴 ████")
    print(V.fmt_posture(V.check_posture(1.70, 0.184)))
    print("\n████ 贝斯 ████")
    print(B.fmt(B.check_posture(1.70, 0.184, 0.864, 4)))

sys.exit(1 if FAIL else 0)
