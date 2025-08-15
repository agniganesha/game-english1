#!/usr/bin/env python3

import argparse
import json
import os
import sys
from dataclasses import dataclass
from datetime import datetime
from typing import Dict, List, Optional, Tuple


@dataclass(frozen=True)
class Product:
    code: str
    name: str
    price: float


@dataclass
class CartItem:
    product: Product
    quantity: int


class Catalog:
    def __init__(self, products_by_code: Dict[str, Product]):
        self._products_by_code = {code.upper(): p for code, p in products_by_code.items()}

    @staticmethod
    def from_default() -> "Catalog":
        default_products = {
            "A1": Product(code="A1", name="Apple", price=0.99),
            "B2": Product(code="B2", name="Banana", price=0.59),
            "M1": Product(code="M1", name="Milk", price=2.49),
            "B1": Product(code="B1", name="Bread", price=1.99),
            "E1": Product(code="E1", name="Eggs", price=3.99),
        }
        return Catalog(default_products)

    @staticmethod
    def from_json_file(path: str) -> "Catalog":
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        products: Dict[str, Product] = {}
        for entry in data:
            code = str(entry["code"]).upper()
            products[code] = Product(code=code, name=str(entry["name"]), price=float(entry["price"]))
        return Catalog(products)

    def list_products(self) -> List[Product]:
        return [self._products_by_code[key] for key in sorted(self._products_by_code.keys())]

    def get(self, code: str) -> Optional[Product]:
        return self._products_by_code.get(code.upper())


class Cart:
    def __init__(self):
        self._items_by_code: Dict[str, CartItem] = {}

    def add_item(self, product: Product, quantity: int = 1) -> None:
        if quantity <= 0:
            return
        key = product.code.upper()
        if key in self._items_by_code:
            self._items_by_code[key].quantity += quantity
        else:
            self._items_by_code[key] = CartItem(product=product, quantity=quantity)

    def items(self) -> List[CartItem]:
        return [self._items_by_code[key] for key in sorted(self._items_by_code.keys())]

    def subtotal(self) -> float:
        return sum(item.product.price * item.quantity for item in self.items())


@dataclass
class Discount:
    percent: Optional[float] = None  # e.g., 10.0 for 10%
    amount: Optional[float] = None   # e.g., 2.50 for $2.50 off

    def compute_amount(self, base_amount: float) -> float:
        if self.amount is not None and self.amount > 0:
            return min(self.amount, max(0.0, base_amount))
        if self.percent is not None and self.percent > 0:
            return max(0.0, base_amount * (self.percent / 100.0))
        return 0.0


@dataclass
class Totals:
    subtotal: float
    discount_amount: float
    taxable_amount: float
    tax_amount: float
    grand_total: float


def parse_add_items(values: List[str]) -> List[Tuple[str, int]]:
    parsed: List[Tuple[str, int]] = []
    for value in values:
        value = value.strip()
        if not value:
            continue
        if ":" in value:
            code_part, qty_part = value.split(":", 1)
            code = code_part.strip()
            try:
                qty = int(qty_part.strip())
            except ValueError:
                raise ValueError(f"Invalid quantity in '{value}'. Expected an integer after ':'")
        else:
            code = value
            qty = 1
        if qty <= 0:
            raise ValueError(f"Quantity must be positive in '{value}'")
        parsed.append((code, qty))
    return parsed


def parse_discount(text: Optional[str]) -> Discount:
    if text is None or text.strip() == "":
        return Discount()
    text = text.strip()
    if text.endswith("%"):
        try:
            pct = float(text[:-1])
        except ValueError:
            raise ValueError("Invalid percent discount. Use forms like '10%' ")
        if pct < 0:
            raise ValueError("Discount percent cannot be negative")
        return Discount(percent=pct)
    try:
        amount = float(text)
    except ValueError:
        raise ValueError("Invalid discount amount. Use a number like '2.50' or percent like '10%'")
    if amount < 0:
        raise ValueError("Discount amount cannot be negative")
    return Discount(amount=amount)


