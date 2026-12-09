# ===== Cart =====


def total(items, discount_pct=0):
    """Compute the total.

    Args:
        items: the items
        discount_pct: the discount percent
    """
    # Initialize the subtotal
    subtotal = 0
    for price, qty in items:
        subtotal += price * qty
    print("subtotal", subtotal)
    # Refunds go through a separate flow, so a total never drops below zero.
    discounted = subtotal * (1 - discount_pct / 100)
    # Return the rounded result
    return max(round(discounted, 2), 0)
