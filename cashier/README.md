# Simple Cashier (CLI)

A small, runnable Python command-line cashier application with a built-in product catalog, shopping cart, sales tax, and receipt generation. Receipts are saved to the `receipts/` folder next to the script.

## Requirements
- Python 3.8+

## Quick start

- Run the non-interactive demo (safe for automated environments):

```bash
python3 /workspace/cashier/cashier.py --demo
```

- Start the interactive menu:

```bash
python3 /workspace/cashier/cashier.py
```

## Features
- Add/remove items by product code
- View cart with line totals, subtotal, tax, total
- Checkout with payment and change calculation
- Saves a plain-text receipt with timestamp

## Default catalog
- 1001: Apple ($0.50)
- 1002: Banana ($0.30)
- 1003: Milk 1L ($1.79)
- 1004: Bread ($2.49)
- 1005: Eggs (12) ($3.19)

## Notes
- Sales tax is set to 7% by default.
- Prices and calculations use Python `decimal.Decimal` for accurate currency math.