#!/usr/bin/env python3

from __future__ import annotations

import argparse
import datetime as dt
import sys
from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class LineItem:
    name: str
    unit_price: float
    quantity: float
    discount_percent: float = 0.0

    def extended_price_before_discount(self) -> float:
        return self.unit_price * self.quantity

    def discount_amount(self) -> float:
        if self.discount_percent <= 0:
            return 0.0
        return self.extended_price_before_discount() * (self.discount_percent / 100.0)

    def extended_price_after_discount(self) -> float:
        return self.extended_price_before_discount() - self.discount_amount()


@dataclass
class Cart:
    items: List[LineItem] = field(default_factory=list)
    tax_percent: float = 0.0

    def add_item(self, item: LineItem) -> None:
        self.items.append(item)

    def subtotal_before_discounts(self) -> float:
        return sum(item.extended_price_before_discount() for item in self.items)

    def total_discounts(self) -> float:
        return sum(item.discount_amount() for item in self.items)

    def subtotal_after_discounts(self) -> float:
        return sum(item.extended_price_after_discount() for item in self.items)

    def tax_total(self) -> float:
        if self.tax_percent <= 0:
            return 0.0
        return self.subtotal_after_discounts() * (self.tax_percent / 100.0)

    def grand_total(self) -> float:
        return self.subtotal_after_discounts() + self.tax_total()


def format_money(value: float, currency_symbol: str) -> str:
    return f"{currency_symbol}{value:,.2f}"


def generate_receipt(
    cart: Cart,
    currency_symbol: str = "$",
    store_name: str = "Cashier",
    cash_received: Optional[float] = None,
    timestamp: Optional[dt.datetime] = None,
) -> str:
    if timestamp is None:
        timestamp = dt.datetime.now()

    line_width = 44
    header = [
        store_name.center(line_width),
        timestamp.strftime("%Y-%m-%d %H:%M:%S").center(line_width),
        "=" * line_width,
    ]

    body_lines: List[str] = []

    if not cart.items:
        body_lines.append("(no items)")
    else:
        for item in cart.items:
            name = item.name.strip()
            if not name:
                name = "(item)"
            left = f"{name} x{item.quantity:g} @ {format_money(item.unit_price, currency_symbol)}"
            right = format_money(item.extended_price_before_discount(), currency_symbol)
            body_lines.append(_align_left_right(left, right, line_width))
            if item.discount_percent > 0:
                d_left = f"  discount {item.discount_percent:.0f}%"
                d_right = f"- {format_money(item.discount_amount(), currency_symbol)}"
                body_lines.append(_align_left_right(d_left, d_right, line_width))
                n_left = "  line total"
                n_right = format_money(item.extended_price_after_discount(), currency_symbol)
                body_lines.append(_align_left_right(n_left, n_right, line_width))

    totals_lines = ["-" * line_width]
    subtotal_before = cart.subtotal_before_discounts()
    total_discounts = cart.total_discounts()
    subtotal_after = cart.subtotal_after_discounts()
    tax_total = cart.tax_total()
    grand_total = cart.grand_total()

    totals_lines.append(_align_left_right("SUBTOTAL", format_money(subtotal_before, currency_symbol), line_width))
    if total_discounts > 0:
        totals_lines.append(_align_left_right("DISCOUNTS", f"- {format_money(total_discounts, currency_symbol)}", line_width))
        totals_lines.append(_align_left_right("NET SUBTOTAL", format_money(subtotal_after, currency_symbol), line_width))
    if cart.tax_percent > 0:
        totals_lines.append(_align_left_right(f"TAX {cart.tax_percent:.2f}%", format_money(tax_total, currency_symbol), line_width))
    totals_lines.append(_align_left_right("TOTAL", format_money(grand_total, currency_symbol), line_width))

    payment_lines: List[str] = []
    if cash_received is not None:
        change_due = max(0.0, cash_received - grand_total)
        payment_lines.append("-" * line_width)
        payment_lines.append(_align_left_right("CASH", format_money(cash_received, currency_symbol), line_width))
        payment_lines.append(_align_left_right("CHANGE", format_money(change_due, currency_symbol), line_width))

    footer = [
        "=" * line_width,
        "Thank you for your purchase!".center(line_width),
    ]

    sections = header + body_lines + totals_lines + payment_lines + footer
    return "\n".join(sections)


def _align_left_right(left: str, right: str, width: int) -> str:
    left = left.rstrip()
    right = right.rstrip()
    available = max(1, width - len(right) - 1)
    left_truncated = left if len(left) <= available else left[: max(0, available - 3)] + "..."
    spaces = max(1, width - len(left_truncated) - len(right))
    return f"{left_truncated}{' ' * spaces}{right}"


