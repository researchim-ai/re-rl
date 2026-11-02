"""Certified critical-root isolation and exact vertex enumeration in any dimension."""
from fractions import Fraction as F
from itertools import combinations
import sympy as sp
from re_rl.tasks.math.linear_algebra.linear_execution import row_reduce


def critical_points(coefficients):
    x=sp.Symbol('x')
    polynomial=sp.Poly.from_list([sp.Rational(str(c)) for c in coefficients],x)
    derivative=polynomial.diff()
    if derivative.is_zero:return []
    intervals=derivative.intervals(eps=sp.Rational(1,10**12))
    points=[]
    for index,((lo,hi),multiplicity) in enumerate(intervals):
        left=lo-1 if index==0 else (intervals[index-1][0][1]+lo)/2
        right=hi+1 if index+1==len(intervals) else (hi+intervals[index+1][0][0])/2
        before=sp.sign(derivative.eval(left))
        after=sp.sign(derivative.eval(right))
        kind='minimum' if before<0<after else 'maximum' if before>0>after else 'stationary'
        point=(lo+hi)/2
        value=polynomial.eval(point)
        points.append(dict(x=float(point),value=float(value),interval=[str(lo),str(hi)],multiplicity=multiplicity,kind=kind))
    return points


def linear_vertices(objective,constraints):
    n=len(objective)
    if not n or any(len(row)!=n for row,rhs in constraints):raise ValueError('incompatible_lp_dimensions')
    rows=[([F(str(v)) for v in row],F(str(rhs))) for row,rhs in constraints]
    simple=all(rhs>=0 and all(v>=0 for v in row) for row,rhs in rows) and all(any(row[j]>0 for row,rhs in rows) for j in range(n))
    if not simple:
        from scipy.optimize import linprog
        phase=linprog([-float(v) for v in objective],A_ub=[row for row,rhs in rows] or None,
                      b_ub=[rhs for row,rhs in rows] or None,bounds=[(0,None)]*n,method='highs')
        if phase.status==2:return 'infeasible',[]
        if phase.status==3:return 'unbounded',[]
        if not phase.success:raise ValueError('lp_solver_failed')
    boundaries=rows+[([-int(i==j) for j in range(n)],F(0)) for i in range(n)]
    vertices=[]
    seen=set()
    for active in combinations(range(len(boundaries)),n):
        equations=[list(boundaries[i][0])+[boundaries[i][1]] for i in active]
        reduced,pivots=row_reduce(equations)
        if pivots[:n]!=list(range(n)):continue
        point=tuple(row[-1] for row in reduced)
        if point in seen:continue
        seen.add(point)
        if any(value<0 for value in point):continue
        feasible=True
        for coefficients,rhs in rows:
            value=sum(a*x for a,x in zip(coefficients,point))
            if value>rhs:
                feasible=False
                break
        if feasible:
            value=sum(F(str(c))*x for c,x in zip(objective,point))
            vertices.append((point,value))
    if not vertices:raise ValueError('no_feasible_vertex')
    return 'optimal',vertices
