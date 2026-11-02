"""Non-executable typed encoding of symbolic inputs and arithmetic expression trees."""
from dataclasses import fields, is_dataclass
import math
from re_rl.tasks.recomputed_replay import encode as primitive_encode


def encode(value):
    import sympy as sp
    if type(value).__module__.startswith('numpy'):
        if hasattr(value, 'shape') and len(value.shape) > 0:
            return dict(kind='numeric_array', dtype=str(value.dtype), shape=list(value.shape), items=encode(value.tolist()))
        return encode(value.item())
    if type(value).__module__ == 'sympy.combinatorics.permutations':
        return dict(kind='permutation',images=list(value.array_form))
    if isinstance(value,sp.MatrixBase):
        return dict(kind='symbolic_matrix',rows=value.rows,cols=value.cols,items=[encode(v) for v in value])
    if isinstance(value,sp.Symbol):
        return dict(kind='symbol',name=str(value),assumptions=value.assumptions0)
    if isinstance(value,sp.Integer):return dict(kind='symbolic_integer',value=str(value))
    if isinstance(value,sp.Rational):return dict(kind='symbolic_rational',p=str(value.p),q=str(value.q))
    if isinstance(value,sp.Float):return dict(kind='symbolic_float',value=str(value),precision=value._prec)
    for name,constant in [('pi',sp.pi),('E',sp.E),('I',sp.I),('oo',sp.oo),('minus_oo',-sp.oo),('true',sp.true),('false',sp.false)]:
        if value is constant:return dict(kind='symbolic_constant',name=name)
    if isinstance(value,sp.Basic):
        return dict(kind='symbolic_expression',function=value.func.__name__,arguments=[encode(v) for v in value.args])
    if is_dataclass(value) and not isinstance(value,type):
        if type(value).__name__ not in ('ArithmeticConfig','NumberNode','BinaryOpNode','UnaryOpNode'):
            raise ValueError('unsupported_input_dataclass')
        return dict(kind='arithmetic_node',name=type(value).__name__,fields={f.name:encode(getattr(value,f.name)) for f in fields(value)})
    if isinstance(value,list):return [encode(v) for v in value]
    if isinstance(value,dict):return dict(kind='mapping',items=[[encode(k),encode(v)] for k,v in value.items()])
    if isinstance(value,(tuple,set,frozenset)):
        values=sorted(value,key=repr) if isinstance(value,(set,frozenset)) else value
        return dict(kind=type(value).__name__,items=[encode(v) for v in values])
    return primitive_encode(value)