def calculate_totals(cart: Cart, tax_rate_percent: float, discount: Discount) -> Totals:
    subtotal = round_currency(cart.subtotal())
    discount_amount = round_currency(discount.compute_amount(subtotal))
    taxable_amount = max(0.0, subtotal - discount_amount)
    tax_amount = round_currency(taxable_amount * (max(0.0, tax_rate_percent) / 100.0))
    grand_total = round_currency(taxable_amount + tax_amount)
    return Totals(
        subtotal=subtotal,
        discount_amount=discount_amount,
        taxable_amount=taxable_amount,
        tax_amount=tax_amount,
        grand_total=grand_total,
    )


def round_currency(value: float) -> float:
    return float(f"{value:.2f}")


def format_money(value: float, currency_symbol: str = "$") -> str:
    return f"{currency_symbol}{value:,.2f}"


def print_catalog(catalog: Catalog) -> None:
    print("Available products:")
    print("CODE  NAME        PRICE")
    print("----  ----------  ------")
    for p in catalog.list_products():
        print(f"{p.code:<4}  {p.name:<10}  {format_money(p.price)}")


def render_receipt(cart: Cart, totals: Totals, currency_symbol: str) -> str:
    lines: List[str] = []
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    lines.append("Simple Cashier Receipt")
    lines.append(f"Date: {timestamp}")
    lines.append("")
    lines.append("Items:")
    lines.append("QTY  CODE  NAME        UNIT     LINE TOTAL")
    lines.append("---  ----  ----------  -------  ----------")
    for item in cart.items():
        line_total = round_currency(item.product.price * item.quantity)
        lines.append(
            f"{item.quantity:>3}  {item.product.code:<4}  {item.product.name:<10}  "
            f"{format_money(item.product.price, currency_symbol):>7}  "
            f"{format_money(line_total, currency_symbol):>10}"
        )
    lines.append("")
    lines.append(f"Subtotal:        {format_money(totals.subtotal, currency_symbol)}")
    if totals.discount_amount > 0:
        lines.append(f"Discount:       -{format_money(totals.discount_amount, currency_symbol)}")
    lines.append(f"Taxable Amount:  {format_money(totals.taxable_amount, currency_symbol)}")
    lines.append(f"Tax:             {format_money(totals.tax_amount, currency_symbol)}")
    lines.append("----------------------------------------")
    lines.append(f"Grand Total:     {format_money(totals.grand_total, currency_symbol)}")
    return "\n".join(lines)


def save_receipt(text: str, directory: str, name_hint: Optional[str] = None) -> str:
    os.makedirs(directory, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    filename = name_hint if name_hint else f"receipt-{timestamp}.txt"
    path = os.path.join(directory, filename)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text + "\n")
    return path


