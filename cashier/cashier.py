#!/usr/bin/env python3

from __future__ import annotations

import argparse
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP, getcontext
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Tuple

# Configure Decimal for currency math
getcontext().prec = 28
TWOPLACES = Decimal("0.01")


def to_money(amount: Decimal) -> Decimal:
	return amount.quantize(TWOPLACES, rounding=ROUND_HALF_UP)


def format_currency(amount: Decimal) -> str:
	return f"${amount:.2f}"


@dataclass(frozen=True)
class Product:
	code: str
	name: str
	price: Decimal


class Catalog:
	def __init__(self, products_by_code: Dict[str, Product]) -> None:
		self.products_by_code = products_by_code

	@classmethod
	def from_dict(cls, raw: Dict[str, Dict[str, object]]) -> "Catalog":
		products: Dict[str, Product] = {}
		for code, info in raw.items():
			name = str(info["name"])  # type: ignore[index]
			price = Decimal(str(info["price"]))  # type: ignore[index]
			products[code] = Product(code=code, name=name, price=to_money(price))
		return cls(products)

	def get(self, code: str) -> Optional[Product]:
		return self.products_by_code.get(code)

	def list_all(self) -> List[Product]:
		return list(self.products_by_code.values())


class Cart:
	def __init__(self) -> None:
		self._code_to_quantity: Dict[str, int] = {}

	def add(self, code: str, quantity: int) -> None:
		if quantity <= 0:
			raise ValueError("Quantity must be positive")
		self._code_to_quantity[code] = self._code_to_quantity.get(code, 0) + quantity

	def update(self, code: str, quantity: int) -> None:
		if quantity <= 0:
			self.remove(code)
			return
		self._code_to_quantity[code] = quantity

	def remove(self, code: str) -> None:
		self._code_to_quantity.pop(code, None)

	def clear(self) -> None:
		self._code_to_quantity.clear()

	def is_empty(self) -> bool:
		return len(self._code_to_quantity) == 0

	def iter_items(self) -> Iterable[Tuple[str, int]]:
		for code, quantity in self._code_to_quantity.items():
			yield code, quantity