def decode(payload):
    import sympy as sp
    from fractions import Fraction
    from re_rl.tasks.math.applied.arithmetic.task import ArithmeticConfig, NumberNode, BinaryOpNode, UnaryOpNode
    constructors={name:getattr(sp,name) for name in ('Add','Mul','Pow','sin','cos','tan','asin','acos','atan','exp','log','Abs','And','Or','Not','Implies','Equivalent','Equality','Unequality','StrictLessThan','LessThan','StrictGreaterThan','GreaterThan','Tuple')}
    constants=dict(pi=sp.pi,E=sp.E,I=sp.I,oo=sp.oo,minus_oo=-sp.oo,true=sp.true,false=sp.false)
    nodes={cls.__name__:cls for cls in (ArithmeticConfig,NumberNode,BinaryOpNode,UnaryOpNode)}
    budget=[100000]

    def visit(value,depth=0):
        budget[0]-=1
        if budget[0]<0 or depth>64:raise ValueError('input_size_exceeded')
        if value is None or type(value) in (str,bool,int):return value
        if type(value) is float:
            if not math.isfinite(value):raise ValueError('nonfinite_input')
            return value
        if isinstance(value,list):return [visit(v,depth+1) for v in value]
        if not isinstance(value,dict):raise ValueError('invalid_input')
        kind=value.get('kind')
        if kind=='permutation':
            from sympy.combinatorics import Permutation
            images=value.get('images')
            if not isinstance(images,list) or len(images)>1000 or any(type(v) is not int for v in images) or sorted(images)!=list(range(len(images))):
                raise ValueError('invalid_permutation')
            return Permutation(images)
        if kind=='numeric_array':
            import numpy as np
            dtype=value.get('dtype')
            shape=value.get('shape')
            if dtype not in ('int32','int64','float32','float64','object') or not isinstance(shape,list) or len(shape)>4 or any(type(v) is not int or v<0 for v in shape) or math.prod(shape)>10000:
                raise ValueError('invalid_numeric_array')
            array=np.asarray(visit(value.get('items'),depth+1),dtype=dtype)
            if list(array.shape)!=shape:raise ValueError('array_shape_mismatch')
            return array
        if kind=='symbol':
            name=value.get('name');assumptions=value.get('assumptions')
            if not isinstance(name,str) or len(name)>128 or not isinstance(assumptions,dict) or len(assumptions)>64:
                raise ValueError('invalid_symbol')
            if any(type(v) is not bool for v in assumptions.values()):raise ValueError('invalid_assumptions')
            return sp.Symbol(name,**assumptions)
        if kind in ('symbolic_integer','symbolic_rational','symbolic_float'):
            keys=('p','q') if kind=='symbolic_rational' else ('value',)
            if any(not isinstance(value.get(k),str) or len(value[k])>4096 for k in keys):raise ValueError('invalid_symbolic_number')
            if kind=='symbolic_integer':return sp.Integer(int(value['value']))
            if kind=='symbolic_rational':return sp.Rational(int(value['p']),int(value['q']))
            precision=value.get('precision')
            if type(precision) is not int or not 1<=precision<=4096:raise ValueError('invalid_precision')
            return sp.Float(value['value'],precision=precision)
        if kind=='symbolic_constant':return constants[value['name']]
        if kind=='symbolic_expression':
            function=value.get('function');arguments=value.get('arguments')
            if function not in constructors or not isinstance(arguments,list):raise ValueError('unsupported_symbolic_function')
            decoded=[visit(v,depth+1) for v in arguments]
            if function == 'Pow' and len(decoded) == 2 and decoded[1].is_Integer and abs(decoded[1]) > 10000:
                raise ValueError('power_out_of_range')
            return constructors[function](*decoded)
        if kind=='symbolic_matrix':
            rows,cols=value.get('rows'),value.get('cols')
            if type(rows) is not int or type(cols) is not int or min(rows,cols)<0 or rows*cols>10000:raise ValueError('invalid_matrix_size')
            if not isinstance(value.get('items'),list) or len(value['items'])!=rows*cols:raise ValueError('invalid_matrix_items')
            return sp.Matrix(rows,cols,[visit(v,depth+1) for v in value['items']])
        if kind=='arithmetic_node':
            cls=nodes.get(value.get('name'));items=value.get('fields')
            if cls is None or not isinstance(items,dict) or set(items)!={f.name for f in fields(cls)}:raise ValueError('invalid_arithmetic_node')
            return cls(**{key:visit(v,depth+1) for key,v in items.items()})
        if kind=='mapping':return {visit(k,depth+1):visit(v,depth+1) for k,v in value['items']}
        if kind in ('tuple','set','frozenset'):
            constructor={'tuple':tuple,'set':set,'frozenset':frozenset}[kind]
            return constructor(visit(v,depth+1) for v in value['items'])
        if kind=='fraction':
            if any(not isinstance(value.get(k),str) or len(value[k])>4096 for k in ('numerator','denominator')):raise ValueError('invalid_fraction')
            return Fraction(int(value['numerator']),int(value['denominator']))
        if kind=='complex':return complex(visit(value['real'],depth+1),visit(value['imag'],depth+1))
        raise ValueError('unsupported_input_kind')
    return visit(payload)
