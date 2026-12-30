import sqlite3
import tempfile
import unittest
from datetime import date
from decimal import Decimal as D
from pathlib import Path

from orbit.dates import FIRST, LAST, Cursor, distance, duration, links, parse_day, shift_months
from orbit.files import note_texts, palette, pretty, read_text, write_text
from orbit.maths import MathError, display, evaluate, formula, variables
from orbit.series import Trace, csv_text, read_csv
from orbit.store import Store
from orbit.units import FACTORS, convert


class CalendarTests(unittest.TestCase):
    def test_example(self):
        a, b = date(1990, 7, 27), date(2040, 7, 27)
        self.assertEqual(a.weekday(), 4)
        self.assertEqual(b.weekday(), 4)
        self.assertEqual((b - a).days, 18263)
        self.assertEqual(distance(a, b), (50, 0, 0))

    def test_clamp_then_recover(self):
        c = Cursor(date(2096, 2, 29))
        c.turn(48)
        self.assertEqual(c.day, date(2100, 2, 28))
        c.turn(48)
        self.assertEqual(c.day, date(2104, 2, 29))
        c.select(date(2023, 1, 31))
        c.turn(1)
        self.assertEqual(c.day.day, 28)
        c.turn(1)
        self.assertEqual(c.day.day, 31)

    def test_endpoints(self):
        c = Cursor(FIRST)
        c.turn(-1)
        c.move(-1)
        self.assertEqual(c.day, FIRST)
        c.select(LAST)
        c.turn(12)
        c.move(1)
        self.assertEqual(c.day, LAST)

    def test_centuries(self):
        self.assertEqual(parse_day("2000-02-29"), date(2000, 2, 29))
        for invalid in ("1900-02-29", "2100-02-29", "2401-01-01", "2024-W32-4", "20241201"):
            with self.assertRaises(ValueError):
                parse_day(invalid)

    def test_distances(self):
        for year in range(1600, 2400):
            a = date(year, 1, 31)
            b = date(year + 1, 3, 1)
            y, m, d = distance(b, a)
            self.assertEqual(shift_months(a, y * 12 + m).toordinal() + d, b.toordinal())
            self.assertEqual((y, m, d), (1, 1, 1))

    def test_tags(self):
        self.assertEqual(
            links("here @2024-02-29 @2024-02-29 @2019-02-29 @1999-11-121"), {date(2024, 2, 29)}
        )

    def test_overnight(self):
        self.assertEqual(duration(81000, 22500), 27900)
        self.assertEqual(duration(86399, 1, 2), 172802)
        self.assertEqual(duration(0, 0), 0)


class CalculatorTests(unittest.TestCase):
    def test_inverse_trig_checks_decimal_domain_before_rounding(self):
        for name in ("asin", "acos"):
            for value in ("1.00000000000000001", "-1.00000000000000001"):
                with self.subTest(name=name, value=value), self.assertRaises(MathError):
                    evaluate(f"{name}({value})")
        self.assertEqual(evaluate("asin(-1)"), -90)
        self.assertEqual(evaluate("acos(1)"), 0)
        self.assertGreater(evaluate("atan(2)"), 0)

    def test_precedence(self):
        for text, v in [
            ("1+2×3", 7),
            ("-2^2", -4),
            ("(-2)^2", 4),
            ("3!", 6),
            ("2^3^2", 512),
            ("2^-2", D(".25")),
            ("sqrt(16)÷2", 2),
            ("125×8%", 10),
            ("0.1+0.2", D(".3")),
            ("1e-5+2E-5", D(".00003")),
        ]:
            with self.subTest(text=text):
                self.assertEqual(evaluate(text), v)

    def test_functions(self):
        for text, expected in [
            ("sin(30)", 0.5),
            ("cos(90)", 0),
            ("tan(45)", 1),
            ("asin(1)", 90),
            ("ln(e)", 1),
            ("log(100)", 2),
        ]:
            self.assertAlmostEqual(float(evaluate(text)), expected)
        self.assertEqual(evaluate("cos(π)", degrees=False), -1)

    def test_bad_input(self):
        for text in [
            "(",
            "2 3",
            "tan(90)",
            "1/0",
            "sqrt(-1)",
            "ln(0)",
            "x()",
            "4^1000000",
            "(-2)^.5",
            "--",
            "sqrt",
            "2.3.4",
            "1e999",
            "999999999!",
            "2+",
            "-1 + (0",
            "(" * 90 + "1" + ")" * 90,
        ]:
            with self.subTest(text=text):
                with self.assertRaises(MathError):
                    evaluate(text)

    def test_variables(self):
        self.assertEqual(variables("w*h/(tile_h*tile_w)+w+1e6+sin(90)"), ["w", "h", "tile_h", "tile_w"])
        self.assertEqual(evaluate("side^2", {"side": -5}), 25)
        self.assertEqual(display(D("4.0000")), "4")
        self.assertEqual(display(D("1e-100")), "1e-100")
        with self.assertRaises(MathError):
            evaluate("3+x")
        with self.assertRaises(MathError):
            formula({"name": "Bad", "version": 1, "expression": "w+h", "values": [3]})

    def test_conversion(self):
        self.assertEqual(convert("Temperature", 32, "°F", "°C"), 0)
        self.assertEqual(convert("Temperature", 0, "K", "°C"), D("-273.15"))
        self.assertEqual(convert("Length", 1, "mi", "ft"), 5280)
        self.assertEqual(convert("Data", 1, "MiB", "B"), 1048576)
        for kind, options in FACTORS.items():
            for src in options:
                for dst in options:
                    self.assertAlmostEqual(
                        float(convert(kind, convert(kind, "12.34", src, dst), dst, src)), 12.34
                    )


