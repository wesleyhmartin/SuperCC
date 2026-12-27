"""Bounded expression evaluator and unit conversions. No Python eval."""
import ast
import math
import operator
import re
import io
import tokenize
from decimal import Decimal

MAX_INT_BITS = 4096
BIN = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
       ast.Div: operator.truediv, ast.FloorDiv: operator.floordiv,
       ast.Mod: operator.mod, ast.Pow: operator.pow}
CONSTANTS = {"pi": math.pi, "e": math.e, "tau": math.tau}


class UnknownVariable(ValueError):
    """A name has not been assigned yet."""


def checked(value):
    if type(value) is int and value.bit_length() <= MAX_INT_BITS:
        return value
    if type(value) is float and math.isfinite(value):
        return value
    raise ValueError("Result is outside the supported real-number range.")


def factorial(n):
    if not 0 <= n <= 500 or int(n) != n:
        raise ValueError("Factorial requires an integer from 0 to 500.")
    return math.factorial(int(n))


def percentages(expression):
    """Translate postfix percent while preserving binary remainder."""
    expression = expression.replace("$", "").replace(r"\*", "*")
    tokens = [(t.type, t.string) for t in tokenize.generate_tokens(io.StringIO(expression).readline)
              if t.type not in (tokenize.ENDMARKER, tokenize.NEWLINE, tokenize.NL)]
    i = 0
    while i < len(tokens):
        if tokens[i][1] == "%" and i > 0:
            following = tokens[i+1][1] if i+1 < len(tokens) else ""
            if following in ("", ")", "+", "-", "*", "/", "//", "%", "^", "**", ","):
                start = i - 1
                if tokens[start][1] == ")":
                    depth = 1
                    start -= 1
                    while start >= 0 and depth:
                        depth += (tokens[start][1] == ")") - (tokens[start][1] == "(")
                        start -= 1
                    start += 1
                    if start > 0 and tokens[start-1][0] == tokenize.NAME:
                        start -= 1
                if start >= 0:
                    atom = tokens[start:i]
                    replacement = [(tokenize.OP, "(")] + atom + [
                        (tokenize.OP, "/"), (tokenize.NUMBER, "100"), (tokenize.OP, ")")]
                    tokens[start:i+1] = replacement
                    i = start + len(replacement)
                    continue
        i += 1
    return tokenize.untokenize(tokens)


def expand_fragments(expression, variables):
    """Expand saved operator fragments after an operand."""
    for _ in range(20):
        tokens = [(t.type, t.string) for t in tokenize.generate_tokens(io.StringIO(expression).readline)
                  if t.type not in (tokenize.ENDMARKER, tokenize.NEWLINE, tokenize.NL)]
        changed = False
        for i, (kind, name) in enumerate(tokens):
            value = variables.get(name) if kind == tokenize.NAME else None
            if not isinstance(value, str) or not value.lstrip().startswith(("*", "/")):
                continue
            if i + 1 < len(tokens) and tokens[i+1][1] == "=":
                continue
            fragment = value.strip()
            if i > 0 and tokens[i-1][1] == fragment[0]:
                fragment = fragment[1:]
            replacement = [(t.type, t.string) for t in tokenize.generate_tokens(io.StringIO(fragment).readline)
                           if t.type not in (tokenize.ENDMARKER, tokenize.NEWLINE, tokenize.NL)]
            tokens[i:i+1] = replacement
            expression = tokenize.untokenize(tokens)
            changed = True
            break
        if not changed:
            return expression
        if len(expression) > 2000:
            raise ValueError("Expanded expression is too long.")
    raise ValueError("Circular or excessively nested fragment.")


def join_adjustments(expression, variables):
    """An adjacent saved signed formula acts as an additive adjustment."""
    tokens = [(t.type, t.string) for t in tokenize.generate_tokens(io.StringIO(expression).readline)
              if t.type not in (tokenize.ENDMARKER, tokenize.NEWLINE, tokenize.NL)]
    result = []
    for kind, name in tokens:
        value = variables.get(name) if kind == tokenize.NAME else None
        if (isinstance(value, str) and value.lstrip().startswith(("+", "-"))
                and result and (result[-1][0] in (tokenize.NUMBER, tokenize.NAME) or result[-1][1] == ")")):
            result.append((tokenize.OP, "+"))
        result.append((kind, name))
    return tokenize.untokenize(result)


