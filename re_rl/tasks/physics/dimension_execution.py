"""Evaluate mass-length-time dimensions from a formula, without stored verdicts."""
import ast
from fractions import Fraction as F
import re

DIMENSIONS = {
    'E':(1,2,-2), 'm':(1,0,0), 'v':(0,1,-1), 'T':(0,0,1), 't':(0,0,1),
    'l':(0,1,0), 'g':(0,1,-2), 'F':(1,1,-2), 'P':(1,-1,-2), 'S':(0,2,0),
    'a':(0,1,-2), 'A':(1,2,-2), 's':(0,1,0), 'pi':(0,0,0),
}


def dimensions(expression):
    expression = expression.replace('²','**2').replace('π','pi').replace('√','sqrt')
    tokens = re.findall(r'sqrt|pi|[A-Za-z]|[0-9]+|\*\*|[()+*/-]',expression)
    if ''.join(tokens) != ''.join(expression.split()):
        raise ValueError('unsupported_dimension_expression')
    expanded=[]
    for i,token in enumerate(tokens):
        if i and (tokens[i-1].isalnum() or tokens[i-1]==')') and (token.isalnum() or token=='(') and tokens[i-1]!='sqrt':
            expanded.append('*')
        expanded.append(token)
    tree=ast.parse(''.join(expanded),mode='eval').body

    def power(node):
        if isinstance(node,ast.Constant) and type(node.value) is int:return F(node.value)
        if isinstance(node,ast.UnaryOp) and isinstance(node.op,ast.USub):return -power(node.operand)
        raise ValueError('nonconstant_dimension_power')

    def visit(node):
        if isinstance(node,ast.Name):return tuple(F(v) for v in DIMENSIONS[node.id])
        if isinstance(node,ast.Constant):return (F(0),)*3
        if isinstance(node,ast.Call) and isinstance(node.func,ast.Name) and node.func.id=='sqrt' and len(node.args)==1:
            return tuple(v/2 for v in visit(node.args[0]))
        if isinstance(node,ast.BinOp):
            left=visit(node.left)
            if isinstance(node.op,ast.Pow):return tuple(v*power(node.right) for v in left)
            right=visit(node.right)
            if isinstance(node.op,ast.Mult):return tuple(a+b for a,b in zip(left,right))
            if isinstance(node.op,ast.Div):return tuple(a-b for a,b in zip(left,right))
        raise ValueError('unsupported_dimension_operation')
    return visit(tree)


def format_dimensions(values):
    superscripts=str.maketrans('0123456789-','⁰¹²³⁴⁵⁶⁷⁸⁹⁻')
    return ''.join('['+name+']'+('' if value==1 else str(value).translate(superscripts))
                   for name,value in zip(('M','L','T'),values) if value)
