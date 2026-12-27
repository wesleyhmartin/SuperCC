import math
import unittest
from engine import evaluate, convert, UNITS, format_number, format_dollars, UnknownVariable


class CalculatorTests(unittest.TestCase):
    def test_arithmetic(self):
        for expr, expected in [("2 + 3 * 4", 14), ("(2 + 3)^2", 25),
                               ("-5 // 2", -3), ("fact(5)", 120), ("sqrt(81)", 9),
                               ("log(1000)", 3), ("sin(90)", 1)]:
            with self.subTest(expr=expr):
                self.assertAlmostEqual(evaluate(expr)[0], expected)

    def test_variables(self):
        self.assertEqual(evaluate("x = 3 * 4"), (12, "x"))
        self.assertEqual(evaluate("x + ans", {"x": 4, "ans": 2}), (6, None))
        self.assertAlmostEqual(evaluate("sin(pi / 2)", degrees=False)[0], 1)
        self.assertEqual(evaluate("x = 2.9% + 0.30")[1], "x")
        self.assertAlmostEqual(evaluate("(1.00 + x)", {"x": "2.9% + 0.30"})[0], 1.329)
        self.assertAlmostEqual(evaluate("x * 2", {"x": "y + 1", "y": "3"})[0], 8)
        with self.assertRaises(ValueError):
            evaluate("x", {"x": "y", "y": "x"})

    def test_unresolved_variables(self):
        self.assertEqual(evaluate("total = price * quantity"), ("price * quantity", "total"))
        self.assertEqual(evaluate("total", {"total": "price * quantity", "price": 3, "quantity": 4})[0], 12)
        with self.assertRaises(UnknownVariable):
            evaluate("total", {"total": "price * quantity"})

    def test_signed_adjustment(self):
        formula, name = evaluate(r"iwouldget = -(base\*2.9%+0.30)")
        self.assertEqual(name, "iwouldget")
        self.assertAlmostEqual(evaluate("1[base] iwouldget", {name: formula})[0], .671)

    def test_percent(self):
        self.assertAlmostEqual(evaluate("(50 + 50)%")[0], 1)
        self.assertAlmostEqual(evaluate("sin(30)%")[0], .005)
        self.assertEqual(evaluate("7 % 3")[0], 1)

    def test_fragments(self):
        self.assertEqual(evaluate("rate = *5%"), ("*5%", "rate"))
        self.assertEqual(evaluate("100 rate", {"rate": "*5%"})[0], 5)
        self.assertEqual(evaluate("100 * rate", {"rate": "*5%"})[0], 5)
        self.assertAlmostEqual(evaluate("100 fee", {"fee": "*2.9%"})[0], 2.9)

    def test_inline_names(self):
        self.assertAlmostEqual(evaluate("1[base] - (base * 0.2)")[0], 0.8)
        self.assertAlmostEqual(evaluate("1 [base] - (base * 0.2)")[0], 0.8)
        self.assertEqual(evaluate("2[a] + 3[b] + a * b")[0], 11)
        self.assertAlmostEqual(evaluate("$1.25[price] + price")[0], 2.5)
        self.assertAlmostEqual(evaluate("total", {"total": "1[base] - base * 0.2"})[0], 0.8)
        with self.assertRaises(ValueError):
            evaluate("1[pi] + pi")
        with self.assertRaises(ValueError):
            evaluate("1[x] + 2[x]")

    def test_invalid(self):
        for expr in ["__import__('os')", "x.y", "[1,2]", "2**100000", "1/0",
                     "sqrt(-1)", "fact(501)", "pi = 3", "a = b = 1", "True"]:
            with self.subTest(expr=expr):
                with self.assertRaises((ValueError, SyntaxError, ArithmeticError, TypeError)):
                    evaluate(expr)

    def test_conversions(self):
        self.assertAlmostEqual(convert(1, "Length", "mile", "foot"), 5280)
        self.assertAlmostEqual(convert(32, "Temperature", "Fahrenheit", "Celsius"), 0)
        self.assertAlmostEqual(convert(0, "Temperature", "Celsius", "Kelvin"), 273.15)
        self.assertAlmostEqual(convert(100, "Temperature", "Celsius", "Fahrenheit"), 212)
        self.assertAlmostEqual(convert(1, "Volume", "US gallon", "liter"), 3.785411784)
        self.assertEqual(convert(1, "Data", "kibibyte (KiB)", "byte"), 1024)
        with self.assertRaises(ValueError):
            convert(-1, "Temperature", "Kelvin", "Celsius")

    def test_round_trips(self):
        for category, units in UNITS.items():
            base = next(iter(units))
            for unit in units:
                with self.subTest(category=category, unit=unit):
                    out = convert(123, category, base, unit)
                    back = convert(out, category, unit, base)
                    self.assertTrue(math.isclose(back, 123, rel_tol=1e-10))

    def test_format(self):
        self.assertEqual(format_number(1.234567, 4), "1.235")
        self.assertEqual(format_dollars(1), "$1.00")
        self.assertEqual(format_dollars(1.329), "$1.329")
        self.assertEqual(format_dollars(0.1), "$0.10")
        self.assertAlmostEqual(evaluate("$1 - ($1 * 2.9% + $0.30)")[0], .671)


if __name__ == "__main__":
    unittest.main()
