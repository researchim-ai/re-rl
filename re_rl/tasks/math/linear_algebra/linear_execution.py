"""Exact row operations and multiplication, recorded by the caller's execution hook."""
from fractions import Fraction as F


def row_reduce(matrix, steps=None):
    rows=[[F(str(value)) for value in row] for row in matrix]
    if not rows or any(len(row)!=len(rows[0]) for row in rows):
        raise ValueError('invalid_matrix')
    if steps is not None: steps.append(str([[str(v) for v in row] for row in rows]))
    pivot_row=0
    pivots=[]
    for col in range(len(rows[0])):
        candidates=[i for i in range(pivot_row,len(rows)) if rows[i][col]]
        if not candidates:continue
        pivot=max(candidates,key=lambda i:abs(rows[i][col]))
        rows[pivot_row],rows[pivot]=rows[pivot],rows[pivot_row]
        if steps is not None and pivot != pivot_row: steps.append(f'R{pivot_row+1} ↔ R{pivot+1}')
        scale=rows[pivot_row][col]
        rows[pivot_row]=[v/scale for v in rows[pivot_row]]
        if steps is not None: steps.append(f'R{pivot_row+1} / ({scale}) → {[str(v) for v in rows[pivot_row]]}')
        for i in range(len(rows)):
            if i==pivot_row:continue
            scale=rows[i][col]
            for j in range(len(rows[0])):
                rows[i][j]-=scale*rows[pivot_row][j]
            if steps is not None and scale: steps.append(f'R{i+1} − ({scale})R{pivot_row+1} → {[str(v) for v in rows[i]]}')
        pivots.append(col)
        pivot_row+=1
        if pivot_row==len(rows):break
    return rows,pivots


def determinant(matrix):
    rows=[[F(str(value)) for value in row] for row in matrix]
    n=len(rows)
    if any(len(row)!=n for row in rows):raise ValueError('square_matrix_required')
    value=F(1)
    for col in range(n):
        candidates=[i for i in range(col,n) if rows[i][col]]
        if not candidates:return F(0)
        pivot=max(candidates,key=lambda i:abs(rows[i][col]))
        if pivot!=col:
            rows[col],rows[pivot]=rows[pivot],rows[col]
            value=-value
        scale=rows[col][col]
        value*=scale
        for i in range(col+1,n):
            factor=rows[i][col]/scale
            for j in range(col,n):rows[i][j]-=factor*rows[col][j]
    return value


def inverse(matrix):
    n=len(matrix)
    if any(len(row)!=n for row in matrix):raise ValueError('square_matrix_required')
    augmented=[list(row)+[int(i==j) for j in range(n)] for i,row in enumerate(matrix)]
    reduced,pivots=row_reduce(augmented)
    if pivots[:n]!=list(range(n)):raise ValueError('singular_matrix')
    return [row[n:] for row in reduced]


def multiply(left,right):
    if not left or not right or len(left[0])!=len(right):raise ValueError('incompatible_matrices')
    result=[]
    for row in left:
        output=[]
        for col in range(len(right[0])):
            value=0
            for k in range(len(right)):value+=row[k]*right[k][col]
            output.append(value)
        result.append(output)
    return result
