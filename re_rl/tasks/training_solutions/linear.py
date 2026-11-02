"""Matrix entries, elementary operations, projections and normal equations."""
from fractions import Fraction as F
import sympy as sp
from . import texts
from re_rl.tasks.math.linear_algebra.linear_execution import row_reduce


def rows(matrix):
    return [[F(str(v)) for v in row] for row in matrix.tolist()] if hasattr(matrix,'tolist') else [[F(str(v)) for v in row] for row in matrix]


def show(matrix):
    return '['+'; '.join('['+', '.join(map(str,row))+']' for row in matrix)+']'


def product(a,b,steps):
    result=[[F(0) for _ in b[0]] for _ in a]
    for i in range(len(a)):
        for j in range(len(b[0])):
            terms=[a[i][k]*b[k][j] for k in range(len(b))];value=sum(terms);result[i][j]=value
            steps.append(f'C[{i+1},{j+1}]='+' + '.join(f'({a[i][k]})×({b[k][j]})' for k in range(len(b)))+f'={value}')
    return result


def determinant(a,steps):
    a=[r[:] for r in a];value=F(1);sign=1;steps.append(f'A={show(a)}')
    for j in range(len(a)):
        pivot=next((i for i in range(j,len(a)) if a[i][j]),None)
        if pivot is None:steps.append(f'A[{j+1}:,{j+1}]=0 ⇒ det(A)=0');return F(0)
        if pivot!=j:a[j],a[pivot]=a[pivot],a[j];sign*=-1;steps.append(f'R{j+1}↔R{pivot+1}; σ={sign}')
        scale=a[j][j];value*=scale
        for i in range(j+1,len(a)):
            factor=a[i][j]/scale
            if factor:
                a[i]=[v-factor*w for v,w in zip(a[i],a[j])];steps.append(f'R{i+1}←R{i+1}−({factor})R{j+1}: {list(map(str,a[i]))}')
    value*=sign;steps.append(f'det(A)=({sign})×'+'×'.join(f'({a[i][i]})' for i in range(len(a)))+f'={value}');return value


def matrix(t):
    name=t.TASK_TYPE;kind=getattr(t,'task_type',getattr(t,'subtype',None));steps=[]
    if name=='gaussian_elimination':
        a=rows(t._A);b=list(t._b);augmented=[r+[F(str(v))] for r,v in zip(a,b)];steps.append(texts.t('gaussian',t.language));reduced,pivots=row_reduce(augmented,steps=steps);steps.append(show(reduced));return steps
    if name=='gram_schmidt':
        orthogonal=[];steps.append(texts.t('gram',t.language))
        for i,vector in enumerate(t._vectors,1):
            v=sp.Matrix(vector);u=v.copy();steps.append(f'v{i}={list(v)}')
            for j,previous in enumerate(orthogonal,1):
                numerator=(v.dot(previous));denominator=previous.dot(previous);coefficient=numerator/denominator;u-=coefficient*previous
                steps.append(f'⟨v{i},u{j}⟩={numerator}; ⟨u{j},u{j}⟩={denominator}; proj=({coefficient})×{list(previous)}; u{i}={list(u)}')
            orthogonal.append(u);steps.append(f'u{i}={list(u)}; ⟨u{i},u{i}⟩={u.dot(u)}')
        return steps
    if name=='matrix_multiplication':
        steps.append(texts.t('matrix_product',t.language));product(rows(t._A),rows(t._B),steps);return steps
    a=rows(t._matrix if name=='matrix_reasoning' else t.matrix_a if kind in ('multiplication','add') else t.matrix);steps.append(f'A={show(a)}')
    if kind=='determinant':determinant(a,steps)
    elif kind in ('inverse','rank'):
        steps.append(texts.t('inverse' if kind=='inverse' else 'rank',t.language));n=len(a)
        augmented=[row+[F(int(i==j)) for j in range(n)] for i,row in enumerate(a)] if kind=='inverse' else a
        reduced,pivots=row_reduce(augmented,steps=steps);steps.append(f'R={show(reduced)}; '+(f'A⁻¹={show([r[n:] for r in reduced])}' if kind=='inverse' else f'rank={len(pivots)}'))
    elif kind=='multiplication':
        b=rows(t.matrix_b);steps.append(f'B={show(b)}');product(a,b,steps)
    elif kind=='eigenvalues':
        x=sp.Symbol('λ');polynomial=sp.Matrix(a).charpoly(x).as_expr();steps.append(f'det(A−λI)={sp.expand((-1)**len(a)*polynomial)}=0')
        roots=sp.Poly(polynomial,x).all_roots();steps.extend(f'λ{i+1}={root}; λ{i+1}≈{sp.N(root,10)}' for i,root in enumerate(roots))
    elif kind=='trace':
        total=F(0)
        for i in range(min(len(a),len(a[0]))):total+=a[i][i];steps.append(f'tr[1:{i+1}] + a[{i+1},{i+1}] → {total}')
    elif kind=='transpose':
        for i,row in enumerate(a):
            for j,value in enumerate(row):steps.append(f'Aᵀ[{j+1},{i+1}]=A[{i+1},{j+1}]={value}')
    elif kind in ('add','scalar_mult'):
        other=rows(t.matrix_b) if kind=='add' else None
        factor=getattr(t,'scalar',None)
        for i,row in enumerate(a):
            for j,value in enumerate(row):
                if kind=='add':steps.append(f'C[{i+1},{j+1}]=({value})+({other[i][j]})={value+other[i][j]}')
                else:steps.append(f'C[{i+1},{j+1}]=({factor})×({value})={factor*value}')
    else:raise ValueError(('unsupported_matrix_reasoning',kind))
    return steps


SOLVERS={name:matrix for name in ('matrix','matrix_reasoning','matrix_multiplication','gram_schmidt','gaussian_elimination')}
