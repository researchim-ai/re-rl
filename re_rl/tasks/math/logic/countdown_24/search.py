"""Exact integer expression search with balanced subset joins and memoized subproblems."""
from functools import lru_cache


def find_expression(numbers, target):
    full=(1<<len(numbers))-1

    @lru_cache(maxsize=None)
    def reachable(mask):
        if mask & (mask-1)==0:
            index=mask.bit_length()-1
            return {numbers[index]:str(numbers[index])}
        results={}
        left=(mask-1)&mask
        while left:
            right=mask^left
            if left<right:
                for a,ea in reachable(left).items():
                    for b,eb in reachable(right).items():
                        options=[(a+b,f'({ea}+{eb})'),(a-b,f'({ea}-{eb})'),
                                 (b-a,f'({eb}-{ea})'),(a*b,f'({ea}*{eb})')]
                        if b and a%b==0:options.append((a//b,f'({ea}/{eb})'))
                        if a and b%a==0:options.append((b//a,f'({eb}/{ea})'))
                        for value,expression in options:
                            if value not in results:results[value]=expression
            left=(left-1)&mask
        return results

    splits=sorted((mask for mask in range(1,full) if mask<(full^mask)),
                  key=lambda mask:abs(mask.bit_count()-(full^mask).bit_count()))
    for left in splits:
        right=full^left
        right_values=reachable(right)
        for a,ea in reachable(left).items():
            options=[(target-a,'+'),(a-target,'-'),(target+a,'reverse_sub')]
            if a and target%a==0:options.append((target//a,'*'))
            if target and a%target==0:options.append((a//target,'/'))
            options.append((a*target,'reverse_div'))
            for b,operation in options:
                if b not in right_values:continue
                eb=right_values[b]
                if operation=='reverse_sub':return f'({eb}-{ea})'
                if operation=='reverse_div':
                    if not a:continue
                    return f'({eb}/{ea})'
                if operation=='/' and not b:continue
                return f'({ea}{operation}{eb})'
    raise ValueError('unreachable_target')
