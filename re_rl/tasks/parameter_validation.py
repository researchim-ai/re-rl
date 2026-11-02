"""Small explicit validators for generator dimensions and finite sampling ranges."""
from numbers import Integral


def integer(value,minimum=1):
    if isinstance(value,bool) or not isinstance(value,Integral) or value<minimum:
        raise ValueError('integer_parameter_out_of_range')
    return int(value)
