"""Every repaired family must execute from question inputs with poisoned caches."""
import json
import pytest
from scripts.audit_recomputed_tasks import check
from re_rl.tasks.recomputed_execution import coverage,verify_scalar
from re_rl.tasks.registry import registry
from re_rl.tasks.generators import ALL_TASK_GENERATORS
from re_rl.tasks.visual.generators import ALL_VISUAL_TASK_GENERATORS


@pytest.mark.parametrize('name',sorted(coverage()))
@pytest.mark.parametrize('language',['ru','en'])
def test_all_recomputed_families_subtypes_and_cache_isolation(name,language):
    kinds=getattr(registry[name],'TASK_TYPES',None) or (['convert','bitwise'] if name=='base_conversion' else [None])
    for kind in kinds:
        result=check((name,5,language,kind))
        assert result['status']=='ok',result


def test_execution_manifest_declares_registered_inputs_and_outputs():
    assert len(coverage()) == 584
    assert set(coverage()) <= set(registry)
    for spec in coverage().values():
        assert spec['inputs'] and spec['derived']
        assert len(set(spec['inputs'])) == len(spec['inputs'])


@pytest.mark.parametrize('text',['12.5','999 12','junk 12','12 extra','1/0','1e999999','NaN'])
def test_scalar_protocol_does_not_extract_a_convenient_last_number(text):
    assert verify_scalar('<answer>'+text+'</answer>',12)==0


def test_typed_replay_preserves_non_json_python_primitives_without_code_loading():
    from collections import deque
    from fractions import Fraction
    from re_rl.tasks.recomputed_replay import encode,decode
    original={('key',1):[Fraction(2,7),deque([1,2]),{3,4},frozenset([5]),complex(2,-3)]}
    payload=json.loads(json.dumps(encode(original)))
    assert decode(payload)==original
    with pytest.raises(ValueError):decode({'kind':'pickle','items':[]})
