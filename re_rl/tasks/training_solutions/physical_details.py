"""Force thresholds, weighted coordinates and thermodynamic unit conversions."""
from math import sin,cos,radians,degrees,atan,sqrt,log
from . import texts


def incline(t):
    if t.task_type=='min_angle':return ['mg sin α=μmg cos α ⇒ tan α=μ',f'α_min=arctan({t.mu})={degrees(atan(t.mu)):.12g}°']
    s,c=sin(radians(t.angle)),cos(radians(t.angle));net=s-t.mu*c;a=t.g*net
    steps=[f'sin({t.angle}°)={s:.12g}; cos({t.angle}°)={c:.12g}',f'sin α−μcos α={s:.12g}−{t.mu}×{c:.12g}={net:.12g}',f'a=g(sin α−μcos α)={t.g}×({net:.12g})={a:.12g} m/s²']
    if t.task_type=='acceleration':return steps
    if a<=0:return steps+[texts.t('incline_no_motion',t.language)]
    return steps+[f'v₀=0; v²=2aL=2×{a:.12g}×{t.length}={2*a*t.length:.12g}',f'v=√({2*a*t.length:.12g})={sqrt(2*a*t.length):.12g} m/s']


def center(t):
    mass=wx=wy=0;steps=['x_c=Σmᵢxᵢ/Σmᵢ; y_c=Σmᵢyᵢ/Σmᵢ']
    for i,(m,(x,y)) in enumerate(zip(t.masses,t.positions),1):
        mass+=m;wx+=m*x;wy+=m*y
        steps.append(f'i={i}: mᵢxᵢ={m}×({x})={m*x:.12g}; mᵢyᵢ={m}×({y})={m*y:.12g}; Σm={mass:.12g}; Σmx={wx:.12g}; Σmy={wy:.12g}')
    return steps+[f'x_c=({wx:.12g})/({mass:.12g})={wx/mass:.12g} m',f'y_c=({wy:.12g})/({mass:.12g})={wy/mass:.12g} m']


def entropy(t):
    if t.task_type=='heat_transfer':return ['ΔS=Q/T',f'ΔS={t.Q}/{t.T}={t.Q/t.T:.12g} J/K']
    if t.task_type=='isothermal':return ['ΔS=nR ln(V₂/V₁)',f'ln({t.ratio})={log(t.ratio):.12g}',f'ΔS={t.n}×{t.R}×{log(t.ratio):.12g}={t.n*t.R*log(t.ratio):.12g} J/K']
    a,b=t.T1+273.15,t.T2+273.15;c=4186;tf=(t.m1*a+t.m2*b)/(t.m1+t.m2);d1=t.m1*c*log(tf/a);d2=t.m2*c*log(tf/b)
    return [texts.t('mixing_balance',t.language),f'T₁={t.T1}+273.15={a} K; T₂={t.T2}+273.15={b} K',f'T_f=({t.m1}×{a}+{t.m2}×{b})/({t.m1}+{t.m2})={tf:.12g} K',f'ΔS₁={t.m1}×{c}×ln({tf:.12g}/{a})={d1:.12g} J/K',f'ΔS₂={t.m2}×{c}×ln({tf:.12g}/{b})={d2:.12g} J/K',f'ΔS=({d1:.12g})+({d2:.12g})={d1+d2:.12g} J/K']


def phase(t):
    s=t.SUBSTANCES[t.substance];m=t.m
    if t.task_type in ('melting','vaporization'):
        latent=s['lambda' if t.task_type=='melting' else 'L'];q=m*latent*1000
        return [f'λ={latent} kJ/kg={latent*1000} J/kg',f'Q=mλ={m}×{latent*1000}={q:.12g} J',f'Q={q:.12g}/1000={q/1000:.12g} kJ']
    a=m*s['c_solid']*(-t.T1);b=m*s['lambda']*1000;c=m*s['c_liquid']*t.T2
    return [f'λ={s["lambda"]} kJ/kg={s["lambda"]*1000} J/kg',f'Q₁=mc_s(0−T₁)={m}×{s["c_solid"]}×(0−({t.T1}))={a:.12g} J',f'Q₂=mλ={m}×{s["lambda"]*1000}={b:.12g} J',f'Q₃=mc_l(T₂−0)={m}×{s["c_liquid"]}×{t.T2}={c:.12g} J',f'Q={a:.12g}+{b:.12g}+{c:.12g}={a+b+c:.12g} J={(a+b+c)/1000:.12g} kJ']


SOLVERS={'inclined_plane':incline,'center_of_mass':center,'entropy':entropy,'phase_transitions':phase}
