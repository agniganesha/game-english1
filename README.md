# Simple Cashier CLI

A small, zero-dependency Python program for entering items, calculating totals, and printing a receipt.

## Requirements
- Python 3.8+

## Quick start
Run the demo:

```bash
python3 /workspace/cashier.py --demo
```

Interactive mode:

```bash
python3 /workspace/cashier.py --store-name "My Shop" --currency "$" --tax 8.25
```
- You will be prompted to enter items (name, unit price, quantity, optional discount).
- Leave the item name empty to finish.
- If `--tax` is omitted, you'll be prompted for it.
- Provide `--no-cash` to skip cash/change lines on the receipt.

Save the receipt to a file:

```bash
python3 /workspace/cashier.py --demo --save /workspace/receipt.txt
```

## Options
- `--store-name`: Store name printed on receipt (default: Cashier)
- `--currency`: Currency symbol (default: $)
- `--tax`: Sales tax percent (e.g., 8.25)
- `--no-cash`: Do not prompt for or print cash/change lines
- `--save`: File path to save the receipt
- `--demo`: Run a sample transaction with fixed timestamp