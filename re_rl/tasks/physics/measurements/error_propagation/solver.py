"""First-order standard uncertainty: explicit Jacobian and covariance contraction."""
from fractions import Fraction
import sympy as sp
from re_rl.tasks.physics.conservation_models import number,QUANTITY,parse_quantity
from re_rl.tasks.math._verify_utils import extract_answer_text

FIELDS={'sum_difference':('A','dA','B','dB','rho','sign'),'product':('A','dA','B','dB','rho'),
        'power':('x','dx','n'),'formula':('x','dx')}


def inputs(task):return {key:getattr(task,key) for key in FIELDS[task.task_type]}


def calculate(kind,data,events):
    if kind not in FIELDS:raise ValueError('invalid_task_type')
    data={key:value if key=='sign' else number(value) for key,value in data.items()}
    if any(data[key]<0 for key in ('dA','dB','dx') if key in data):raise ValueError('negative_standard_uncertainty')
    if 'rho' in data and not -1<=data['rho']<=1:raise ValueError('invalid_correlation')
    if kind=='sum_difference' and data['sign'] not in ('+','-'):raise ValueError('invalid_sum_operation')
    if kind=='power' and (data['n'].denominator!=1 or not 1<=data['n']<=12):raise ValueError('invalid_integer_power')
    if kind=='formula' and data['x']<0:raise ValueError('negative_radius')
    q={key:sp.Rational(value.numerator,value.denominator) for key,value in data.items() if key!='sign'}
    if kind in ('sum_difference','product'):
        variables=sp.symbols('A B');values=[q['A'],q['B']];uncertainties=[q['dA'],q['dB']]
        expression=variables[0]*variables[1] if kind=='product' else variables[0]+(1 if data['sign']=='+' else -1)*variables[1]
        covariance=[[q['dA']**2,q['rho']*q['dA']*q['dB']],[q['rho']*q['dA']*q['dB'],q['dB']**2]]
    else:
        variables=(sp.Symbol('x'),);values=[q['x']];uncertainties=[q['dx']]
        expression=variables[0]**int(data['n']) if kind=='power' else sp.pi*variables[0]**2
        covariance=[[q['dx']**2]]
    substitutions=dict(zip(variables,values));nominal=expression.subs(substitutions);jacobian=[]
    unit='m^2' if kind=='formula' else '1'
    events.append(dict(operation='unc_model',expression=str(expression),values={str(k):str(v) for k,v in substitutions.items()},covariance=[[str(v) for v in row] for row in covariance],unit=unit,approximation='first_order_standard_uncertainty'))
    for var in variables:
        derivative=sp.diff(expression,var);value=derivative.subs(substitutions);jacobian.append(value)
        events.append(dict(operation='unc_derivative',variable=str(var),expression=str(expression),derivative=str(derivative),value=str(value)))
    variance=sp.Integer(0)
    for i in range(len(variables)):
        for j in range(len(variables)):
            term=jacobian[i]*covariance[i][j]*jacobian[j];variance+=term
            events.append(dict(operation='unc_term',i=i,j=j,left=str(jacobian[i]),covariance=str(covariance[i][j]),right=str(jacobian[j]),term=str(term),running_variance=str(variance)))
    variance=sp.simplify(variance)
    if variance<0:raise RuntimeError('negative_propagated_variance')
    outputs={'nominal':nominal,'u':sp.sqrt(variance)}
    if kind=='product' and nominal!=0:outputs['relative']=sp.sqrt(variance)/abs(nominal)
    events.append(dict(operation='unc_result',nominal=str(nominal),variance=str(variance),uncertainty=str(outputs['u']),relative=str(outputs.get('relative','undefined')),unit=unit))
    return outputs


def prepare_task(task,events):
    data=inputs(task);outputs=calculate(task.task_type,data,events)
    task.final_answer='; '.join(key+'='+str(sp.N(value,12)) for key,value in outputs.items())
    return dict(model=task.task_type,approximation='first_order_standard_uncertainty',**{k:v if k=='sign' else str(number(v)) for k,v in data.items()})


def verify_task(task,prediction):
    outputs=calculate(task.task_type,inputs(task),[]);parts=extract_answer_text(prediction).split(';');seen=set()
    if len(parts)!=len(outputs):return 0.0
    for part in parts:
        key,sep,text=part.strip().partition('=');key=key.strip();match=QUANTITY.fullmatch(text.strip())
        if not sep or key in seen or key not in outputs or match is None or match.group(2).strip():return 0.0
        value=parse_quantity(text,'1');expected=Fraction(str(sp.N(outputs[key],40)))
        if value is None or abs(value-expected)>abs(expected)*Fraction(1,10**9):return 0.0
        seen.add(key)
    return float(seen==set(outputs))
