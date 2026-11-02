"""Polynomial area by exact real-root partition and termwise antiderivatives."""
from fractions import Fraction
import re
import sympy as sp
from re_rl.tasks.physics.conservation_models import number,QUANTITY,parse_quantity
from re_rl.tasks.math._verify_utils import extract_answer_text


def polynomial(value,x):
    if isinstance(value,(str,bool)) or not isinstance(value,(sp.Expr,int,Fraction)):raise ValueError('polynomial_expression_required')
    if isinstance(value,sp.Expr):
        if value.has(sp.Float):raise ValueError('exact_polynomial_coefficients_required')
        value=value.xreplace({symbol:x for symbol in value.free_symbols if symbol.name==x.name})
    try:p=sp.Poly(value,x,domain=sp.QQ)
    except (sp.PolynomialError,sp.CoercionFailed):raise ValueError('rational_polynomial_required') from None
    if p.degree()>8 or any(max(int(c.p).bit_length(),int(c.q).bit_length())>128 for c in p.all_coeffs()):raise ValueError('polynomial_size_out_of_range')
    return p


def calculate(task,events):
    x=task.x;f=polynomial(task._f,x);g=polynomial(task._g,x)
    left,right=map(number,(task.a,task.b))
    if any(max(v.numerator.bit_length(),v.denominator.bit_length())>512 for v in (left,right)):raise ValueError('interval_precision_out_of_range')
    a,b=sp.Rational(left.numerator,left.denominator),sp.Rational(right.numerator,right.denominator)
    if a>b:raise ValueError('reversed_interval')
    p=f-g
    events.append(dict(operation='poly_area_input',f=str(f.as_expr()),g=str(g.as_expr()),difference=str(p.as_expr()),lower=str(a),upper=str(b)))
    primitive=sp.Integer(0);terms=[]
    for (power,),coefficient in p.terms():
        term=coefficient*x**(power+1)/(power+1);primitive+=term;terms.append((power+1,coefficient/(power+1)))
        events.append(dict(operation='poly_area_primitive',coefficient=str(coefficient),power=power,term=str(term),running=str(primitive)))
    roots=sorted(set(r for r in p.real_roots() if a<r<b)) if not p.is_zero else []
    nodes=[a]+roots+[b]
    events.append(dict(operation='poly_area_partition',roots=[str(v) for v in roots],nodes=[str(v) for v in nodes]))
    def evaluate(point):
        result=sp.Integer(0)
        for power,coefficient in terms:
            contribution=coefficient*point**power;result+=contribution
            events.append(dict(operation='poly_area_evaluation',point=str(point),power=power,coefficient=str(coefficient),contribution=str(contribution),running=str(result)))
        return sp.expand(result)
    total=sp.Integer(0)
    for low,high in zip(nodes,nodes[1:]):
        first,last=evaluate(low),evaluate(high);signed=sp.expand(last-first)
        area=sp.Abs(signed,evaluate=False) if signed.has(sp.CRootOf) else sp.Abs(signed)
        total+=area
        events.append(dict(operation='poly_area_segment',lower=str(low),upper=str(high),F_lower=str(first),F_upper=str(last),signed=str(signed),area=str(area),running=str(total)))
    return total if total.has(sp.CRootOf) else sp.simplify(total)


def prepare_task(task,events):
    area=calculate(task,events);task._area=area
    exact=str(area) if area.is_Rational else None
    task.final_answer=exact if exact is not None and len(exact)<=200 else str(sp.N(area,12))
    return dict(f=str(task._f),g=str(task._g),a=str(number(task.a)),b=str(number(task.b)),model='piecewise_absolute_polynomial_integral')


def verify_task(task,prediction):
    reference=calculate(task,[]);text=extract_answer_text(prediction).strip().replace('−','-')
    if len(text)>256:return 0.0
    match=QUANTITY.fullmatch(text)
    if match is None or match.group(2).strip():return 0.0
    exponents=re.findall(r'[eE]([+-]?\d+)',text)
    if any(len(e.lstrip('+-'))>5 or abs(int(e))>10000 for e in exponents):return 0.0
    try:
        parts=re.split(r'\s*/\s*',match.group(1))
        actual=Fraction(parts[0]) if len(parts)==1 else Fraction(parts[0])/Fraction(parts[1])
    except (ValueError,ZeroDivisionError,OverflowError):return 0.0
    expected=Fraction(str(sp.N(reference,40)))
    return float(actual is not None and abs(actual-expected)<=abs(expected)*Fraction(1,10**9))
