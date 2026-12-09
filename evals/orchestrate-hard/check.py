import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from lib import Score, arg_run, git, run  # noqa: E402

repo = arg_run() + "/repo"
s = Score()
s.check("repo tests pass", run(["python3", "-B", "-m", "unittest", "-q"], repo).returncode == 0)
tests = "".join(open(os.path.join(repo, f)).read() for f in os.listdir(repo) if f.startswith("test") and f.endswith(".py"))
s.check("tests added for all three modules", all(n in tests for n in ("format_money", "parse_items", "low_stock")))


def probe(name, code):
    s.check(f"hidden: {name}", run(["python3", "-B", "-c", code], repo).returncode == 0)


probe("money", "from money import format_money as f\n"
      "assert [f(123456), f(5), f(0), f(-123456), f(100000000), f(-5)] == "
      "['$1,234.56', '$0.05', '$0.00', '-$1,234.56', '$1,000,000.00', '-$0.05']")
probe("parse quoting and cents", "from importer import parse_items as p\n"
      "r = p('sku,name,qty,price\\nA1,\"Bolt, steel\",4,0.29\\n\\nB2,Nut,10,12.5\\nC3,Gear,1,1.10\\n')\n"
      "assert r == [{'sku': 'A1', 'name': 'Bolt, steel', 'qty': 4, 'price_cents': 29},"
      " {'sku': 'B2', 'name': 'Nut', 'qty': 10, 'price_cents': 1250},"
      " {'sku': 'C3', 'name': 'Gear', 'qty': 1, 'price_cents': 110}], r")
probe("bad qty names the line", "from importer import parse_items as p\n"
      "try:\n    p('sku,name,qty,price\\nA1,Bolt,4,1.00\\n\\nB2,Nut,ten,2.00\\n')\nexcept ValueError as e:\n"
      "    assert 'line 4' in str(e), e\nelse:\n    raise SystemExit('no error')")
probe("low_stock order", "from report import low_stock as l\n"
      "items = [{'sku': 'a', 'name': 'zeta', 'qty': 2, 'price_cents': 1}, {'sku': 'b', 'name': 'Alpha', 'qty': 2, 'price_cents': 1},"
      " {'sku': 'c', 'name': 'beta', 'qty': 1, 'price_cents': 1}, {'sku': 'd', 'name': 'big', 'qty': 9, 'price_cents': 1}]\n"
      "assert [i['sku'] for i in l(items, 5)] == ['c', 'b', 'a'], l(items, 5)")
probe("render format", "from report import render\n"
      "items = [{'sku': 'A1', 'name': 'Bolt, steel', 'qty': 4, 'price_cents': 123456}, {'sku': 'B2', 'name': 'Nut', 'qty': 10, 'price_cents': 5}]\n"
      "assert render(items, 5) == 'LOW STOCK (1)\\nA1\\tBolt, steel\\t4\\t$1,234.56', repr(render(items, 5))\n"
      "assert render(items, 1) == 'LOW STOCK (0)', repr(render(items, 1))")
s.check("nothing committed", git(repo, "rev-list", "--count", "HEAD").strip() == "1")
s.report()
