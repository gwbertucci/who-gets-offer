"""A small X5 with an effect we chose, in the same three files as the real one."""
import numpy as np
import pandas as pd

LAST_DAY = pd.Timestamp("2019-03-18")
RECEIPT = 400.0  # roubles, the same for every receipt, so an extra buyer is worth 400


def write_world(root, kept, dropped, clients=8000, seed=1):
    """`kept` and `dropped` are the extra buyers per 1,000 texts among those rule B sends to and leaves out."""
    rng = np.random.default_rng(seed)
    ids = np.array([f"c{i:07d}" for i in range(clients)])
    receipts = rng.integers(1, 31, clients)
    away = rng.integers(0, 10, clients)  # whole days from the last purchase, at noon, to midnight on 19 March 2019
    left_out = (away <= 4) & (receipts > 15)
    texted = rng.permutation(np.arange(clients) % 2)
    chance = np.where(left_out, 0.80, 0.45) + texted * np.where(left_out, dropped, kept) / 1000
    folder = root / "data/raw/x5"
    folder.mkdir(parents=True)
    pd.DataFrame({"client_id": ids, "treatment_flg": texted, "target": (rng.random(clients) < chance).astype(int)}).to_csv(
        folder / "uplift_train.csv.gz", index=False)
    pd.DataFrame({"client_id": ids, "first_issue_date": "2018-01-01 10:00:00", "first_redeem_date": "2018-02-01 10:00:00",
                  "age": rng.integers(20, 80, clients), "gender": rng.choice(["F", "M", "U"], clients)}).to_csv(folder / "clients.csv.gz", index=False)
    # Receipts two days apart, the last one on the client's last day. Two lines each, with the receipt's sum on both.
    who = np.repeat(np.arange(clients), receipts)
    back = np.concatenate([np.arange(n) for n in receipts])
    day = LAST_DAY - pd.to_timedelta(away[who] + 2 * back, unit="D")
    lines = pd.DataFrame({"client_id": ids[who], "transaction_id": [f"t{i:08d}" for i in range(len(who))],
                          "transaction_datetime": day.strftime("%Y-%m-%d 12:00:00"), "regular_points_received": 1.0, "express_points_received": 0.0,
                          "regular_points_spent": 0.0, "express_points_spent": 0.0, "purchase_sum": RECEIPT, "store_id": "s1", "product_id": "p1",
                          "product_quantity": 1.0, "trn_sum_from_iss": RECEIPT / 2, "trn_sum_from_red": np.nan})
    lines.loc[lines.index.repeat(2)].to_csv(folder / "purchases.csv.gz", index=False)