def inline_names(expression, variables, degrees):
    """Replace number[name] with a name scoped to this expression."""
    local = dict(variables or {})
    labels = set()
    def label_number(match):
        number, name = match.groups()
        if name in labels:
            raise ValueError("An inline name may only be defined once.")
        evaluate(name + " = 1", {}, degrees)  # Apply normal reserved-name rules.
        labels.add(name)
        local[name] = checked(int(number) if number.isdigit() else float(number))
        return name
    expression = re.sub(
        r"(?<![\w.])((?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?)\s*\[([A-Za-z][A-Za-z0-9_]*)\]",
        label_number, expression)
    return expression, local


def evaluate(expression, variables=None, degrees=True):
    """Return (value, optional assignment name). Assignments are committed by caller."""
    if len(expression) > 500:
        raise ValueError("Expression is too long.")
    expression = expression.replace("$", "").replace(r"\*", "*")
    expression, variables = inline_names(expression, variables, degrees)
    fragment = re.fullmatch(r"\s*([A-Za-z][A-Za-z0-9_]*)\s*=\s*([*/].+)\s*", expression)
    if fragment:
        name, formula = fragment.group(1), fragment.group(2).strip()
        # Validate both the name and the fragment before saving.
        evaluate(name + " = 1", variables, degrees)
        evaluate("1" + formula, variables, degrees)
        candidate = dict(variables or {})
        candidate[name] = formula
        evaluate("1 " + name, candidate, degrees)
        return formula, name
    funcs = {"sqrt": math.sqrt, "cbrt": math.cbrt, "abs": abs,
             "ln": math.log, "log": math.log10, "log2": math.log2,
             "exp": math.exp, "floor": math.floor, "ceil": math.ceil,
             "round": round, "fact": factorial, "factorial": factorial,
             "sinh": math.sinh, "cosh": math.cosh, "tanh": math.tanh}
    for name in ("sin", "cos", "tan"):
        fn = getattr(math, name)
        funcs[name] = lambda x, f=fn: f(math.radians(x) if degrees else x)
    for name in ("asin", "acos", "atan"):
        fn = getattr(math, name)
        funcs[name] = lambda x, f=fn: math.degrees(f(x)) if degrees else f(x)
    names = dict(variables or {})
    names.update(CONSTANTS)
    try:
        joined = join_adjustments(expression.strip(), variables or {})
        normalized = percentages(expand_fragments(joined, variables or {})).replace("^", "**")
    except (tokenize.TokenError, IndentationError) as exc:
        raise ValueError("Incomplete expression.") from exc
    tree = ast.parse(normalized, mode="exec")
    if len(list(ast.walk(tree))) > 100 or len(tree.body) != 1:
        raise ValueError("Expression is too complex.")
    stmt = tree.body[0]
    target = None
    if isinstance(stmt, ast.Assign) and len(stmt.targets) == 1 and isinstance(stmt.targets[0], ast.Name):
        target = stmt.targets[0].id
        if not target.isidentifier() or target.startswith("_") or target in funcs or target in CONSTANTS or target == "ans":
            raise ValueError("That variable name is reserved.")
        root = stmt.value
    elif isinstance(stmt, ast.Expr):
        root = stmt.value
    else:
        raise ValueError("Enter an expression or a single variable assignment.")

    resolving = set()
    steps = 0

    def visit(node):
        nonlocal steps, names
        steps += 1
        if steps > 1000:
            raise ValueError("Expression is too complex.")
        if isinstance(node, ast.Constant):
            return checked(node.value)
        if isinstance(node, ast.Name):
            if node.id not in names:
                raise UnknownVariable(f"Unknown variable: {node.id}")
            value = names[node.id]
            if isinstance(value, str):
                if node.id in resolving or len(resolving) >= 20:
                    raise ValueError("Circular or excessively nested variable.")
                resolving.add(node.id)
                previous_names = names
                try:
                    if len(value) > 500:
                        raise ValueError("Variable expression is too long.")
                    try:
                        expanded, names = inline_names(value, names, degrees)
                        parsed = ast.parse(percentages(expanded).replace("^", "**"), mode="eval")
                    except (tokenize.TokenError, IndentationError) as exc:
                        raise ValueError("Invalid variable expression.") from exc
                    if len(list(ast.walk(parsed))) > 100:
                        raise ValueError("Variable expression is too complex.")
                    return visit(parsed.body)
                finally:
                    names = previous_names
                    resolving.remove(node.id)
            return checked(value)
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
            value = visit(node.operand)
            return checked(value if isinstance(node.op, ast.UAdd) else -value)
        if isinstance(node, ast.BinOp) and type(node.op) in BIN:
            left, right = visit(node.left), visit(node.right)
            if isinstance(node.op, ast.Pow):
                if abs(right) > 1000 or (isinstance(left, int) and right > 0 and left.bit_length() * right > MAX_INT_BITS):
                    raise ValueError("Exponent is too large.")
            return checked(BIN[type(node.op)](left, right))
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in funcs and not node.keywords:
            if len(node.args) != 1:
                raise ValueError("Functions take one argument.")
            return checked(funcs[node.func.id](visit(node.args[0])))
        raise ValueError("Unsupported expression.")
    try:
        return visit(root), target
    except UnknownVariable:
        if target:
            return expression.split("=", 1)[1].strip(), target
        raise


