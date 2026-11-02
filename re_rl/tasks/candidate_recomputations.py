"""Explicit recomputation recipes for cases that cannot be mechanically extracted.

These recipes consume question data rather than generation witnesses. Numerical
and domain validation is tracked separately from executable provenance coverage.
"""
from importlib import import_module
from fractions import Fraction
import math
import cmath


def recompute(task):
    name=task.TASK_TYPE;m=import_module(type(task).__module__)
    if name=='arrow_path':
        task.n=len(task.points)-1;task.turns=m.count_turns(task.points)
        task.answer=task.n if task.task_type=='steps' else task.turns
    elif name=='abacus_read':
        task.value=0;task.digit_sum=0
        for digit in task.digits:task.value=10*task.value+digit;task.digit_sum+=digit
        task.answer=task.value if task.task_type=='value' else task.digit_sum
    elif name=='block_tower':
        task.total=sum(task.heights);task.column=task.heights[task.k-1]
        task.answer=task.total if task.task_type=='total' else task.column
    elif name=='bounce_heights':
        height=task.start;task.heights=[]
        for _ in range(task.n):height//=2;task.heights.append(height)
        task.final=task.heights[-1];task.at_k=task.heights[task.k-1]
        task.answer=task.final if task.task_type=='final' else task.at_k
    elif name=='bound_scan':
        low,high,task.tight,task.history=m.scan_bounds(task.lo,task.hi,task.constraints)
        if low!=high:raise ValueError('nonunique_bound_solution')
        task.value=low;task.answer=low if task.task_type=='value' else task.tight
    elif name=='carry_add':
        left,right=task.a,task.b;carry=0;task.carries=0;task.columns=[];out=[]
        for _ in range(task.n):
            a,b=left%10,right%10;left//=10;right//=10
            total=a+b+carry;digit=total%10;nxt=total//10
            task.carries+=int(nxt!=0);task.columns.append(dict(a=a,b=b,carry_in=carry,total=total,digit=digit,carry_out=nxt));out.append(digit);carry=nxt
        if carry:out.append(carry)
        task.sum=m._to_int(out);task.answer=task.sum if task.task_type=='sum' else task.carries
    elif name=='cascade_tanks':
        left=task.pour;task.held=[]
        for cap in task.caps:take=min(cap,left);task.held.append(take);left-=take
        task.spilled=left;task.answer=left if task.task_type=='spilled' else task.held[task.k-1]
    elif name=='claim_count':
        task.consistent=m.consistent_counts(task.claims)
        if len(task.consistent)!=1:raise ValueError('nonunique_positive_knight_count')
        task.count=task.consistent[0];task.is_knight=int(task.claims[task.k-1]==task.count)
        task.answer=task.count if task.task_type=='count' else task.is_knight
    elif name=='clock_row':
        task.hour_sum=sum(h for h,_ in task.clocks);task.minute_sum=sum(v for _,v in task.clocks)
        task.answer=task.hour_sum if task.task_type=='hour_sum' else task.minute_sum
    elif name=='crew_work':
        task.rate=0
        for rate in task.rates:task.rate+=rate
        task.days=Fraction(task.job,task.rate);task.answer=task.days
    elif name=='curve_add':
        task.trace=m.curve_trace(task.coeff,task.shift,task.prime,task.px,task.py,task.n)
        task.abscissa=task.trace[-1][0];task.visits=task.trace[-1][2]
        task.answer=task.abscissa if task.task_type=='abscissa' else task.visits
    elif name=='cyclo_eval':
        task.trace=m.cyclo_trace(task.coeffs,task.point);task.value=task.trace[-1];task.degree=len(task.coeffs)-1
        task.answer=task.value if task.task_type=='value' else task.degree
    elif name=='difference_table':
        rows=[list(task.values)]
        while len(rows[-1])>1:rows.append([b-a for a,b in zip(rows[-1],rows[-1][1:])])
        task.delta=rows[-1][0];task.nxt=m.extend_table(task.values)
        task.answer=task.nxt if task.task_type=='next' else task.delta
    elif name=='digit_div':
        task.quotient,task.remainder,task.quot_digits=m.divide_digits(task.digits,task.divisor)
        task.answer=task.quotient if task.task_type=='quotient' else task.remainder
    elif name=='domino_image':
        task.break_at,task.matched=m.first_break(task.dominoes);task.pips=m.pip_sum(task.dominoes)
        task.answer=task.pips if task.task_type=='pips' else task.break_at
    elif name=='drop_cross':
        task.sums=m.running_sums(task.sizes);task.cross=m.first_cross(task.sums,task.threshold);task.excess=task.sums[-1]-task.threshold
        task.answer=task.cross if task.task_type=='cross' else task.excess
    elif name=='gear_train':
        task.speeds=[task.initial_rpm]
        for left,right in zip(task.teeth,task.teeth[1:]):task.speeds.append(Fraction(task.speeds[-1]*left,right))
        task.answer=task.speeds[-1]
    elif name=='genocchi_row':
        task.values,task.terms=m.bernoulli_trace(task.n);task.numer,task.denom=task.values[-1]
        task.factor=2*(1-2**task.n);task.value=task.factor*task.numer//task.denom
        task.answer=task.value if task.task_type=='value' else task.numer
    elif name=='gf2_solve':
        task.values=m.gf2_trace(task.equations);task.bit=task.values[task.k-1];task.weight=sum(task.values)
        task.answer=task.bit if task.task_type=='bit' else task.weight
    elif name=='hook_length':
        task.cells,task.dim=m.hook_trace(task.parts);task.hook=task.cells[task.k-1][2]
        task.answer=task.dim if task.task_type=='dim' else task.hook
    elif name=='infix_value':
        task.value,task.muls,task.trace=m.eval_infix(task.expr)
        task.answer=task.value if task.task_type=='value' else task.muls
    elif name=='knight_moves':
        task.path=m.knight_path(task.start,task.goal);task.answer=len(task.path)-1
    elif name=='lagrange_interpolation':
        task.answer=m.lagrange_at(task.xs,task.ys,task.xq);task.terms=task._terms()
    elif name=='laguerre_frac':
        task.trace=m.laguerre_trace(task.n,task.point);task.numer,task.denom=task.trace[-1]
        task.answer=task.numer if task.task_type=='numer' else task.denom
    elif name=='ledger_guard':
        balance=task.start;rejected=0;rows=[]
        for op in task.ops:
            sign,amount=op['sign'],op['amount'];reject=int(sign<0 and amount>balance)
            if not reject:balance+=sign*amount
            rejected+=reject;rows.append(dict(sign=sign,amount=amount,balance=balance,rejected=reject))
        task.ops=rows;task.balance=balance;task.rejected=rejected;task.answer=balance if task.task_type=='balance' else rejected
    elif name=='lights_path':
        task.recovered,task.trace=m.chase_presses(task.lights);task.press_count=sum(task.recovered);task.at_k=task.recovered[task.k-1]
        task.answer=task.press_count if task.task_type=='presses' else task.at_k
    elif name=='markov_steps':
        task.target=0 if task.task_type=='state1' else 1;task.history=m.markov_weights(task.rows,task.n);task.answer=task.history[-1][task.target]
    elif name=='mirror_ray':
        task.trace,task.hits,task.side=m.ray_trace(task.grid,task.start);task.answer=task.hits if task.task_type=='hits' else task.side
    elif name=='mix_chain':
        current=Fraction(task.start);rows=[]
        for step in task.steps:
            before=current;current=((task.volume-step['out'])*current+step['out']*step['added'])/task.volume
            rows.append(dict(out=step['out'],added=step['added'],before=before,after=current))
        task.steps=rows;task.current=current;task.answer=current
    elif name=='mod_chain':
        value=task.start;rows=[]
        for factor,shift in task.ops:value=(factor*value+shift)%task.mod;rows.append((factor,shift,value))
        task.ops=rows;task.value=value;task.answer=value
    elif name=='pascal_row':
        task.rows=m.pascal_rows(task.n);task.entry=task.rows[task.n][task.k-1];task.middle_index=task.n//2;task.middle=task.rows[task.n][task.middle_index]
        task.answer=task.entry if task.task_type=='entry' else task.middle
    elif name=='poly_div':
        task.quotient,task.remainder=m.poly_divmod(task.dividend,task.divisor)
        task.answer=task.quotient[-1-task.degree] if task.task_type=='quotient' else task.remainder[-1-task.degree]
    elif name=='recurrence_walk':
        task.terms=[task.first,task.second]
        while len(task.terms)<task.index:task.terms.append(task.terms[-1]+task.terms[-2])
        task.answer=task.terms[-1]
    elif name=='resolve_proof':
        current=list(task.clauses[0]);task.derived=[]
        for i in range(1,task.n+1):current=m.resolve(current,task.clauses[i],i);task.derived.append(list(current))
        task.length=len(current);task.empty=int(task.length==0);task.answer=task.empty if task.task_type=='empty' else task.length
    elif name=='roots_of_unity':
        modulus=task.R**(1.0/task.n);task._roots=[]
        for k in range(task.n):
            angle=2*math.pi*k/task.n;root=cmath.rect(modulus,angle);task._roots.append(root)
    elif name=='rotation_reflection':task.result=task._apply(task.grid,task.op)
    elif name=='shape_match':
        task.flags=[int(m.same_turn(task.target,c)) for c in task.candidates];task.matches=sum(task.flags);task.here=task.flags[task.k-1];task.answer=task.matches if task.task_type=='matches' else task.here
    elif name in ('shoelace_area','shoelace_image'):
        total=0
        for i,(x,y) in enumerate(task._points):
            u,v=task._points[(i+1)%len(task._points)];total+=x*v-u*y
        task._area=Fraction(abs(total),2)
    elif name=='siding_counter':
        task.state,task.flips,task.exits=m.run_sidings(task.n);task.bit=task.state[task.k-1] if task.task_type=='bit' else task.state[0];task.exit_at=task.exits[task.k-1] if task.task_type=='exit' else task.exits[0];task.answer=task.bit if task.task_type=='bit' else task.exit_at
    elif name=='stirling_second':
        task.row=m.stirling_row(task.n);task.answer=task.row[task.k] if task.task_type=='stirling' else sum(task.row)
    elif name=='sturm_root':
        task.trace=m.sturm_trace(task.coeffs,task.left,task.right);task.lefts=task.trace[-1][0];task.roots=task.lefts-task.trace[-1][1];task.answer=task.roots if task.task_type=='roots' else task.lefts
    elif name=='turtle_walk':
        heading=0;x=y=0;task.trace=[]
        for kind,distance in task.commands:
            if kind=='F':dx,dy=m._DIRS[heading];x+=dx*distance;y+=dy*distance
            else:heading=(heading+(1 if kind=='L' else -1))%4
            task.trace.append((x,y))
        task.x,task.y=x,y;task.manhattan=abs(x)+abs(y);task.answer=x if task.task_type=='x' else task.manhattan
    elif name=='two_pointer_merge':
        task.merged=[];task.sources=[];task.wins=0;i=j=0
        while i<len(task.left) or j<len(task.right):
            if i==len(task.left) or (j<len(task.right) and task.right[j]<task.left[i]):
                task.merged.append(task.right[j]);task.sources.append('R');task.wins+=int(i<len(task.left));j+=1
            else:task.merged.append(task.left[i]);task.sources.append('L');i+=1
        task.kth=task.merged[task.k-1];task.answer=task.kth if task.task_type=='kth' else task.wins
    elif name=='voltage_divider':
        task.total_r=sum(task.resistors)
        if task.task_type!='total':task.current=Fraction(task.source_voltage,task.total_r)
        task.drops=[task.current*r for r in task.resistors];task.total_v=sum(task.drops);task.part=task.drops[task.k-1] if task.task_type!='total' else 0;task.answer=task.total_v if task.task_type=='total' else task.part
    elif name=='zeckendorf':
        task.trace=m.zeckendorf_trace(task.number,task.fibs);task.takes=[take for _,take,_ in reversed(task.trace)];task.weight=sum(task.takes);task.bit=task.takes[task.k-1];task.answer=task.weight if task.task_type=='weight' else task.bit
    elif name=='conditional_probability':
        p_b=task.p_a*task.p_b_a+(1-task.p_a)*task.p_b_na;task._ans=task.p_a*task.p_b_a/p_b
    elif name=='hamming_code':
        if task.task_type=='encode':task.word=task.encode_data(task.data);task.answer=task.word
        elif task.task_type=='distance':task.answer=task.hamming_distance(task.a,task.b)
        else:task.answer=task.syndrome(task.word)
    elif name=='numerical_methods':
        if task.task_type=='newton':
            a,b,c=task.newton_coeffs;value=(a*task.x0+b)*task.x0+c;derivative=2*a*task.x0+b
            task.answer=task.x0-Fraction(value,derivative);task.r=-Fraction(b,2*a);task.value=float(task.answer)
        elif task.task_type=='trapezoid':
            task.ys,task.acc=task.trapezoid(task.a0,task.panels);task.value=task.acc/2;task.answer=str(Fraction(task.acc,2))
        else:task.hist=task.bisection_left(task.root,task.span,task.steps);task.answer=task.hist[-1][0];task.value=float(task.answer)
    elif name=='base_conversion':
        if task.subtype=='convert':
            value=0
            for char in task._input_number:value=value*task._input_base+int(char,task._input_base)
            task._value=value
        else:
            a,b=task._operand_a,task._bit_rhs;op=task._bit_operation
            if op=='AND':task._value=a&b
            elif op=='OR':task._value=a|b
            elif op=='XOR':task._value=a^b
            elif op=='<<':task._value=a<<b
            else:task._value=a>>b
        task._computed_repr=m.to_base(task._value,task.target_base)
    elif name=='union_find':
        parent=list(range(task.n+1));size=[1]*(task.n+1)
        def find(x):
            while parent[x]!=x:parent[x]=parent[parent[x]];x=parent[x]
            return x
        for a,b in task.unions:
            a,b=find(a),find(b)
            if a==b:continue
            if size[a]<size[b]:a,b=b,a
            parent[b]=a;size[a]+=size[b]
        task.dsu=m._DSU(task.n);task.dsu.parent=parent;task.dsu.size=size
        if task.task_type=='components':task.answer=sum(find(i)==i for i in range(1,task.n+1))
        elif task.task_type=='same':task.answer=find(task.a)==find(task.b)
        else:task.answer=size[find(task.x)]
    else:raise NotImplementedError(name)
