"""Recurrences and candidate comparisons, collected as the tables are computed."""
from fractions import Fraction
from . import texts


def checked(task, value, steps):
    if Fraction(str(task.final_answer)) != value:
        raise ValueError(('reasoning_result_mismatch', task.TASK_TYPE, value, task.final_answer))
    return steps


def string_table(t):
    name=t.TASK_TYPE;edit=name=='edit_distance' and t.subtype=='edit_distance';lcs=name=='edit_distance' and not edit
    a,b=(t.s1,t.s2) if name=='edit_distance' else (t.left,t.right)
    local=name=='local_alignment';n,m=len(a),len(b);dp=[[0]*(m+1) for _ in range(n+1)]
    if edit:
        dp[0]=list(range(m+1))
        for i in range(n+1):dp[i][0]=i
    elif not local and not lcs:
        dp[0]=[-i for i in range(m+1)]
        for i in range(n+1):dp[i][0]=-i
    key='levenshtein' if edit else 'lcs' if lcs else 'local' if local else 'alignment'
    steps=[texts.t(key,t.language),f'D[0,*]={dp[0]}; D[*,0]={[r[0] for r in dp]}'];best=0
    for i in range(1,n+1):
        for j in range(1,m+1):
            if edit:
                candidates=[dp[i-1][j]+1,dp[i][j-1]+1,dp[i-1][j-1]+int(a[i-1]!=b[j-1])];dp[i][j]=min(candidates)
            elif lcs:
                candidates=[dp[i-1][j-1]+1] if a[i-1]==b[j-1] else [dp[i-1][j],dp[i][j-1]];dp[i][j]=max(candidates)
            else:
                candidates=([0] if local else [])+[dp[i-1][j-1]+(1 if a[i-1]==b[j-1] else -1),dp[i-1][j]-1,dp[i][j-1]-1];dp[i][j]=max(candidates)
            best=max(best,dp[i][j]);steps.append(f'i={i}, j={j}: {a[i-1]} '+('=' if a[i-1]==b[j-1] else '≠')+f' {b[j-1]}; D[{i},{j}]='+('min' if edit else 'max')+f'{tuple(candidates)}={dp[i][j]}')
    value=best if local else dp[n][m];steps.append(f'{"max D" if local else f"D[{n},{m}]"}={value}')
    return checked(t,value,steps)


def weighted(t):
    jobs=sorted(t.jobs,key=lambda job:(job[1],job[0]));dp=[0]*(len(jobs)+1);steps=[texts.t('weighted',t.language),f'D[0]=0; {jobs}']
    for i,(start,end,profit) in enumerate(jobs,1):
        previous=max((j for j in range(i-1) if jobs[j][1]<=start),default=-1)+1
        take=profit+dp[previous];skip=dp[i-1];dp[i]=max(take,skip)
        steps.append(f'i={i}, [{start},{end}], p={profit}: j={previous}; D[{i}]=max(D[{i-1}]={skip}, {profit}+D[{previous}]={take})={dp[i]}')
    return checked(t,dp[-1],steps)


def grid_coins(t):
    if t.subtype=='grid_paths':
        dp=[[1]*t.cols for _ in range(t.rows)];steps=[texts.t('grid',t.language),f'D[0,*]={dp[0]}; D[*,0]={[1]*t.rows}']
        for i in range(1,t.rows):
            for j in range(1,t.cols):dp[i][j]=dp[i-1][j]+dp[i][j-1];steps.append(f'D[{i},{j}]=D[{i-1},{j}]+D[{i},{j-1}]={dp[i-1][j]}+{dp[i][j-1]}={dp[i][j]}')
        value=dp[-1][-1]
    else:
        dp=[1]+[0]*t.amount;steps=[texts.t('coins',t.language),f'D={dp}']
        for coin in t.coins:
            for amount in range(coin,t.amount+1):
                old=dp[amount];dp[amount]+=dp[amount-coin];steps.append(f'c={coin}, s={amount}: D[{amount}]={old}+D[{amount-coin}]={old}+{dp[amount-coin]}={dp[amount]}')
        value=dp[-1]
    return checked(t,value,steps)


