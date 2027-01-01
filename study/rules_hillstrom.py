"""The X5 rules translated to Hillstrom. Locked 9 December 2026, before any Hillstrom outcome was read by recency.

Hillstrom stand-ins, both known before the email: `recency` (months since last purchase, 1 to 12) for days since
last purchase, and `history` (dollars spent in the past year) for number of receipts. Thresholds match the share of
customers each X5 rule drops; they were set on pre-treatment columns only (see RULES_HILLSTROM_LOCKED.md).
"""
RECENT_MONTHS = 6          # "bought recently": last purchase 6 months ago or less (57% of customers; X5's rule A drops 54%)
HIGH_SPEND = 158.11        # "shops a lot": past-year spend above the median (X5 used receipts above the median)


def rule_a(d):
    """A (primary): email only customers whose last purchase was more than 6 months ago."""
    return d["recency"] > RECENT_MONTHS


def rule_b(d):
    """B (secondary): email everyone except customers who bought in the last 6 months and spent more than 158.11 dollars in the past year."""
    return ~((d["recency"] <= RECENT_MONTHS) & (d["history"] > HIGH_SPEND))
