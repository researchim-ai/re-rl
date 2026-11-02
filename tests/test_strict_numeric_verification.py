"""Small scientific answers must not be accepted through a huge absolute tolerance."""
from fractions import Fraction
import pytest
from re_rl.tasks.ml._exact import parse_fraction, verify_fraction
from re_rl.tasks.physics._phys_utils import _close
from re_rl.tasks.generators import ALL_TASK_GENERATORS


@pytest.mark.parametrize('text',['999 1/2','1/2 999','0.4 0.5','1/0','nan','1e99999'])
def test_fraction_rejects_extra_and_invalid_values(text):
    assert parse_fraction(text) is None


def test_scientific_fractions_and_tiny_physics():
    assert parse_fraction('<answer>1e-12</answer>')==Fraction(1,10**12)
    assert parse_fraction('1 / 2')==Fraction(1,2)
    assert not _close(1e-10,1e-27)
    assert not _close(0,1e-27)
    assert _close(1.001e-27,1e-27)
    task=ALL_TASK_GENERATORS['radiation_pressure'](task_type='photon_momentum',language='en',difficulty=5)
    assert task.verify(task.final_answer)==1
    assert task.verify(task.final_answer+' 999')==0
    assert task.verify('999 '+task.final_answer)==0
    assert task.verify('0')==0
