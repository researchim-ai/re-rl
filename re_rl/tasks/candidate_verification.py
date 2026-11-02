"""Complete-answer grading for repaired non-scalar task protocols."""
import ast
import cmath
import math
import re
from re_rl.tasks.math._verify_utils import extract_answer_text
from re_rl.tasks.i18n import common_text
from re_rl.tasks.recomputed_execution import verify_scalar


def complex_value(text):
    text=text.strip().replace('^','**').replace('π','pi').replace('−','-')
    if len(text)>1024:return None
    text=re.sub(r'(?<=[0-9])\s*([iI])\b',r'*\1',text)
    try:
        tree=ast.parse(text,mode='eval')
        if sum(1 for _ in ast.walk(tree))>200:return None
        def calculate(node,depth=0):
            if depth>32:raise ValueError('complex_expression_too_deep')
            if isinstance(node,ast.Constant) and type(node.value) in (int,float,complex):value=complex(node.value)
            elif isinstance(node,ast.Name) and node.id in ('i','I','j','pi','e'):
                value={'i':1j,'I':1j,'j':1j,'pi':math.pi,'e':math.e}[node.id]
            elif isinstance(node,ast.UnaryOp) and isinstance(node.op,(ast.UAdd,ast.USub)):
                value=calculate(node.operand,depth+1)*(1 if isinstance(node.op,ast.UAdd) else -1)
            elif isinstance(node,ast.BinOp):
                a,b=calculate(node.left,depth+1),calculate(node.right,depth+1)
                if isinstance(node.op,ast.Add):value=a+b
                elif isinstance(node.op,ast.Sub):value=a-b
                elif isinstance(node.op,ast.Mult):value=a*b
                elif isinstance(node.op,ast.Div):value=a/b
                elif isinstance(node.op,ast.Pow) and abs(b)<=64:value=a**b
                else:raise ValueError('unsupported_complex_operation')
            elif isinstance(node,ast.Call) and isinstance(node.func,ast.Name) and node.func.id in ('sqrt','sin','cos','exp') and len(node.args)==1 and not node.keywords:
                argument=calculate(node.args[0],depth+1)
                if node.func.id=='exp' and argument.real>32:raise ValueError('complex_argument_out_of_range')
                if node.func.id in ('sin','cos') and abs(argument.imag)>100:raise ValueError('complex_argument_out_of_range')
                value=getattr(cmath,node.func.id)(argument)
            else:raise ValueError('unsupported_complex_expression')
            if not math.isfinite(value.real) or not math.isfinite(value.imag) or abs(value)>10**15:raise ValueError('complex_value_out_of_range')
            return value
        return calculate(tree.body)
    except (ValueError,TypeError,SyntaxError,ZeroDivisionError,OverflowError,RecursionError):return None


def verify(task,prediction):
    task.solve();text=extract_answer_text(prediction).strip().replace('−','-')
    if len(text)>8192:return 0.0
    prefix=common_text('inline.answer_prefix',task.language,augment=False)
    if text.casefold().startswith(prefix.casefold()):text=text[len(prefix):].strip()
    name=task.TASK_TYPE
    if name in ('conditional_probability','shoelace_area','shoelace_image','numerical_methods'):
        expected=task._ans if name=='conditional_probability' else task._area if name.startswith('shoelace') else task.answer
        return verify_scalar(text,expected,task.language)
    if name=='base_conversion':
        token=text.lstrip('+')
        prefixes={'0x':16,'0b':2,'0o':8}
        if token[:2].lower() in prefixes:
            if prefixes[token[:2].lower()]!=task.target_base:return 0.0
            token=token[2:]
        if not re.fullmatch(r'-?[0-9A-Za-z]+',token):return 0.0
        try:value=int(token,task.target_base)
        except ValueError:return 0.0
        return float(value==task._value)
    if name=='roots_of_unity':
        tokens=re.split('[;,]',text.rstrip(';,'))
        if len(tokens)!=task.n:return 0.0
        values=[complex_value(token) for token in tokens]
        if any(z is None or not math.isfinite(z.real) or not math.isfinite(z.imag) for z in values):return 0.0
        remaining=list(task._roots)
        for z in values:
            i=next((i for i,r in enumerate(remaining) if abs(z-r)<=0.0001),None)
            if i is None:return 0.0
            remaining.pop(i)
        return float(not remaining)
    if name=='rotation_reflection':
        if not re.fullmatch(r'[01\s,;\[\]]+',text):return 0.0
        values=re.findall('[01]',text);flat=[str(v) for row in task.result for v in row]
        return float(values==flat)
    if name=='hamming_code':
        if task.task_type!='encode':return verify_scalar(text,task.answer,task.language)
        if not re.fullmatch(r'[01 _]+',text):return 0.0
        return float(text.replace(' ','').replace('_','')==task.answer)
    if name=='union_find':
        if task.task_type!='same':return verify_scalar(text,task.answer,task.language)
        from re_rl.tasks.math.logic._logic_utils import _YES,_NO
        token=text.casefold()
        if token not in _YES|_NO:return 0.0
        return float((token in _YES)==bool(task.answer))
    raise NotImplementedError(name)