class DataTests(unittest.TestCase):
    def setUp(self):
        self.raw = b"date,value\n2020-01-01,10.5\n2020-01-05,21\n2020-01-07,0\n"
        self.rows = read_csv(self.raw)

    def test_csv(self):
        self.assertEqual(read_csv(csv_text(self.rows).encode()), self.rows)
        self.assertEqual(read_csv(b"\xef\xbb\xbf" + self.raw), self.rows)
        for bad in [
            b"bad",
            b"2020-02-30,3",
            b"2020-02-29,NaN",
            b"2025-01-05,1,000",
            self.raw + b"2020-01-01,42",
            b"",
            b"2020-02-29,Infinity",
        ]:
            with self.assertRaises(ValueError):
                read_csv(bad)

    def test_sparse(self):
        trace = Trace(self.rows)
        diff = trace.compare(date(2020, 1, 3), date(2020, 1, 6))
        self.assertEqual(diff.start, date(2020, 1, 1))
        self.assertEqual(diff.end, date(2020, 1, 5))
        self.assertEqual(diff.percent, 100)
        self.assertIsNone(trace.compare(FIRST, LAST))
        self.assertIsNone(trace.compare(LAST, date(2020, 1, 1)).percent)

    def test_peaks(self):
        points = [(date.fromordinal(FIRST.toordinal() + i), D(int(i == 101))) for i in range(2000)]
        result = Trace(points).outline(40)
        self.assertIn(points[101], result)
        self.assertEqual(result[-1], points[-1])
        self.assertLess(len(result), 90)

    def test_atomic_series(self):
        s = Store(":memory:")
        self.addCleanup(s.close)
        k = s.create_series("Height", "cm", points=self.rows)
        with self.assertRaises(sqlite3.IntegrityError):
            s.replace_series(k, self.rows + self.rows)
        self.assertEqual(s.trace(k).points, tuple(self.rows))
        s.observe(k, FIRST, D("0.1"))
        self.assertEqual(s.trace(k).at(FIRST), (FIRST, D("0.1")))
        s.remove_series(k)
        self.assertEqual(s.trace(k).points, ())

    def test_notes(self):
        s = Store(":memory:")
        self.addCleanup(s.close)
        n = s.save_note(None, "Test @2000-01-05")
        self.assertEqual(s.marks(), {date(2000, 1, 5): 1})
        s.save_note(n, "Updated @2000-01-06")
        self.assertEqual(s.marks(), {date(2000, 1, 6): 1})
        s.flag(n, "deleted", True)
        self.assertEqual(s.marks(), {})
        s.flag(n, "deleted", False)
        self.assertEqual(s.notes("update")[0]["id"], n)
        self.assertEqual(s.merge_notes(["New", "New", "Updated @2000-01-06"]), 1)
        self.assertEqual(len(s.notes()), 2)
        s.flag(n, "deleted", True)
        s.erase(n)
        self.assertEqual(len(s.notes(deleted=True)), 0)

    def test_snapshot(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            s = Store(root / "test.db")
            s.set("mode", True)
            s.save_note(None, "جبل")
            s.backup(root / "copy.db")
            with self.assertRaises(ValueError):
                s.backup(root / "copy.db")
            s.close()
            backup = Store(root / "copy.db")
            self.assertTrue(backup.get("mode"))
            self.assertEqual(backup.notes()[0]["body"], "جبل")
            backup.close()

    def test_transfer(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "palette.json"
            write_text(path, pretty(accent="#0033ff"))
            self.assertEqual(palette(read_text(path)), "#0033FF")
            with self.assertRaises(ValueError):
                palette(pretty(accent="blue"))
        self.assertEqual(note_texts(pretty(notes=["🌙"])), ["🌙"])

    def test_formula_and_tape(self):
        s = Store(":memory:")
        self.addCleanup(s.close)
        data = dict(version=1, name="Area", expression="a*b", values=[2, 4])
        k = s.save_formula(None, data)
        self.assertEqual(s.formulas()[k]["values"], ["2", "4"])
        for i in range(110):
            s.calculate(str(i), str(i), True)
        self.assertEqual(len(s.tape()), 100)
        self.assertEqual(s.tape()[0]["result"], "109")
