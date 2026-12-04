import re
from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / 'scripts' / 'build_fence.py'


def test_name_fallback_order():
    """名称提取必须覆盖湖南 T02 的 CJDCQMC 字段，且排在 comname 之前。"""
    text = SRC.read_text(encoding='utf-8')
    m = re.search(r"name = str\((.*?)\)\.strip\(\)", text)
    assert m, '未找到名称提取行'
    chain = m.group(1)
    for field in ("'XZQMC'", "'name'", "'村名'", "'CJDCQMC'", "'BLOCK_NAME'", "'comname'"):
        assert field in chain, f'名称提取缺 {field}'
    assert chain.index("'CJDCQMC'") < chain.index("'comname'"), 'CJDCQMC 顺序错误'
