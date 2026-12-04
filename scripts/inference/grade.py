"""证据等级序（唯一权威定义处）。

行政证据等级是**序数**，不是字典序：`max(['B', 'C']) == 'C'` 会把 B 级覆盖成 C 级。
本模块是全仓唯一的等级序来源，其它模块一律从这里导入，不得各自定义。
"""

GRADE_ORDER = {'A': 4, 'B': 3, 'C': 2, 'D': 1, 'NOT_EVIDENCE': 0}

GRADE_VALUES = ('A', 'B', 'C', 'D')


def grade_max(grades):
    """按等级序取最大值；无可用等级返回 'NOT_EVIDENCE'。

    Args:
        grades: 可迭代的等级字符串（'A'/'B'/'C'/'D'/'NOT_EVIDENCE'）。

    Returns:
        等级字符串。
    """
    gs = [g for g in grades if g in GRADE_ORDER]
    if not gs:
        return 'NOT_EVIDENCE'
    return max(gs, key=lambda g: GRADE_ORDER[g])


def grade_min(grades):
    """按等级序取最小值（推理等级 min-closure 用）；无可用等级返回 'NOT_EVIDENCE'。"""
    gs = [g for g in grades if g in GRADE_ORDER]
    if not gs:
        return 'NOT_EVIDENCE'
    return min(gs, key=lambda g: GRADE_ORDER[g])


def grade_le(a, b):
    """a 是否不高于 b（按等级序比较）。"""
    if a not in GRADE_ORDER or b not in GRADE_ORDER:
        return False
    return GRADE_ORDER[a] <= GRADE_ORDER[b]
