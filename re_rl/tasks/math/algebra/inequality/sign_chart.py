"""Exact sign charts, including zero roots, repeated roots and excluded poles."""
import sympy as sp


def real_roots(a,b,c):
    a,b,c=map(sp.Rational,(a,b,c))
    if a==0:return [] if b==0 else [-c/b]
    discriminant=b*b-4*a*c
    if discriminant<0:return []
    root=sp.sqrt(discriminant)
    return sorted(set([(-b-root)/(2*a),(-b+root)/(2*a)]),key=lambda v:float(v))


def sign_chart(numerator,denominator,relation,absolute=None,steps=None):
    if relation not in ('<','>','≤','≥','<=','>='):raise ValueError('unknown_relation')
    a,b,c=map(sp.Rational,numerator)
    d,e=map(sp.Rational,denominator)
    critical=real_roots(a,b,c)+real_roots(0,d,e)
    if absolute is not None:
        absolute=sp.Rational(absolute)
        critical+=real_roots(a,b,c-absolute)+real_roots(a,b,c+absolute)
    points=sorted(set(critical),key=lambda v:float(v))
    if steps is not None: steps.append(f'({a}x² + {b}x + {c}) / ({d}x + {e}); x ∈ {points}')
    bounds=[-sp.oo]+points+[sp.oo]
    solution=sp.S.EmptySet

    def holds(point):
        divisor=d*point+e
        if divisor==0:return False
        value=(a*point*point+b*point+c)/divisor
        if absolute is not None:value=abs(value)-absolute
        sign=sp.sign(value)
        if relation=='<':return sign<0
        if relation=='>':return sign>0
        if relation in ('≤','<='):return sign<=0
        return sign>=0

    for left,right in zip(bounds,bounds[1:]):
        sample=sp.Integer(0) if left==-sp.oo and right==sp.oo else right-1 if left==-sp.oo else left+1 if right==sp.oo else (left+right)/2
        accepted=holds(sample)
        if steps is not None: steps.append(f'x ∈ ({left}, {right}), x = {sample}: ' + ('✓' if accepted else '✗'))
        if accepted:solution=solution.union(sp.Interval.open(left,right))
    for point in points:
        accepted=holds(point)
        if steps is not None: steps.append(f'x = {point}: ' + ('✓' if accepted else '✗'))
        if accepted:solution=solution.union(sp.FiniteSet(point))
    return solution


def format_set(value):
    if value==sp.S.EmptySet:return '∅'
    if value==sp.S.Reals:return 'ℝ'
    if isinstance(value,sp.Union):return ' ∪ '.join(format_set(v) for v in value.args)
    if isinstance(value,sp.FiniteSet):return '{'+', '.join(str(v) for v in sorted(value,key=lambda v:float(v)))+'}'
    if isinstance(value,sp.Interval):
        left='-∞' if value.start==-sp.oo else str(value.start)
        right='+∞' if value.end==sp.oo else str(value.end)
        return ('(' if value.left_open else '[')+left+', '+right+(')' if value.right_open else ']')
    return str(value)
