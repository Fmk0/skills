# Low-stock report

Implement the three modules below. Stdlib only. `python3 -m unittest` runs the tests; add tests for what you build.

## 1. `money.py`: `format_money(cents: int) -> str`

- Dollars with a thousands separator and exactly two decimals: `123456` → `$1,234.56`, `5` → `$0.05`, `0` → `$0.00`.
- Negative amounts put the sign before the dollar sign: `-123456` → `-$1,234.56`.

## 2. `importer.py`: `parse_items(text: str) -> list[dict]`

- `text` is CSV with the header `sku,name,qty,price`. Each row becomes `{"sku": str, "name": str, "qty": int, "price_cents": int}`.
- Names may be quoted and may contain commas: `A1,"Bolt, steel",4,0.29`.
- Prices are decimal strings converted to integer cents without float error: `0.29` → `29`, `12.5` → `1250`.
- Blank lines are ignored.
- A row whose `qty` is not an integer raises `ValueError` whose message contains `line N`, where N is the 1-based line number in `text` (the header is line 1).

## 3. `report.py`: `low_stock(items, threshold)` and `render(items, threshold) -> str`

- `low_stock` returns the items with `qty < threshold`, sorted by `qty` ascending, then by name case-insensitively.
- `render` returns the header `LOW STOCK (<count>)`, then one line per low-stock item: `<sku>\t<name>\t<qty>\t<format_money(price_cents)>`, joined with `\n`, with no trailing newline.
