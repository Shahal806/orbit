"""A small decimal expression language shared by the calculator and reusable formulas."""

import math
import re
from dataclasses import dataclass
from decimal import Decimal as D
from decimal import DecimalException, localcontext

SCALE = 28
MAX_LENGTH = 512
CONSTANTS = {"π": D("3.141592653589793238462643383"), "e": D("2.718281828459045235360287471")}
CONSTANTS["pi"] = CONSTANTS["π"]
FUNCTIONS = {
    "sin",
    "cos",
    "tan",
    "asin",
    "acos",
    "atan",
    "sqrt",
    "log",
    "ln",
    "abs",
    "floor",
    "ceil",
    "exp",
}
NUMBER = r"(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?"
TOKEN = re.compile(rf"{NUMBER}|[a-zA-Z][a-zA-Z_0-9]*|π|\S")
PRECEDENCE = {"+": 1, "-": 1, "*": 2, "/": 2, "^": 3, "%": 4, "!": 4}


class MathError(ValueError):
    pass


def number(text) -> D:
    """Accept finite decimal text only. Bound exponents before any arithmetic."""
    value = str(text).strip().replace("−", "-")
    if len(value) > 80 or not re.fullmatch("[+-]?" + NUMBER, value):
        raise MathError("Enter a number.")
    try:
        result = D(value)
        if abs(result.adjusted()) > 300:
            raise MathError("Number out of range.")
        return result
    except DecimalException:
        raise MathError("Number out of range.") from None


def display(value: D, digits=15) -> str:
    if not value:
        return "0"
    with localcontext() as ctx:
        ctx.prec = digits
        rounded = (+value).normalize()
        if -7 <= rounded.adjusted() < digits:
            return format(rounded, "f")
        return str(rounded).replace("E", "e")


def lex(text):
    if not isinstance(text, str) or len(text) > MAX_LENGTH:
        raise MathError("The expression is too long.")
    return TOKEN.findall(text.translate(str.maketrans("×÷−", "*/-")))


def variables(text: str):
    result = []
    for t in lex(text):
        if t[0].isalpha() and t not in CONSTANTS and t not in FUNCTIONS and t not in result:
            result.append(t)
    if len(result) > 16:
        raise MathError("A formula can use up to 16 inputs.")
    return result


def function(name, x, degrees):
    if name == "sqrt":
        return x.sqrt()
    if name == "abs":
        return abs(x)
    if name == "ceil":
        return D(math.ceil(x))
    if name == "floor":
        return D(math.floor(x))
    if name == "ln":
        return x.ln()
    if name == "log":
        return x.log10()
    if name == "exp":
        return x.exp()
    if name in {"asin", "acos", "atan"}:
        if name != "atan" and not -1 <= x <= 1:
            raise MathError("Outside the function domain.")
        v = getattr(math, name)(float(x))
        return D(str(math.degrees(v) if degrees else v))
    if abs(x) > D("1e14"):
        raise MathError("Angle too large.")
    a = math.radians(float(x % 360)) if degrees else float(x)
    if name == "tan" and abs(math.cos(a)) < 1e-15:
        raise MathError("Tangent is undefined here.")
    value = getattr(math, name)(a)
    if abs(value) < 1e-15 and abs(a) > 1:
        return D(0)
    return D(str(value))


@dataclass
class Parser:
    tokens: list[str]
    symbols: dict[str, D]
    degrees: bool
    pos: int = 0

    def peek(self):
        return self.tokens[self.pos] if self.pos < len(self.tokens) else ""

    def take(self):
        t = self.peek()
        if not t:
            raise MathError("Expression incomplete.")
        self.pos += 1
        return t

    def parse(self, minimum=0, depth=0):
        if depth > 64:
            raise MathError("Expression nested too deeply.")
        t = self.take()
        if t in ("-", "+"):
            x = self.parse(3, depth + 1)
            if t == "-":
                x = -x
        elif t == "(" or t in FUNCTIONS:
            if t != "(" and self.take() != "(":
                raise MathError("Expected ( after the function.")
            x = self.parse(0, depth + 1)
            if self.take() != ")":
                raise MathError("Expected a closing parenthesis.")
            if t != "(":
                x = function(t, x, self.degrees)
        elif t in CONSTANTS:
            x = CONSTANTS[t]
        elif t in self.symbols:
            x = self.symbols[t]
        elif t[0].isalpha():
            raise MathError(f"Missing value for {t[:24]}.")
        else:
            x = number(t)
        while (p := PRECEDENCE.get(self.peek(), -1)) >= minimum:
            op = self.take()
            if op == "%":
                x /= 100
                continue
            if op == "!":
                if not (0 <= x <= 166 and x == int(x)):
                    raise MathError("Use a whole number from 0 to 166.")
                x = D(math.factorial(int(x)))
                continue
            y = self.parse(p if op == "^" else p + 1, depth + 1)
            if op == "+":
                x += y
            elif op == "-":
                x -= y
            elif op == "*":
                x *= y
            elif op == "/":
                if y == 0:
                    raise MathError("Cannot divide by zero.")
                x /= y
            else:
                if abs(y) > 10000:
                    raise MathError("Exponent too large.")
                x = x**y
            if not x.is_finite():
                raise MathError("Outside the function domain.")
        return x


def evaluate(text: str, values=None, degrees=True) -> D:
    tokens = lex(text)
    with localcontext() as ctx:
        ctx.prec = SCALE
        ctx.Emax = 400
        ctx.Emin = -400
        try:
            parser = Parser(tokens, {k: number(v) for k, v in (values or {}).items()}, degrees)
            x = parser.parse()
            if parser.peek():
                raise MathError("Expected an operator.")
            if not x.is_finite() or (x and abs(x.adjusted()) > 300):
                raise MathError("Number out of range.")
            return +x
        except MathError:
            raise
        except (ArithmeticError, ValueError):
            raise MathError("Outside the real number range.") from None


def formula(data: dict):
    """Validate v1 files including the format exported by earlier Orbit builds."""
    if not isinstance(data, dict) or data.get("version") != 1:
        raise MathError("Select an Orbit v1 formula.")
    name = data.get("name")
    if not isinstance(name, str) or not name.strip() or len(name) > 64:
        raise MathError("Enter a short formula name.")
    expr = data.get("expression")
    names = variables(expr)
    vals = data.get("values")
    if not isinstance(vals, list) or len(vals) != len(names):
        raise MathError("Check the number of inputs.")
    degrees = data.get("degrees", True)
    if not isinstance(degrees, bool):
        raise MathError("Invalid angle unit.")
    values = [str(number(v)) for v in vals]
    evaluate(expr, dict(zip(names, values, strict=True)), degrees)
    return dict(version=1, name=name.strip(), expression=expr, values=values, degrees=degrees)
