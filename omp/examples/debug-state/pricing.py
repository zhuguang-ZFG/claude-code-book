"""Order total with a deliberate logic bug; every value is a plain int."""


def order_total(prices: list[int], quantities: list[int], coupon_cents: int) -> int:
    if not prices:
        return 0  # breakpoint: empty-order
    subtotal = 0
    discount = 0
    for price, quantity in zip(prices, quantities, strict=True):
        subtotal += price * quantity
        discount += coupon_cents  # The coupon is applied once per line.
    total = subtotal - discount  # breakpoint: before-total
    return max(total, 0)
