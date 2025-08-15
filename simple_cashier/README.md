# Simple Cashier (CLI)

A minimal Python command-line cashier app. It supports a small product catalog, interactive and non-interactive item entry, discount and tax handling, and receipt saving to the `receipts/` directory.

## Quick start

- List products:

```bash
python3 cashier.py --list
```

- Add items non-interactively and print a receipt (2 Apples and 1 Bread), applying 10% discount and 8% tax:

```bash
python3 cashier.py --add A1:2 --add B1 --discount 10% --tax 8 --save
```

- Interactive mode (default if no `--add` is provided):

```bash
python3 cashier.py --interactive
```

## Catalog

By default, the app ships with a small built-in catalog:

- A1: Apple - $0.99
- B2: Banana - $0.59
- M1: Milk - $2.49
- B1: Bread - $1.99
- E1: Eggs - $3.99

You can provide your own catalog with `--catalog path/to/catalog.json`.
The file should contain a JSON array of objects `{ "code": string, "name": string, "price": number }`.

Example:

```json
[
  { "code": "C1", "name": "Coffee", "price": 4.25 },
  { "code": "T1", "name": "Tea", "price": 2.10 }
]
```

## Notes

- Discount examples: `--discount 2.50` or `--discount 10%`
- Tax is a percentage, e.g., `--tax 8.25`
- Receipts are saved into `receipts/receipt-YYYYmmdd-HHMMSS.txt` by default. Use `--receipt-name` to override.