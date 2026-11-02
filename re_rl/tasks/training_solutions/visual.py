"""Explain visible measurements and their combinations, without hidden image labels."""
from collections import Counter
from fractions import Fraction as F
from math import sqrt
import sympy as sp
from . import texts


def charts(t):
    name=t.TASK_TYPE;kind=t.task_type;steps=[]
    if name in ('bar_chart_read','pie_chart_read'):
        steps=[texts.t('read_chart',t.language)];total=0;low=high=None
        for label,value in zip(t.labels,t.values):
            total+=value;low=value if low is None else min(low,value);high=value if high is None else max(high,value)
            steps.append(f'{label}: {value}; Σ={total}; min={low}; max={high}')
        if kind=='difference':steps.append(f'max−min={high}−{low}={high-low}')
        elif kind in ('max_category','largest','min_category','smallest'):
            target=high if kind in ('max_category','largest') else low;steps.append(f'{{c: v(c)={target}}}='+str([label for label,v in zip(t.labels,t.values) if v==target]))
        return steps
    if name=='line_plot_read':
        for i,(x,y) in enumerate(zip(t.xs,t.ys)):steps.append(f'P{i}=({x},{y})')
        if kind=='num_increases':
            count=0
            for i in range(1,len(t.ys)):
                count+=t.ys[i]>t.ys[i-1];steps.append(f'{t.ys[i-1]}→{t.ys[i]}: Δ={t.ys[i]-t.ys[i-1]}; N(Δ>0)={count}')
        elif kind=='max_x':steps.append(f'max y={max(t.ys)}; x='+str([x for x,y in zip(t.xs,t.ys) if y==max(t.ys)]))
        else:steps.append(f'x={t.k} ⇒ y={t.ys[t.k]}')
        return steps
    if name in ('area_read','kinematics_graph'):
        xs,ys=(t.ts,t.vs) if name=='kinematics_graph' else (t.xs,t.ys if kind=='under_curve' else [a-b for a,b in zip(t.top,t.bottom)])
        steps=[texts.t('trapezoids',t.language)];total=F(0)
        if name=='area_read' and kind=='between_curves':steps.append('Δy='+str([f'{a}−{b}={a-b}' for a,b in zip(t.top,t.bottom)]))
        for i in range(len(xs)-1):
            dx=xs[i+1]-xs[i];area=F(ys[i]+ys[i+1],2)*dx;total+=area;steps.append(f'[{xs[i]},{xs[i+1]}]: S=({ys[i]}+{ys[i+1]})×{dx}/2={area}; ΣS={total}')
        return steps
    if name=='stats_histogram':
        values=[];n=0;steps=[texts.t('histogram_data',t.language)]
        for x,count in zip(t.values,t.counts):
            start=n+1;n+=count;values.extend([x]*count);steps.append(f'x={x}, f={count}; N={n}'+(f'; #{start}…#{n} → {x}' if count else ''))
        if kind=='mode':steps.append(f'max f={max(t.counts)}; x='+str([x for x,f in zip(t.values,t.counts) if f==max(t.counts)]))
        elif kind=='median':
            if n%2:steps.append(f'n={n}; median=x[{n//2+1}]={values[n//2]}')
            else:steps.append(f'n={n}; median=(x[{n//2}]+x[{n//2+1}])/2=({values[n//2-1]}+{values[n//2]})/2={F(values[n//2-1]+values[n//2],2)}')
        else:steps.append(f'max−min={max(values)}−{min(values)}={max(values)-min(values)}')
        return steps
    if name=='venn_diagram':
        steps=[f'A∖B={t.only_a}; |A∖B|={len(t.only_a)}',f'A∩B={t.both}; |A∩B|={len(t.both)}',f'B∖A={t.only_b}; |B∖A|={len(t.only_b)}']
        if kind=='union':steps.append(f'|A∪B|={len(t.only_a)}+{len(t.both)}+{len(t.only_b)}={len(t.only_a)+len(t.both)+len(t.only_b)}')
        elif kind=='sym_diff':steps.append(f'|A△B|={len(t.only_a)}+{len(t.only_b)}={len(t.only_a)+len(t.only_b)}')
        return steps
    raise ValueError(name)


