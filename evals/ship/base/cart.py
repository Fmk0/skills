def total(items, discount_pct=0):
    subtotal = 0
    for price, qty in items:
        subtotal += price * qty
    return round(subtotal, 2)