def interval_tables(t):
    name=t.TASK_TYPE;seq=getattr(t,'seq',getattr(t,'text',''));n=len(t.freq) if name=='optimal_bst' else len(seq);dp=[[0]*n for _ in range(n)];steps=[texts.t(name,t.language)]
    for i in range(n):
        dp[i][i]=t.freq[i] if name=='optimal_bst' else int(name=='palindrome_subseq');steps.append(f'D[{i},{i}]={dp[i][i]}')
    for length in range(2,n+1):
        for i in range(n-length+1):
            j=i+length-1
            if name=='optimal_bst':
                total=sum(t.freq[i:j+1]);candidates=[]
                for root in range(i,j+1):
                    left=dp[i][root-1] if root>i else 0;right=dp[root+1][j] if root<j else 0;value=left+right+total;candidates.append(value)
                    steps.append(f'[{i},{j}], r={root}: {left}+{right}+Σf[{i}:{j+1}]={left}+{right}+{total}={value}')
                dp[i][j]=min(candidates)
            elif name=='palindrome_subseq':
                candidates=[2+(dp[i+1][j-1] if length>2 else 0)] if seq[i]==seq[j] else [dp[i+1][j],dp[i][j-1]];dp[i][j]=max(candidates)
                steps.append(f'{seq[i]} '+('=' if seq[i]==seq[j] else '≠')+f' {seq[j]}; D[{i},{j}]=max{tuple(candidates)}={dp[i][j]}')
            else:
                candidates=[dp[i+1][j],dp[i][j-1]]
                if j-i>=4 and (seq[i],seq[j]) in {('A','U'),('U','A'),('G','C'),('C','G')}:
                    value=dp[i+1][j-1]+1;candidates.append(value);steps.append(f'({i},{j}): {seq[i]}–{seq[j]}, {j}-{i}≥4; 1+D[{i+1},{j-1}]={value}')
                for k in range(i,j):
                    value=dp[i][k]+dp[k+1][j];candidates.append(value);steps.append(f'D[{i},{k}]+D[{k+1},{j}]={dp[i][k]}+{dp[k+1][j]}={value}')
                dp[i][j]=max(candidates)
            steps.append(f'D[{i},{j}]={dp[i][j]}')
    return checked(t,dp[0][-1] if n else 0,steps)


def water(t):
    heights=t.heights;steps=[];n=len(heights)
    if t.TASK_TYPE=='container_water':
        left,right=0,n-1;best=0;steps.append(texts.t('container',t.language))
        while left<right:
            area=(right-left)*min(heights[left],heights[right]);best=max(best,area);steps.append(f'l={left}, r={right}: S=({right}−{left})×min({heights[left]},{heights[right]})={area}; max S={best}')
            if heights[left]<=heights[right]:left+=1
            else:right-=1
        value=best
    elif t.TASK_TYPE=='trapping_rain':
        steps.append(texts.t('rain',t.language));value=0;prefix=[];top=0
        for h in heights:top=max(top,h);prefix.append(top)
        suffix=[0]*n;top=0
        for i in reversed(range(n)):top=max(top,heights[i]);suffix[i]=top
        for i,h in enumerate(heights):
            amount=max(0,min(prefix[i],suffix[i])-h);value+=amount;steps.append(f'i={i}: L={prefix[i]}, R={suffix[i]}; w=max(0,min({prefix[i]},{suffix[i]})−{h})={amount}; Σw={value}')
    else:
        steps.append(texts.t('histogram',t.language));stack=[];value=0
        for i,h in enumerate(heights+[0]):
            while stack and heights[stack[-1]]>h:
                index=stack.pop();left=stack[-1]+1 if stack else 0;width=i-left;area=heights[index]*width;value=max(value,area)
                steps.append(f'i={index}: h={heights[index]}, [{left},{i}), S={heights[index]}×{width}={area}; max S={value}')
            stack.append(i)
    return checked(t,value,steps)


def topo(t):
    n=t.n;pred=[set() for _ in range(n)]
    for a,b in t.edges:pred[b].add(a)
    dp={frozenset():1};steps=[texts.t('topo',t.language),'D[∅]=1']
    for size in range(n):
        for chosen in [k for k in dp if len(k)==size]:
            for vertex in range(n):
                if vertex not in chosen and pred[vertex]<=chosen:
                    target=chosen|{vertex};old=dp.get(target,0);dp[target]=old+dp[chosen]
                    steps.append(f'S={sorted(chosen)}, v={vertex}, pred(v)={sorted(pred[vertex])}⊆S; D[{sorted(target)}]={old}+{dp[chosen]}={dp[target]}')
    return checked(t,dp.get(frozenset(range(n)),0),steps)


def gas(t):
    steps=[texts.t('gas',t.language)];total=0;tank=0;start=0
    for i,(gas,cost) in enumerate(zip(t.gas,t.cost)):
        delta=gas-cost;total+=delta;tank+=delta;steps.append(f'i={i}: Δ={gas}−{cost}={delta}; ΣΔ={total}; T={tank}')
        if tank<0:
            steps.append(texts.t('gas_restart',t.language,left=start,right=i,next=i+1));start=i+1;tank=0
    value=start if total>=0 else -1;steps.append(f'ΣΔ={total}; s={value}')
    return checked(t,value,steps)


SOLVERS={'edit_distance':string_table,'sequence_alignment':string_table,'local_alignment':string_table,
         'weighted_interval':weighted,'dynamic_programming':grid_coins,'optimal_bst':interval_tables,
         'nussinov':interval_tables,'palindrome_subseq':interval_tables,'container_water':water,
         'trapping_rain':water,'histogram_area':water,'topo_count':topo,'gas_station':gas}
