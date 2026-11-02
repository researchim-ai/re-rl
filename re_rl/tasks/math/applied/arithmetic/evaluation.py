"""Evaluate the numeric grammar printed by arithmetic tasks."""
import ast
import math
import operator


def evaluate(expression):
    normalized = expression.replace('×', '*').replace('÷', '/').replace('√', 'sqrt').replace('^', '**')
    tree = ast.parse(normalized, mode='eval')
    operations = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
                  ast.Div: operator.truediv, ast.FloorDiv: operator.floordiv, ast.Mod: operator.mod,
                  ast.Pow: operator.pow}
    functions = {'sqrt': math.sqrt, 'abs': abs, 'pow': pow}

    def visit(node):
        if isinstance(node, ast.Constant) and type(node.value) in (int, float):
            return node.value
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
            value = visit(node.operand)
            return value if isinstance(node.op, ast.UAdd) else -value
        if isinstance(node, ast.BinOp) and type(node.op) in operations:
            return operations[type(node.op)](visit(node.left), visit(node.right))
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in functions and not node.keywords:
            return functions[node.func.id](*(visit(arg) for arg in node.args))
        raise ValueError('unsupported_arithmetic_expression')

    return visit(tree.body)
