"""Coordinate and complex-number calculations with explicit component arithmetic."""
from fractions import Fraction as F
from math import sqrt,acos,atan2,pi,cos,sin
import sympy as sp
from . import texts


def dot(a,b,steps,label='a·b'):
    total=0
    for i,(x,y) in enumerate(zip(a,b),1):total+=x*y;steps.append(f'{label}, i={i}: ({x})×({y})={x*y}; Σ={total}')
    return total


def cross(a,b,steps):
    result=[]
    for i,j,k in ((0,1,2),(1,2,0),(2,0,1)):
        value=a[j]*b[k]-a[k]*b[j];result.append(value);steps.append(f'(a×b){i+1}=({a[j]})×({b[k]})−({a[k]})×({b[j]})={value}')
    return result


def vector(t):
    a,b,c=t.vector_a,t.vector_b,t.vector_c;kind=t.task_type;steps=[]
    if kind=='cross_product':cross(a,b,steps)
    elif kind in ('triple_scalar','parallelpiped_volume'):
        bc=cross(b,c,steps);value=dot(a,bc,steps,'a·(b×c)')
        if kind=='parallelpiped_volume':steps.append(f'V=|{value}|={abs(value)}')
    elif kind=='plane_equation':
        ab=[y-x for x,y in zip(a,b)];ac=[y-x for x,y in zip(a,c)];steps.extend([f'AB={list(b)}−{list(a)}={ab}',f'AC={list(c)}−{list(a)}={ac}']);normal=cross(ab,ac,steps);d=-dot(normal,a,steps,'n·A');steps.append(f'n={normal}; D={d}; ({normal[0]})x+({normal[1]})y+({normal[2]})z+({d})=0')
    elif kind=='distance_point_plane':
        aa,bb,cc,d=t.plane_coeffs;value=dot((aa,bb,cc),t.point,steps,'n·P')+d;norm=dot((aa,bb,cc),(aa,bb,cc),steps,'‖n‖²');steps.extend([f'|n·P+D|=|{value}|={abs(value)}',f'd={abs(value)}/√({norm})={abs(value)/sqrt(norm):.12g}'])
    else:
        ab=dot(a,b,steps);na=dot(a,a,steps,'‖a‖²');nb=dot(b,b,steps,'‖b‖²')
        if kind=='projection':steps.append(f'proj_b(a)=(a·b)/(b·b)b=({ab}/{nb})×{list(b)}={list(F(ab,nb)*x for x in b)}')
        else:
            cosine=ab/sqrt(na*nb);angle=acos(max(-1,min(1,cosine)));steps.extend([f'cosθ={ab}/√({na}×{nb})={cosine:.12g}',f'θ=arccos({cosine:.12g})={angle:.12g} rad={angle*180/pi:.12g}°'])
    return steps


def geometry(t):
    kind=t.task_type;steps=[]
    if kind in ('triangle_area_coords','cross_product'):
        if kind=='triangle_area_coords':
            points=[(t.x1,t.y1),(t.x2,t.y2),(t.x3,t.y3)];total=0
            for a,b in zip(points,points[1:]+points[:1]):value=a[0]*b[1]-b[0]*a[1];total+=value;steps.append(f'({a[0]})×({b[1]})−({b[0]})×({a[1]})={value}; Σ={total}')
            steps.append(f'S=|{total}|/2={F(abs(total),2)}')
        else:cross((t.ax,t.ay,t.az),(t.bx,t.by,t.bz),steps)
    elif kind=='triangle_area_sides':
        p=F(t.a+t.b+t.c,2);factors=[p,p-t.a,p-t.b,p-t.c];value=sp.prod(factors);steps.extend([f'p=({t.a}+{t.b}+{t.c})/2={p}',f'p−a={p-t.a}; p−b={p-t.b}; p−c={p-t.c}',f'S²='+'×'.join(f'({v})' for v in factors)+f'={value}',f'S=√({value})≈{sqrt(value):.12g}'])
    elif kind in ('distance_2d','distance_3d','midpoint','line_equation'):
        a=[t.x1,t.y1]+([t.z1] if kind=='distance_3d' else []);b=[t.x2,t.y2]+([t.z2] if kind=='distance_3d' else []);d=[y-x for x,y in zip(a,b)]
        for i,(x,y) in enumerate(zip(a,b),1):steps.append(f'Δ{i}=({y})−({x})={y-x}')
        if kind.startswith('distance'):squared=sum(v*v for v in d);steps.extend([f'd²='+'+'.join(f'({v})²' for v in d)+f'={squared}',f'd=√{squared}≈{sqrt(squared):.12g}'])
        elif kind=='midpoint':steps.append(f'M=({F(t.x1+t.x2,2)},{F(t.y1+t.y2,2)})')
        elif d[0]:k=F(d[1],d[0]);intercept=t.y1-k*t.x1;steps.extend([f'k=Δy/Δx={d[1]}/{d[0]}={k}',f'b=y₁−kx₁={t.y1}−({k})×({t.x1})={intercept}',f'y=({k})x+({intercept})'])
        else:steps.append(f'x={t.x1}')
    elif kind in ('angle_between_vectors','dot_product'):
        a=(t.ax,t.ay);b=(t.bx,t.by);value=dot(a,b,steps)
        if kind=='angle_between_vectors':aa=dot(a,a,steps,'‖a‖²');bb=dot(b,b,steps,'‖b‖²');cosine=value/sqrt(aa*bb);steps.extend([f'cosθ={value}/√({aa}×{bb})={cosine:.12g}',f'θ=arccos({cosine:.12g})≈{acos(max(-1,min(1,cosine)))*180/pi:.12g}°'])
    else:
        # Single-formula measurement tasks already contain their full substituted formula.
        answer = texts.common('answer_line', t.language, answer=t.final_answer)
        return list(t.solution_steps[:-1]) if t.solution_steps and t.solution_steps[-1] == answer else list(t.solution_steps)
    return steps


