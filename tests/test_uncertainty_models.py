"""Independent finite-difference/linear covariance checks and contract edge cases."""
from fractions import Fraction as F
import math
import random
import numpy as np
import pytest
def approx_derivative(function,point,method=None):
    h=.001;derivatives=[]
    for i in range(len(point)):
        delta=np.zeros_like(point);delta[i]=h
        derivatives.append((-function(point+2*delta)+8*function(point+delta)-8*function(point-delta)+function(point-2*delta))/(12*h))
    return np.array(derivatives)
from re_rl.tasks.physics.measurements.error_propagation.solver import calculate
from re_rl.tasks.physics.measurements.error_propagation.task import ErrorPropagationTask
from re_rl.tasks.physics.generators import generate_random_error_propagation_task


def test_covariance_contraction_against_independent_numerical_jacobians():
    rng=np.random.default_rng(51)
    for _ in range(25):
        a,b=rng.uniform(-10,10,2);ua,ub=rng.uniform(.001,.1,2);rho=float(rng.uniform(-1,1))
        cov=np.array([[ua*ua,rho*ua*ub],[rho*ua*ub,ub*ub]])
        for kind,func in [('sum_difference',lambda z:z[0]-z[1]),('product',lambda z:z[0]*z[1])]:
            data=dict(A=float(a),B=float(b),dA=float(ua),dB=float(ub),rho=rho)
            if kind=='sum_difference':data['sign']='-'
            out=calculate(kind,data,[]);jac=approx_derivative(func,np.array([a,b]),method='3-point').ravel()
            assert float(out['nominal'])==pytest.approx(func([a,b]),rel=1e-12)
            assert float(out['u'])==pytest.approx(math.sqrt(jac@cov@jac.T),rel=1e-8)
        x=float(rng.uniform(-5,5));dx=.001
        for kind,n,func in [('power',4,lambda z:z[0]**4),('formula',None,lambda z:math.pi*z[0]**2)]:
            z=abs(x) if kind=='formula' else x
            data=dict(x=z,dx=dx)
            if n:data['n']=n
            out=calculate(kind,data,[]);jac=float(approx_derivative(func,np.array([z]),method='3-point').item())
            assert float(out['u'])==pytest.approx(abs(jac)*dx,rel=1e-7)


def test_correlations_zero_means_and_first_order_limitation():
    common=dict(A=2,B=2,dA=1,dB=1)
    assert calculate('sum_difference',dict(**common,rho=1,sign='-'),[])['u']==0
    assert calculate('sum_difference',dict(**common,rho=-1,sign='+'),[])['u']==0
    assert calculate('sum_difference',dict(**common,rho=1,sign='+'),[])['u']==2
    out=calculate('product',dict(A=0,B=3,dA=2,dB=1,rho=0),[])
    assert out['nominal']==0 and out['u']==6 and 'relative' not in out
    # The algorithm explicitly returns linearized uncertainty, not the true
    # nonlinear variance (e.g. a centered Gaussian square has variance 2σ^4).
    assert calculate('power',dict(x=0,dx=1,n=2),[])['u']==0
    task=ErrorPropagationTask(task_type='power',x=0,dx=1,n=2,language='en')
    assert 'first-order' in task.description and 'not the exact variance' in task.description
    task.solve();assert task.verify('nominal=0; u=0')==1
    assert task.verify('nominal=0; u=1e-100')==0


def test_actual_covariance_terms_and_derivative_trace_are_replayable():
    events=[];out=calculate('product',dict(A=-2,B=3,dA=F(1,10),dB=F(1,5),rho=F(-1,2)),events)
    model=events[0];assert model['covariance']==[['1/100','-1/100'],['-1/100','1/25']]
    total=F(0)
    for e in events:
        if e['operation']=='unc_term':
            term=F(e['left'])*F(e['covariance'])*F(e['right']);total+=term
            assert term==F(e['term']) and total==F(e['running_variance'])
    assert float(out['u'])**2==pytest.approx(float(total))
    task=generate_random_error_propagation_task(task_type='product',A=2,B=3,dA=.1,dB=.2,rho=0,reasoning_mode=True,output_format='latex')
    task.final_answer='stale';task.solve()
    assert task.reasoning_mode and task.verify(task.final_answer)==1
    assert 'relative=' in task.final_answer
    assert task.verify('nominal=6; u=0.5')==0
    assert task.computation_inputs['A']=='2'


@pytest.mark.parametrize('kwargs',[
 dict(task_type='invalid'),dict(task_type='product',rho=2),dict(task_type='product',rho=True),
 dict(task_type='formula',x=-1),dict(task_type='power',n=0),dict(task_type='power',n=2.5),
 dict(task_type='power',n=13),dict(task_type='power',dx=-1),dict(task_type='product',A=float('inf')),
 dict(task_type='sum_difference',sign='x')])
def test_invalid_parameters(kwargs):
    with pytest.raises(ValueError):ErrorPropagationTask(**kwargs)