def spatial(t):
    name=t.TASK_TYPE;steps=[]
    if name=='chessboard_count':
        steps=[texts.t('board_coords',t.language)];total=0
        for i,(r,c) in enumerate(sorted(t.pieces),1):
            dark=(r+c)%2==1;include=t.task_type=='total' or (dark if t.task_type=='on_dark' else not dark);total+=include
            steps.append(f'({r+1},{c+1}): '+texts.t('dark' if dark else 'light',t.language)+f'; +{int(include)}; Σ={total}')
        return steps
    if name=='grid_color_count':
        from re_rl.tasks.visual.grid_color.task import COLORS
        for color in (t.palette if t.task_type=='most_color' else [t.target]):
            total=0;label=COLORS[color][t.language]
            for i,row in enumerate(t.grid,1):
                positions=[j+1 for j,v in enumerate(row) if v==color];total+=len(positions);steps.append(texts.t('row_color',t.language,row=i,color=label,columns=positions,count=len(positions),total=total))
        return steps
    if name=='queens_check_image':
        steps=[texts.t('queens',t.language)]
        for i,a in enumerate(t.cols):
            for j in range(i+1,len(t.cols)):
                b=t.cols[j];dc=abs(a-b);dr=j-i;conflict=a==b or dc==dr;steps.append(f'Q{i+1}=({i+1},{a+1}), Q{j+1}=({j+1},{b+1}): |Δr|={dr}, |Δc|={dc}; '+('✗' if conflict else '✓'))
                if conflict:return steps
        return steps
    if name in ('shoelace_area','shoelace_image'):
        points=t._points;steps=[texts.t('shoelace',t.language)];total=0
        for i,(a,b) in enumerate(zip(points,points[1:]+points[:1]),1):
            value=a[0]*b[1]-b[0]*a[1];total+=value;steps.append(f'i={i}: ({a[0]})×({b[1]})−({b[0]})×({a[1]})={value}; Σ={total}')
        steps.append(f'S=|{total}|/2={F(abs(total),2)}');return steps
    if name=='function_plot_read':
        steps=[texts.t('plot_crossings',t.language)]
        if t.task_type=='y_intercept':return [texts.t('plot_y0',t.language,y=t.y0)]
        x=sp.Symbol('x');polynomial=sp.Poly.from_list(t.plot_coefficients,x);intersections=[]
        for (left,right),multiplicity in polynomial.intervals(eps=sp.Rational(1,10**8)):
            point=(left+right)/2
            if t.window[0]<=point<=t.window[1]:intersections.append(float(point));steps.append(f'(x,y)≈({float(point):.6g},0)')
        steps.append(texts.t('plot_root_count',t.language,count=len(intersections)));return steps
    if name=='projectile_graph':
        if t.task_type=='range':return [texts.t('projectile_range',t.language,r=t.R)]
        return [texts.t('projectile_height',t.language,x=t.R/2,y=t.H)]
    if name=='box_plot':
        steps=[texts.t('box',t.language,lo=t.lo,q1=t.q1,med=t.med,q3=t.q3,hi=t.hi)]
        if t.task_type=='iqr':steps.append(f'IQR=Q3−Q1={t.q3}−{t.q1}={t.q3-t.q1}')
        elif t.task_type=='range':steps.append(f'R=max−min={t.hi}−{t.lo}={t.hi-t.lo}')
        else:steps.append(f'median={t.med}')
        return steps
    if name=='number_line':
        return [texts.t('number_line',t.language,a=t.a)]+([] if t.task_type=='value' else [f'd=|({t.a})−({t.b})|={abs(t.a-t.b)}'])
    if name=='slope_read':
        steps=[f'P₀=(0,{t.b}), P₁=({t.x1},{t.m*t.x1+t.b})']
        if t.task_type=='slope':steps.append(f'k=Δy/Δx=({t.m*t.x1+t.b}−({t.b}))/({t.x1}−0)={t.m}')
        else:steps.append(f'x=0 ⇒ y={t.b}')
        return steps
    raise ValueError(name)


def hull(t):
    points=sorted(set(t.points));steps=[texts.t('hull',t.language),f'P={points}'];chains=[]
    def cross(a,b,c):return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
    for ordered in (points,list(reversed(points))):
        chain=[]
        for point in ordered:
            while len(chain)>=2:
                value=cross(chain[-2],chain[-1],point);steps.append(f'orient({chain[-2]},{chain[-1]},{point})={value}')
                if value>0:break
                removed=chain.pop();steps.append(texts.t('hull_remove',t.language,point=removed))
            chain.append(point);steps.append(f'H={chain}')
        chains.append(chain)
    boundary=chains[0][:-1]+chains[1][:-1] if len(points)>1 else points;steps.append(f'H={boundary}; |H|={len(boundary)}');return steps


SOLVERS={name:charts for name in ('bar_chart_read','pie_chart_read','line_plot_read','area_read','stats_histogram','venn_diagram','kinematics_graph')}
SOLVERS.update({name:spatial for name in ('chessboard_count','grid_color_count','queens_check_image','shoelace_area','shoelace_image','function_plot_read','projectile_graph','box_plot','number_line','slope_read')})
SOLVERS['convex_hull_image']=hull