def complex_numbers(t):
    kind=t.task_type;steps=[]
    if kind=='arithmetic':
        a,b,c,d=t.a1,t.b1,t.a2,t.b2
        if t.op in ('+','-'):steps.extend([f'Re(z₁{t.op}z₂)=({a}){t.op}({c})={a+c if t.op=="+" else a-c}',f'Im(z₁{t.op}z₂)=({b}){t.op}({d})={b+d if t.op=="+" else b-d}'])
        elif t.op=='*':steps.extend([f'Re(z₁z₂)=ac−bd=({a})×({c})−({b})×({d})={a*c-b*d}',f'Im(z₁z₂)=ad+bc=({a})×({d})+({b})×({c})={a*d+b*c}'])
        else:
            denominator=c*c+d*d;real=a*c+b*d;imaginary=b*c-a*d;steps.extend([f'|z₂|²=({c})²+({d})²={denominator}',f'Re(z₁z̄₂)=ac+bd={real}; Im(z₁z̄₂)=bc−ad={imaginary}',f'z₁/z₂={F(real,denominator)}+({F(imaginary,denominator)})i'])
        return steps
    if kind=='equation':
        a,b=t.coef_a,t.coef_b;discriminant=a*a-4*b;steps.extend([f'z²+({a})z+({b})=0',f'D=({a})²−4×({b})={discriminant}',f'z₁,₂=(−({a})±√({discriminant}))/2']);return steps
    a,b=t.a,t.b;r=sqrt(a*a+b*b);angle=atan2(b,a);steps=[f'|z|²=({a})²+({b})²={a*a+b*b}',f'|z|=√({a*a+b*b})={r:.12g}']
    if kind=='conjugate':return [f'z=({a})+({b})i; z̄=({a})−({b})i',f'z z̄=({a})²+({b})²={a*a+b*b}']
    if kind in ('argument','polar_form','roots'):steps.append(f'φ=atan2({b},{a})={angle:.12g} rad; φ×180/π={angle*180/pi:.12g}°')
    if kind=='polar_form':steps.append(f'z={r:.12g}(cos({angle:.12g})+i sin({angle:.12g}))')
    elif kind=='power':
        value=complex(1)
        for k in range(1,t.n+1):old=value;value*=complex(a,b);steps.append(f'z^{k}=({old})×(({a})+({b})i)={value}')
    elif kind=='roots':
        radius=r**(1/t.n);steps.append(f'ρ=|z|^(1/{t.n})={radius:.12g}')
        for k in range(t.n):theta=(angle+2*pi*k)/t.n;steps.append(f'k={k}: θ=(φ+2πk)/n={theta:.12g}; w=ρ(cosθ+i sinθ)≈{radius*cos(theta):.12g}+({radius*sin(theta):.12g})i')
    return steps


def roots(t):
    radius=t.R**(1/t.n);steps=[f'z^{t.n}={t.R}; |z|={t.R}^(1/{t.n})≈{radius:.12g}']
    for k in range(t.n):angle=2*pi*k/t.n;steps.append(f'k={k}: θ=2π×{k}/{t.n}≈{angle:.12g}; zₖ≈{radius*cos(angle):.12g}+({radius*sin(angle):.12g})i')
    return steps


SOLVERS={'vector_3d':vector,'geometry':geometry,'complex_number':complex_numbers,'roots_of_unity':roots}
