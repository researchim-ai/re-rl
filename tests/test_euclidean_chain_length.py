"""The terminal Euclidean quotient must exceed one for a multi-step chain."""
import math
import random
import pytest
from re_rl.tasks.math.discrete.extended_euclid.task import pair_with_steps, extended_euclid


def test_exact_division_count_and_independent_bezout_identity():
    for seed in range(100):
        for count in range(1,13):
            random.seed(seed);a,b=pair_with_steps(count,3,4)
            gcd,x,y,trace=extended_euclid(a,b)
            assert len(trace)==count
            assert gcd==math.gcd(a,b)==3
            assert a*x+b*y==gcd
            assert all(left==quotient*right+remainder and 0<=remainder<right for left,right,quotient,remainder in trace)


@pytest.mark.parametrize('args',[(0,1,2),(2,1,1),(3,0,3),(True,1,2)])
def test_invalid_counts(args):
    with pytest.raises(ValueError):pair_with_steps(*args)
