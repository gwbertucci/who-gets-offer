"""Locked targeting rules for the X5 SMS study.

Locked 8 December 2026, before any held-out outcome was loaded. Do not edit: the held-out
half is scored against this file's checksum (study/LOCK.sha256).

Both rules use only what is known before the SMS: the date of the client's last purchase
and the number of receipts in the purchase history.
"""
import pandas as pd

REF_DATE = pd.Timestamp("2019-03-19")   # reference date used in all training-half work
RECENT_DAYS = 4                         # "bought recently": last purchase 4 days ago or less
FREQUENT_RECEIPTS = 15                  # "shops often": more than 15 receipts in the history


def days_since_last(d):
    return (REF_DATE - d["last"]).dt.days


def rule_a(d):
    """A (primary): send to clients whose last purchase was more than 4 days ago."""
    return days_since_last(d) > RECENT_DAYS


def rule_b(d):
    """B (secondary): send to everyone except clients who bought in the last 4 days and have more than 15 receipts."""
    return ~((days_since_last(d) <= RECENT_DAYS) & (d["n_tx"] > FREQUENT_RECEIPTS))
