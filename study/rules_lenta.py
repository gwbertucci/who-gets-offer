"""The X5 rules translated to Lenta. Locked 9 December 2026, before Lenta's outcome column was loaded.

Lenta stand-ins, set on pre-campaign columns only (study/out/09_lenta_mapping.txt):
- bought recently: any purchase in the last 15 days, read from three 15-day columns that are zero when there was none (48% of clients)
- shops often: receipts over six months summed across product groups, above the median of 17
"""
RECENT_COLUMNS = ("food_share_15d", "promo_share_15d", "mean_discount_depth_15d")
MANY_RECEIPTS = 17


def active_15d(d):
    return (d[list(RECENT_COLUMNS)] > 0).any(axis=1)


def receipts_6m(d):
    return d[[c for c in d.columns if c.startswith("cheque_count_6m_")]].sum(axis=1)


def rule_a(d):
    """A (primary): send only to clients with no purchase in the last 15 days."""
    return ~active_15d(d)


def rule_b(d):
    """B (secondary): send to everyone except clients who bought in the last 15 days and have more than 17 receipts over six months."""
    return ~(active_15d(d) & (receipts_6m(d) > MANY_RECEIPTS))
