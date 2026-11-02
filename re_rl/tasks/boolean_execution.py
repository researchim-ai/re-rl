"""Parse a small propositional language without eval or hidden generation witnesses."""
import re


def parse_boolean(expression):
    tokens = re.findall(r'[A-Za-z][A-Za-z0-9_]*|[()¬∧∨→↔⊤⊥]', expression)
    if ''.join(tokens) != ''.join(expression.split()):
        raise ValueError('invalid_boolean_expression')
    position = 0
    precedence = {'↔': 1, '→': 2, '∨': 3, '∧': 4}

    def parse(minimum=0):
        nonlocal position
        token = tokens[position]
        position += 1
        if token == '¬':
            left = ('not', parse(5))
        elif token == '(':
            left = parse()
            if tokens[position] != ')':
                raise ValueError('unbalanced_expression')
            position += 1
        else:
            left = ('atom', token)
        while position < len(tokens) and precedence.get(tokens[position], -1) >= minimum:
            operator = tokens[position]
            position += 1
            right = parse(precedence[operator] + (0 if operator == '→' else 1))
            left = (operator, left, right)
        return left

    result = parse()
    if position != len(tokens):
        raise ValueError('trailing_tokens')
    return result


def evaluate_boolean(tree, assignment):
    op = tree[0]
    if op == 'atom':
        return True if tree[1] == '⊤' else False if tree[1] == '⊥' else bool(assignment[tree[1]])
    if op == 'not':
        return not evaluate_boolean(tree[1], assignment)
    left = evaluate_boolean(tree[1], assignment)
    right = evaluate_boolean(tree[2], assignment)
    if op == '∧':
        return left and right
    if op == '∨':
        return left or right
    if op == '→':
        return not left or right
    if op == '↔':
        return left == right
    raise ValueError('unknown_operator')
