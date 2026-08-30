"""
AST-based expression evaluator for formulas.

LLM output is never passed to eval()/exec(). Expressions are parsed into a
Python AST and walked manually, allowing only a whitelisted set of node
types, operators, and field/function names. Anything else raises
ExpressionError instead of executing.
"""

import ast
import operator

ALLOWED_BINOPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
}

ALLOWED_COMPARES = {
    ast.Gt: operator.gt,
    ast.GtE: operator.ge,
    ast.Lt: operator.lt,
    ast.LtE: operator.le,
    ast.Eq: operator.eq,
    ast.NotEq: operator.ne,
}

ALLOWED_BOOLOPS = {
    ast.And: all,
    ast.Or: any,
}

ALLOWED_FUNCS = {
    "abs": abs,
    "round": round,
    "min": min,
    "max": max,
}


class ExpressionError(ValueError):
    pass


class SafeExpressionEvaluator:
    def __init__(self, allowed_fields: set[str]):
        self.allowed_fields = allowed_fields

    def evaluate(self, expression: str, context: dict) -> float | bool:
        try:
            tree = ast.parse(expression, mode="eval")
        except SyntaxError as exc:
            raise ExpressionError(f"Invalid expression syntax: {exc}") from exc

        return self._eval_node(tree.body, context)

    def _eval_node(self, node: ast.AST, context: dict):
        if isinstance(node, ast.Constant):
            if isinstance(node.value, (int, float, bool)):
                return node.value
            raise ExpressionError(f"Unsupported constant: {node.value!r}")

        if isinstance(node, ast.Name):
            if node.id not in self.allowed_fields:
                raise ExpressionError(f"Unknown or disallowed field: {node.id}")
            if node.id not in context:
                raise ExpressionError(f"Field not present in context: {node.id}")
            return context[node.id]

        if isinstance(node, ast.BinOp):
            op_func = ALLOWED_BINOPS.get(type(node.op))
            if op_func is None:
                raise ExpressionError(f"Operator not allowed: {type(node.op).__name__}")
            return op_func(self._eval_node(node.left, context), self._eval_node(node.right, context))

        if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
            return -self._eval_node(node.operand, context)

        if isinstance(node, ast.Compare):
            left = self._eval_node(node.left, context)
            for op_node, comparator in zip(node.ops, node.comparators):
                op_func = ALLOWED_COMPARES.get(type(op_node))
                if op_func is None:
                    raise ExpressionError(f"Comparison not allowed: {type(op_node).__name__}")
                right = self._eval_node(comparator, context)
                if not op_func(left, right):
                    return False
                left = right
            return True

        if isinstance(node, ast.BoolOp):
            combiner = ALLOWED_BOOLOPS.get(type(node.op))
            if combiner is None:
                raise ExpressionError(f"Boolean operator not allowed: {type(node.op).__name__}")
            return combiner(self._eval_node(v, context) for v in node.values)

        if isinstance(node, ast.Call):
            if not isinstance(node.func, ast.Name) or node.func.id not in ALLOWED_FUNCS:
                raise ExpressionError("Only whitelisted functions may be called")
            args = [self._eval_node(a, context) for a in node.args]
            return ALLOWED_FUNCS[node.func.id](*args)

        raise ExpressionError(f"Unsupported expression node: {type(node).__name__}")