class Cashier:
	def __init__(self, catalog: Catalog, sales_tax_rate: Decimal = Decimal("0.07")) -> None:
		self.catalog = catalog
		self.sales_tax_rate = sales_tax_rate
		self.cart = Cart()

	def compute_subtotal(self) -> Decimal:
		subtotal = Decimal("0")
		for code, quantity in self.cart.iter_items():
			product = self.catalog.get(code)
			if product is None:
				# Skip unknown products silently (should not happen in normal flow)
				continue
			subtotal += product.price * quantity
		return to_money(subtotal)

	def compute_tax(self, subtotal: Decimal) -> Decimal:
		return to_money(subtotal * self.sales_tax_rate)

	def compute_totals(self) -> Tuple[Decimal, Decimal, Decimal]:
		subtotal = self.compute_subtotal()
		tax = self.compute_tax(subtotal)
		total = to_money(subtotal + tax)
		return subtotal, tax, total

	def generate_receipt(self, payment: Decimal, change: Decimal) -> str:
		lines: List[str] = []
		lines.append("=" * 42)
		lines.append("Simple Cashier Receipt")
		lines.append(datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
		lines.append("-" * 42)
		lines.append(f"{'Item':20} {'Qty':>3} {'Price':>8} {'Total':>9}")
		lines.append("-" * 42)
		for code, quantity in self.cart.iter_items():
			product = self.catalog.get(code)
			if product is None:
				continue
			line_total = to_money(product.price * quantity)
			lines.append(f"{product.name[:20]:20} {quantity:>3} {format_currency(product.price):>8} {format_currency(line_total):>9}")
		subtotal, tax, total = self.compute_totals()
		lines.append("-" * 42)
		lines.append(f"{'Subtotal':>31} {format_currency(subtotal):>9}")
		lines.append(f"{'Tax':>31} {format_currency(tax):>9}")
		lines.append(f"{'Total':>31} {format_currency(total):>9}")
		lines.append(f"{'Paid':>31} {format_currency(payment):>9}")
		lines.append(f"{'Change':>31} {format_currency(change):>9}")
		lines.append("=" * 42)
		return "\n".join(lines)

	def save_receipt(self, receipt_text: str) -> Path:
		receipts_dir = Path(__file__).parent / "receipts"
		receipts_dir.mkdir(parents=True, exist_ok=True)
		filename = datetime.now().strftime("receipt-%Y%m%d-%H%M%S.txt")
		path = receipts_dir / filename
		path.write_text(receipt_text, encoding="utf-8")
		return path

	def finalize_sale(self, payment: Decimal) -> Tuple[Decimal, Decimal, Path]:
		_, _, total = self.compute_totals()
		if payment < total:
			raise ValueError("Payment is less than total amount due")
		change = to_money(payment - total)
		receipt_text = self.generate_receipt(payment=payment, change=change)
		path = self.save_receipt(receipt_text)
		self.cart.clear()
		return total, change, path


DEFAULT_CATALOG = Catalog.from_dict(
	{
		"1001": {"name": "Apple", "price": 0.50},
		"1002": {"name": "Banana", "price": 0.30},
		"1003": {"name": "Milk 1L", "price": 1.79},
		"1004": {"name": "Bread", "price": 2.49},
		"1005": {"name": "Eggs (12)", "price": 3.19},
	}
)


def print_products(catalog: Catalog) -> None:
	print("Available products:")
	print("Code   Name                 Price")
	print("-----  --------------------  -------")
	for product in catalog.list_all():
		print(f"{product.code:5}  {product.name[:20]:20}  {format_currency(product.price):>7}")


def print_cart(cashier: Cashier) -> None:
	if cashier.cart.is_empty():
		print("Cart is empty.")
		return
	print("Current cart:")
	print(f"{'Item':20} {'Qty':>3} {'Price':>8} {'Total':>9}")
	for code, quantity in cashier.cart.iter_items():
		product = cashier.catalog.get(code)
		if product is None:
			continue
		line_total = to_money(product.price * quantity)
		print(f"{product.name[:20]:20} {quantity:>3} {format_currency(product.price):>8} {format_currency(line_total):>9}")
	subtotal, tax, total = cashier.compute_totals()
	print("-" * 42)
	print(f"{'Subtotal':>31} {format_currency(subtotal):>9}")
	print(f"{'Tax':>31} {format_currency(tax):>9}")
	print(f"{'Total':>31} {format_currency(total):>9}")


def run_interactive() -> None:
	catalog = DEFAULT_CATALOG
	cashier = Cashier(catalog)
	menu = (
		"\n"  # leading newline for readability
		"1) List products\n"
		"2) Add item to cart\n"
		"3) Remove item from cart\n"
		"4) View cart\n"
		"5) Checkout\n"
		"6) Clear cart\n"
		"7) Exit\n"
	)
	while True:
		print(menu)
		choice = input("Choose an option (1-7): ").strip()
		if choice == "1":
			print_products(catalog)
		elif choice == "2":
			code = input("Enter product code: ").strip()
			product = catalog.get(code)
			if product is None:
				print("Unknown product code.")
				continue
			qty_str = input("Enter quantity: ").strip()
			try:
				qty = int(qty_str)
				if qty <= 0:
					raise ValueError
				cashier.cart.add(code, qty)
				print(f"Added {qty} x {product.name}.")
			except ValueError:
				print("Invalid quantity. Please enter a positive integer.")
		elif choice == "3":
			code = input("Enter product code to remove: ").strip()
			if cashier.catalog.get(code) is None:
				print("Unknown product code.")
				continue
			cashier.cart.remove(code)
			print("Removed from cart (if present).")
		elif choice == "4":
			print_cart(cashier)
		elif choice == "5":
			if cashier.cart.is_empty():
				print("Cart is empty. Add items before checkout.")
				continue
			_, _, total = cashier.compute_totals()
			print_cart(cashier)
			while True:
				paid_str = input(f"Enter payment amount (total {format_currency(total)}): ").strip()
				try:
					paid = to_money(Decimal(paid_str))
					if paid < total:
						print("Payment is less than total. Please enter a sufficient amount.")
						continue
					total_paid, change, receipt_path = cashier.finalize_sale(paid)
					print(f"Payment accepted. Change: {format_currency(change)}")
					print("Receipt saved to:", receipt_path)
					break
				except Exception as exc:  # noqa: BLE001
					print("Invalid input:", exc)
		elif choice == "6":
			cashier.cart.clear()
			print("Cart cleared.")
		elif choice == "7":
			print("Goodbye!")
			return
		else:
			print("Invalid choice. Please choose 1-7.")


def run_demo() -> None:
	catalog = DEFAULT_CATALOG
	cashier = Cashier(catalog)
	# Demo actions
	cashier.cart.add("1001", 2)  # 2 Apples
	cashier.cart.add("1003", 1)  # 1 Milk
	cashier.cart.add("1004", 1)  # 1 Bread
	print_cart(cashier)
	_, _, total = cashier.compute_totals()
	payment = to_money(total + Decimal("5.00"))  # Pay with extra to show change
	total_paid, change, receipt_path = cashier.finalize_sale(payment)
	print("\nCheckout complete.")
	print("Total:", format_currency(total_paid))
	print("Paid:", format_currency(payment))
	print("Change:", format_currency(change))
	print("Receipt saved to:", receipt_path)


def main(argv: Optional[List[str]] = None) -> int:
	parser = argparse.ArgumentParser(description="Simple CLI Cashier")
	parser.add_argument("--demo", action="store_true", help="Run a non-interactive demo sale")
	args = parser.parse_args(argv)
	if args.demo:
		run_demo()
		return 0
	run_interactive()
	return 0


if __name__ == "__main__":
	raise SystemExit(main())