def interactive_session(catalog: Catalog) -> None:
    print_catalog(catalog)
    print("")
    print("Enter items (format: CODE[:QTY]), one per line. Type 'done' when finished.")

    cart = Cart()
    while True:
        raw = input("> ").strip()
        if raw.lower() in {"done", "q", "quit", "exit"}:
            break
        if not raw:
            continue
        try:
            pairs = parse_add_items([raw])
        except ValueError as e:
            print(f"Error: {e}")
            continue
        code, qty = pairs[0]
        product = catalog.get(code)
        if not product:
            print(f"Unknown code '{code}'. Try again.")
            continue
        cart.add_item(product, qty)
        print(f"Added {qty} x {product.name} @ {format_money(product.price)}")

    if not cart.items():
        print("Cart is empty. Nothing to do.")
        return

    # Discount
    while True:
        discount_text = input("Discount (e.g., 10% or 2.50). Leave blank for none: ").strip()
        try:
            discount = parse_discount(discount_text if discount_text else None)
            break
        except ValueError as e:
            print(f"Error: {e}")

    # Tax
    while True:
        tax_text = input("Tax rate percent (e.g., 8.25). Leave blank for 0: ").strip()
        if tax_text == "":
            tax_rate = 0.0
            break
        try:
            tax_rate = float(tax_text)
            if tax_rate < 0:
                print("Tax rate cannot be negative.")
                continue
            break
        except ValueError:
            print("Please enter a valid number.")

    totals = calculate_totals(cart, tax_rate, discount)
    receipt = render_receipt(cart, totals, currency_symbol="$")
    print("")
    print(receipt)
    print("")

    while True:
        save_answer = input("Save receipt to file? [y/N]: ").strip().lower()
        if save_answer in {"y", "yes"}:
            saved_path = save_receipt(receipt, directory=os.path.join(os.path.dirname(__file__), "receipts"))
            print(f"Saved: {saved_path}")
            break
        if save_answer in {"n", "no", ""}:
            break
        print("Please answer 'y' or 'n'.")


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="simple-cashier",
        description="A simple cashier CLI for adding items, applying discounts/tax, and printing/saving receipts.",
    )
    parser.add_argument("--catalog", type=str, default=None, help="Path to catalog JSON file (list of {code,name,price}).")
    parser.add_argument("--list", action="store_true", help="List products and exit.")
    parser.add_argument("--add", action="append", default=[], metavar="CODE[:QTY]", help="Add an item by code, optionally with quantity (repeatable).")
    parser.add_argument("--discount", type=str, default=None, help="Discount as amount (e.g., 2.50) or percent (e.g., 10%).")
    parser.add_argument("--tax", type=float, default=0.0, help="Tax rate percent (e.g., 8.25)")
    parser.add_argument("--currency", type=str, default="$", help="Currency symbol for display (default '$').")
    parser.add_argument("--save", action="store_true", help="Save the receipt to the receipts directory.")
    parser.add_argument("--receipt-name", type=str, default=None, help="Optional file name for the saved receipt.")
    parser.add_argument("--interactive", action="store_true", help="Force interactive mode (default if no --add given).")
    return parser


def load_catalog(catalog_path: Optional[str]) -> Catalog:
    if catalog_path:
        if not os.path.exists(catalog_path):
            print(f"Catalog file not found: {catalog_path}", file=sys.stderr)
            sys.exit(1)
        try:
            return Catalog.from_json_file(catalog_path)
        except Exception as e:
            print(f"Failed to load catalog JSON: {e}", file=sys.stderr)
            sys.exit(1)
    return Catalog.from_default()


def non_interactive_flow(args: argparse.Namespace, catalog: Catalog) -> int:
    if args.list:
        print_catalog(catalog)
        return 0

    if not args.add and not args.interactive:
        # No items provided, fall back to interactive experience
        interactive_session(catalog)
        return 0

    if args.interactive:
        interactive_session(catalog)
        return 0

    try:
        pairs = parse_add_items(args.add)
    except ValueError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 2

    cart = Cart()
    for code, qty in pairs:
        product = catalog.get(code)
        if not product:
            print(f"Unknown product code: {code}", file=sys.stderr)
            return 3
        cart.add_item(product, qty)

    discount: Discount
    try:
        discount = parse_discount(args.discount)
    except ValueError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 4

    if args.tax is None or args.tax < 0:
        print("Tax rate cannot be negative.", file=sys.stderr)
        return 5

    totals = calculate_totals(cart, args.tax, discount)
    receipt_text = render_receipt(cart, totals, currency_symbol=args.currency)
    print(receipt_text)

    if args.save:
        receipts_dir = os.path.join(os.path.dirname(__file__), "receipts")
        path = save_receipt(receipt_text, receipts_dir, name_hint=args["receipt_name"] if isinstance(args, dict) and "receipt_name" in args else args.receipt_name)
        print(f"Saved: {path}")

    return 0


def main() -> int:
    parser = build_arg_parser()
    args = parser.parse_args()

    catalog = load_catalog(args.catalog)

    if args.list:
        print_catalog(catalog)
        return 0

    return non_interactive_flow(args, catalog)


if __name__ == "__main__":
    sys.exit(main())