"""Sample statistics with individual contributions and interpolation positions."""
from collections import Counter
from math import sqrt
from . import texts


def paired(xs,ys,steps):
    n=len(xs);mx=sum(xs)/n;my=sum(ys)/n;sxx=syy=sxy=0
    steps.extend([f'x̄=Σx/{n}={mx:.12g}',f'ȳ=Σy/{n}={my:.12g}'])
    for i,(x,y) in enumerate(zip(xs,ys),1):
        dx=x-mx;dy=y-my;sxx+=dx*dx;syy+=dy*dy;sxy+=dx*dy
        steps.append(f'i={i}: Δx={x}−({mx:.8g})={dx:.8g}; Δy={y}−({my:.8g})={dy:.8g}; ΔxΔy={dx*dy:.8g}; ΣΔx²={sxx:.8g}, ΣΔy²={syy:.8g}, ΣΔxΔy={sxy:.8g}')
    return mx,my,sxx,syy,sxy


def stats(t):
    kind=t.task_type;steps=[]
    if kind in ('correlation','linear_regression'):
        mx,my,sxx,syy,sxy=paired(t.x_data,t.y_data,steps)
        if kind=='correlation':steps.append(f'r=ΣΔxΔy/√(ΣΔx²ΣΔy²)={sxy:.12g}/√({sxx:.12g}×{syy:.12g})={sxy/sqrt(sxx*syy):.12g}')
        else:k=sxy/sxx;b=my-k*mx;steps.extend([f'k={sxy:.12g}/{sxx:.12g}={k:.12g}',f'b={my:.12g}−({k:.12g})×({mx:.12g})={b:.12g}'])
        return steps
    if kind=='z_score':return [f'z=(x−μ)/σ=({t.x_value}−({t.mean_given}))/({t.std_given})={(t.x_value-t.mean_given)/t.std_given:.12g}']
    values=sorted(t.data);n=len(values)
    if kind in ('median','percentile','quartiles'):
        steps.append(f'x↑={values}; n={n}')
        probabilities=[50] if kind=='median' else [25,50,75] if kind=='quartiles' else [t.percentile]
        for p in probabilities:
            position=(n-1)*p/100;lo=int(position);hi=min(lo+1,n-1);weight=position-lo;value=values[lo]+weight*(values[hi]-values[lo])
            steps.append(f'p={p}%: h=(n−1)p/100={position}; i=⌊h⌋={lo}, w={weight}; Q=x[{lo}]+w(x[{hi}]−x[{lo}])={values[lo]}+{weight}×({values[hi]}−{values[lo]})={value:.12g}')
        return steps
    if kind=='mode':
        counts=Counter(values);total=0
        for x,count in sorted(counts.items()):total+=count;steps.append(f'x={x}: f={count}; Σf={total}')
        steps.append(f'max f={max(counts.values())}; mode='+str([x for x,c in counts.items() if c==max(counts.values())]));return steps
    total=0
    for i,value in enumerate(t.data,1):total+=value;steps.append(f'Σx[1:{i}]={total:.12g}')
    mean=total/n;steps.append(f'μ=Σx/n={total:.12g}/{n}={mean:.12g}')
    if kind in ('variance','std_deviation'):
        squared=0
        for i,value in enumerate(t.data,1):term=(value-mean)**2;squared+=term;steps.append(f'i={i}: ({value}−({mean:.12g}))²={term:.12g}; Σ={squared:.12g}')
        variance=squared/n;steps.append(f'σ²={squared:.12g}/{n}={variance:.12g}')
        if kind=='std_deviation':steps.append(f'σ=√({variance:.12g})={sqrt(variance):.12g}')
    return steps


def scatter(t):
    steps=[texts.t('scatter',t.language)];mx,my,sxx,syy,sxy=paired(t.xs,t.ys,steps)
    r=sxy/sqrt(sxx*syy) if sxx and syy else 0;steps.append(f'r={sxy:.8g}/√({sxx:.8g}×{syy:.8g})≈{r:.8g}');steps.append(str(t.final_answer));return steps


SOLVERS={'statistics':stats,'scatter_plot':scatter}
