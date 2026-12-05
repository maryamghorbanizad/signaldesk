"""Money rules (pure Python, integer toman)."""


def discount_amount(subtotal, discount_type=None, value=0):
    if discount_type == "percent":
        return min(subtotal * value // 100, subtotal)
    if discount_type == "fixed":
        return min(value, subtotal)
    return 0


def available(capacity, sold, reserved):
    return max(capacity - sold - reserved, 0)