# Each factor converts to the category's base unit. US liquid units are explicit.
UNITS = {
    "Length": {"meter": 1, "kilometer": 1000, "centimeter": .01, "millimeter": .001,
               "micrometer": 1e-6, "nanometer": 1e-9, "inch": .0254, "foot": .3048,
               "yard": .9144, "mile": 1609.344, "nautical mile": 1852},
    "Area": {"square meter": 1, "square kilometer": 1e6, "square centimeter": 1e-4,
             "square foot": .09290304, "square inch": .00064516, "acre": 4046.8564224,
             "hectare": 10000, "square mile": 2589988.110336},
    "Volume": {"liter": 1, "milliliter": .001, "cubic meter": 1000, "cubic foot": 28.316846592,
               "US gallon": 3.785411784, "US quart": .946352946, "US pint": .473176473,
               "US cup": .2365882365, "US fluid ounce": .0295735295625,
               "imperial gallon": 4.54609},
    "Mass": {"kilogram": 1, "gram": .001, "milligram": 1e-6, "metric tonne": 1000,
             "pound": .45359237, "ounce": .028349523125, "US short ton": 907.18474,
             "imperial long ton": 1016.0469088},
    "Temperature": {"Celsius": 1, "Fahrenheit": 1, "Kelvin": 1},
    "Time": {"second": 1, "millisecond": .001, "minute": 60, "hour": 3600, "day": 86400, "week": 604800},
    "Speed": {"meter/second": 1, "kilometer/hour": 1/3.6, "mile/hour": .44704, "knot": 1852/3600, "foot/second": .3048},
    "Energy": {"joule": 1, "kilojoule": 1000, "watt-hour": 3600, "kilowatt-hour": 3600000,
               "thermochemical calorie": 4.184, "kilocalorie": 4184},
    "Power": {"watt": 1, "kilowatt": 1000, "mechanical horsepower": 745.699871582},
    "Pressure": {"pascal": 1, "kilopascal": 1000, "bar": 100000, "atmosphere": 101325, "psi": 6894.757293168},
    "Data": {"byte": 1, "bit": .125, "kilobyte (kB)": 1000, "megabyte (MB)": 1e6,
             "gigabyte (GB)": 1e9, "terabyte (TB)": 1e12, "kibibyte (KiB)": 1024,
             "mebibyte (MiB)": 1048576, "gibibyte (GiB)": 1073741824},
    "Angle": {"radian": 1, "degree": math.pi/180, "gradian": math.pi/200},
    "Force": {"newton": 1, "kilonewton": 1000, "pound-force": 4.4482216152605},
}


def convert(value, category, source, destination):
    checked(value)
    units = UNITS[category]
    if source not in units or destination not in units:
        raise ValueError("Unknown unit.")
    if category == "Temperature":
        c = (value - 32) * 5/9 if source == "Fahrenheit" else value - 273.15 if source == "Kelvin" else value
        if c < -273.150000001:
            raise ValueError("Temperature is below absolute zero.")
        result = c * 9/5 + 32 if destination == "Fahrenheit" else c + 273.15 if destination == "Kelvin" else c
    else:
        result = value * units[source] / units[destination]
    return checked(result)


def format_number(value, digits=12):
    if isinstance(value, int):
        return str(value)
    return format(value, f".{digits}g")


def format_dollars(value, digits=12):
    """Show at least cents, retaining further displayed precision."""
    text = str(value) if isinstance(value, int) else format(value, f".{digits}g")
    fixed = format(Decimal(text), "f")
    if "." in fixed:
        fixed = fixed.rstrip("0").rstrip(".")
    if "." not in fixed:
        fixed += ".00"
    elif len(fixed.rsplit(".", 1)[1]) == 1:
        fixed += "0"
    return "$" + fixed
