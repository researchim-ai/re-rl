"""Check every shipped proof with a real Lean kernel and collect its goal states."""
import pytest
from re_rl.tasks.formal.theorem_templates import THEOREM_TEMPLATES
from re_rl.tasks.formal.lean_execution import check_proof
from re_rl.tasks.formal.lean_proof.task import LeanProofTask

TEMPLATES=[template for group in THEOREM_TEMPLATES.values() for template in group]


@pytest.mark.parametrize('template',TEMPLATES,ids=lambda t:t.name)
def test_all_templates_kernel_checked(template):
    actual=template.get_random_instance();result=check_proof(actual.theorem,actual.proof)
    if result['status']=='unavailable':pytest.skip(result['reason'])
    assert result['status']=='verified',result
    assert result['events'] and all(event['goals'] for event in result['events'])
    task=LeanProofTask.from_template(actual,language='en');task.solve()
    assert task.get_result()['proof_validation']=='verified'
    assert task.algorithm_trace==result['events']


def test_wrong_and_admitted_proofs_are_rejected():
    statement='theorem wrong : False := by'
    for program in ('trivial','sorry','admit'):
        result=check_proof(statement,program)
        if result['status']=='unavailable':pytest.skip(result['reason'])
        assert result['status']=='rejected'
