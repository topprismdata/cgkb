"""推理运行协议（只读边界 / VALID-INVALID / manifest 双哈希口径）的测试。"""

import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))

import pytest

from inference.run_protocol import (INFERENCE_OUTPUT_ROOT, byte_sha256, jcs_sha256,
                                     make_run_id, resolve_run_dir, resolve_run_status,
                                     snapshot_frozen, verify_frozen, write_manifest)


def _write(root, rel, content='x'):
    p = os.path.join(root, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', encoding='utf-8') as f:
        f.write(content)
    return p


def test_snapshot_and_verify_detects_change(tmp_path):
    root = str(tmp_path)
    rel = 'frozen/a.json'
    _write(root, rel, '{"v":1}')
    before = snapshot_frozen(root, (rel,))
    ok, violations = verify_frozen(before, before)
    assert ok and violations == []

    _write(root, rel, '{"v":2}')
    after = snapshot_frozen(root, (rel,))
    ok2, violations2 = verify_frozen(before, after)
    assert not ok2
    assert violations2[0]['reason'] == 'hash_changed'


def test_verify_flags_missing_artifact(tmp_path):
    root = str(tmp_path)
    rel = 'frozen/a.json'
    _write(root, rel)
    before = snapshot_frozen(root, (rel,))
    ok, violations = verify_frozen(before, {})
    assert not ok
    assert violations[0]['reason'] == 'missing_in_after'


def test_run_status_invalid_when_frozen_changed():
    assert resolve_run_status(False, True, True) == 'INVALID'
    assert resolve_run_status(True, False, True) == 'INVALID'
    assert resolve_run_status(True, True, False) == 'INVALID'
    assert resolve_run_status(True, True, True) == 'VALID'


def test_run_dir_is_outside_frozen_output(tmp_path):
    root = str(tmp_path)
    d = resolve_run_dir(root, 'run-1')
    assert d.startswith(os.path.join(root, INFERENCE_OUTPUT_ROOT))
    assert 'changsha-rural-preflight-r01' not in d


def test_jcs_hash_is_key_order_independent_but_byte_hash_is_not(tmp_path):
    root = str(tmp_path)
    a = {'b': 1, 'a': 2}
    b = {'a': 2, 'b': 1}
    assert jcs_sha256(a) == jcs_sha256(b)

    p1 = _write(root, 'o1.json', json.dumps(a, ensure_ascii=False))
    p2 = _write(root, 'o2.json', json.dumps(b, ensure_ascii=False))
    assert byte_sha256(p1) != byte_sha256(p2)


def test_manifest_records_both_hash_conventions_and_frozen_state(tmp_path):
    root = str(tmp_path)
    rel = 'frozen/a.json'
    _write(root, rel, '{"v":1}')
    before = snapshot_frozen(root, (rel,))
    after = snapshot_frozen(root, (rel,))
    ok, violations = verify_frozen(before, after)

    art_rel = 'build-output/r12-inference/runs/run-1/chains.json'
    manifest = write_manifest(
        root, 'run-1',
        run_status=resolve_run_status(ok, True, True),
        frozen_before=before, frozen_after=after, frozen_violations=violations,
        artifacts={art_rel: {'chains': []}},
        gates_summary={'n_checks': 14, 'pass': 14, 'fail': 0},
    )

    assert manifest['run_status'] == 'VALID'
    assert manifest['frozen_artifacts']['unchanged'] is True
    entry = manifest['artifacts'][art_rel]
    assert entry['byte_sha256'] != entry['content_sha256_jcs']
    assert os.path.exists(os.path.join(root, manifest['manifest_path']))
    assert os.path.exists(os.path.join(root, art_rel))


def test_manifest_run_status_invalid_is_recorded(tmp_path):
    root = str(tmp_path)
    rel = 'frozen/a.json'
    _write(root, rel, '{"v":1}')
    before = snapshot_frozen(root, (rel,))
    _write(root, rel, '{"v":2}')
    after = snapshot_frozen(root, (rel,))
    ok, violations = verify_frozen(before, after)
    manifest = write_manifest(
        root, 'run-2',
        run_status=resolve_run_status(ok, True, True),
        frozen_before=before, frozen_after=after, frozen_violations=violations,
        artifacts={'build-output/r12-inference/runs/run-2/chains.json': {'chains': []}},
        gates_summary={'n_checks': 14, 'pass': 0, 'fail': 14},
    )
    assert manifest['run_status'] == 'INVALID'
    assert manifest['frozen_artifacts']['violations']


def test_output_schema_rejects_candidate_with_abstain_reason():
    """输出契约：候选结论不得带弃权原因；弃权条目必须带原因。"""
    schema_path = (Path(__file__).resolve().parents[1] / 'scripts' / 'inference' / 'spec'
                    / 'inference.schema.json')
    schema = json.load(open(schema_path, encoding='utf-8'))
    from jsonschema import Draft202012Validator
    Draft202012Validator.check_schema(schema)
    v = Draft202012Validator(schema)

    base = {
        'gate_id': 'R12-INFERENCE', 'run_id': 'r', 'run_status': 'VALID',
        'engine_version': 'e/1', 'ledger_sha256': 'a' * 64,
        'chains': [{
            'proof_id': 'PROOF-1', 'candidate_id': 'CAND-1', 'rule_id': 'RB-001',
            'rule_version': 1, 'premise_class': 'OBSERVATION', 'entity_key': 'X|镇',
            'decision': 'CANDIDATE', 'abstain_code': '', 'abstain_reason': '',
            'premise_ids': ['C-1'], 'evidence_ids': ['E-1'], 'minimal_support_set': ['C-1'],
            'derivation_path': ['x'], 'premise_grades': {'C-1': 'B'}, 'rule_cap': 'C',
            'source_family_caps': {}, 'result_grade': 'B', 'engine_version': 'e/1',
        }],
    }
    assert v.is_valid(base), list(v.iter_errors(base))

    bad = json.loads(json.dumps(base))
    bad['chains'][0]['abstain_reason'] = 'oops'
    assert not v.is_valid(bad)

    bad2 = json.loads(json.dumps(base))
    bad2['chains'][0].update({'decision': 'ABSTAIN', 'abstain_code': 'UNKNOWN_CONDITION',
                               'abstain_reason': '', 'result_grade': 'NOT_EVIDENCE'})
    assert not v.is_valid(bad2)
