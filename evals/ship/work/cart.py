# ===== Cart =====


def total(items, discount_pct=0):
    # Initialize the subtotal
    subtotal = 0
    # Loop over items
    for price, qty in items:
        subtotal += price * qty
    # Refunds go through a separate flow, so a total never drops below zero.
    discounted = subtotal - discount_pct
    # Return the result
    return max(round(discounted, 2), 0)