def parse_float(input_str: str, *, allow_zero: bool = True, positive_only: bool = False) -> float:
    value = float(input_str)
    if not allow_zero and value == 0.0:
        raise ValueError("Value cannot be zero")
    if positive_only and value < 0.0:
        raise ValueError("Value must be non-negative")
    return value


def prompt_float(prompt: str, *, default: Optional[float] = None, allow_zero: bool = True, positive_only: bool = False) -> float:
    while True:
        raw = input(prompt).strip()
        if raw == "" and default is not None:
            return default
        try:
            return parse_float(raw, allow_zero=allow_zero, positive_only=positive_only)
        except ValueError:
            print("Please enter a valid number.")


def prompt_line_item() -> Optional[LineItem]:
    name = input("Item name (leave blank to finish): ").strip()
    if name == "":
        return None

    while True:
        try:
            unit_price = parse_float(input("  Unit price: ").strip(), positive_only=True)
            break
        except ValueError:
            print("  Please enter a valid non-negative number.")

    while True:
        try:
            quantity = parse_float(input("  Quantity: ").strip(), positive_only=True)
            break
        except ValueError:
            print("  Please enter a valid non-negative number.")

    discount_raw = input("  Discount percent (optional, default 0): ").strip()
    discount_percent = 0.0
    if discount_raw:
        try:
            discount_percent = parse_float(discount_raw, positive_only=True)
        except ValueError:
            print("  Invalid discount, using 0%.")
            discount_percent = 0.0

    return LineItem(name=name, unit_price=unit_price, quantity=quantity, discount_percent=discount_percent)


def run_interactive(args: argparse.Namespace) -> int:
    print(f"=== {args.store_name} ===")
    print("Enter your items. Leave name blank to finish.\n")

    cart = Cart(tax_percent=args.tax)
    while True:
        item = prompt_line_item()
        if item is None:
            break
        cart.add_item(item)

    if not cart.items:
        print("No items entered. Exiting.")
        return 0

    if args.tax is None:
        cart.tax_percent = prompt_float("Tax percent (default 0): ", default=0.0, positive_only=True)

    cash_received: Optional[float] = None
    if args.no_cash is False:
        while True:
            cash_input = input("Cash received (leave blank to skip): ").strip()
            if cash_input == "":
                cash_received = None
                break
            try:
                cash_received = parse_float(cash_input, positive_only=True)
                break
            except ValueError:
                print("Please enter a valid non-negative number or leave blank.")

    receipt_text = generate_receipt(
        cart,
        currency_symbol=args.currency,
        store_name=args.store_name,
        cash_received=cash_received,
    )

    print("\n" + receipt_text)

    if args.save:
        try:
            with open(args.save, "w", encoding="utf-8") as f:
                f.write(receipt_text + "\n")
            print(f"\nReceipt saved to: {args.save}")
        except OSError as exc:
            print(f"Failed to save receipt: {exc}")
            return 1

    return 0


def run_demo(args: argparse.Namespace) -> int:
    cart = Cart(tax_percent=args.tax if args.tax is not None else 8.25)
    cart.add_item(LineItem(name="Apples", unit_price=1.50, quantity=4))
    cart.add_item(LineItem(name="Bread", unit_price=2.25, quantity=2, discount_percent=10))
    cart.add_item(LineItem(name="Milk 2%", unit_price=3.15, quantity=1))

    cash_received = 20.0

    receipt_text = generate_receipt(
        cart,
        currency_symbol=args.currency,
        store_name=args.store_name,
        cash_received=cash_received,
        timestamp=dt.datetime(2025, 1, 1, 12, 0, 0),
    )

    print(receipt_text)

    if args.save:
        try:
            with open(args.save, "w", encoding="utf-8") as f:
                f.write(receipt_text + "\n")
            print(f"\nReceipt saved to: {args.save}")
        except OSError as exc:
            print(f"Failed to save receipt: {exc}")
            return 1

    return 0


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Simple cashier CLI")
    parser.add_argument("--currency", default="$", help="Currency symbol to use, default '$'")
    parser.add_argument("--store-name", default="Cashier", help="Store name printed on receipt")
    parser.add_argument("--tax", type=float, default=None, help="Sales tax percent (if not provided, interactive prompt will ask)")
    parser.add_argument("--save", help="Optional file path to save the receipt")
    parser.add_argument("--no-cash", action="store_true", help="Do not prompt for or print cash/change lines")
    parser.add_argument("--demo", action="store_true", help="Run demo with sample items and fixed timestamp")
    return parser


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_arg_parser()
    args = parser.parse_args(argv)

    if args.demo:
        return run_demo(args)
    return run_interactive(args)


if __name__ == "__main__":
    sys.exit(main())