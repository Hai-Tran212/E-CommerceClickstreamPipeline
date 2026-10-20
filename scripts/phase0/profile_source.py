"""Unit 0.3: read a sample, then measure complete CSV files.

Run from ecommerce/: uv run python scripts/phase0/profile_source.py
Results are printed. Update docs/source_profile.md manually when needed.
"""

import pandas as pd


SAMPLE_ROWS = 1_000
CHUNK_SIZE = 100_000


def count_blanks(frame):
    """Return one blank count per column, without changing source values."""
    counts = {}
    for column in frame.columns:
        values = frame[column]
        blank = values.fillna("").str.strip().eq("")
        counts[column] = int(blank.sum())
    return counts


def profile_file(path, key=None, transaction=False, chunk_size=CHUNK_SIZE):
    """Read all records in chunks and return their measurements."""
    if chunk_size <= 0:
        raise ValueError("chunk_size must be positive")

    result = {"rows": 0, "blank_counts": {}}
    seen_ids = set()

    if transaction:
        result["parsed_dates"] = 0
        result["bad_dates"] = 0
        result["earliest_date"] = None
        result["latest_date"] = None
        result["parsed_prices"] = 0
        result["bad_prices"] = 0
        result["nonfinite_prices"] = 0
        result["lowest_price"] = None
        result["highest_price"] = None
        result["channels"] = {}

    reader = pd.read_csv(
        path, dtype="string", keep_default_na=False, chunksize=chunk_size
    )
    with reader:
        for chunk in reader:
            result["rows"] += len(chunk)

            # Add blank counts. Calculate percentages after the loop.
            chunk_blanks = count_blanks(chunk)
            for column in chunk.columns:
                if column not in result["blank_counts"]:
                    result["blank_counts"][column] = 0
                result["blank_counts"][column] += chunk_blanks[column]

            # A set remembers identifiers from earlier chunks too.
            if key is not None:
                ids = chunk[key]
                blank_ids = ids.str.strip().eq("")
                nonblank_ids = ids.loc[~blank_ids]
                seen_ids.update(nonblank_ids)

            if transaction:
                blank_dates = chunk["t_dat"].str.strip().eq("")
                dates = pd.to_datetime(
                    chunk["t_dat"], format="%Y-%m-%d", errors="coerce"
                )
                bad_dates = dates.isna() & ~blank_dates
                result["parsed_dates"] += int(dates.notna().sum())
                result["bad_dates"] += int(bad_dates.sum())

                # Update ranges only when this chunk has usable values.
                valid_dates = dates.dropna()
                if not valid_dates.empty:
                    if result["earliest_date"] is None:
                        result["earliest_date"] = valid_dates.min()
                        result["latest_date"] = valid_dates.max()
                    else:
                        result["earliest_date"] = min(
                            result["earliest_date"], valid_dates.min()
                        )
                        result["latest_date"] = max(
                            result["latest_date"], valid_dates.max()
                        )

                blank_prices = chunk["price"].str.strip().eq("")
                prices = pd.to_numeric(chunk["price"], errors="coerce")
                bad_prices = prices.isna() & ~blank_prices
                result["parsed_prices"] += int(prices.notna().sum())
                result["bad_prices"] += int(bad_prices.sum())

                # Infinity can parse as a number but has no finite price value.
                nonfinite = prices.isin([float("inf"), float("-inf")])
                result["nonfinite_prices"] += int(nonfinite.sum())
                finite_prices = prices.loc[prices.notna() & ~nonfinite]
                if not finite_prices.empty:
                    if result["lowest_price"] is None:
                        result["lowest_price"] = float(finite_prices.min())
                        result["highest_price"] = float(finite_prices.max())
                    else:
                        result["lowest_price"] = min(
                            result["lowest_price"], float(finite_prices.min())
                        )
                        result["highest_price"] = max(
                            result["highest_price"], float(finite_prices.max())
                        )

                chunk_channels = chunk["sales_channel_id"].value_counts()
                for code, count in chunk_channels.items():
                    if code not in result["channels"]:
                        result["channels"][code] = 0
                    result["channels"][code] += int(count)

    result["blank_rates"] = {}
    for column, count in result["blank_counts"].items():
        if result["rows"] == 0:
            result["blank_rates"][column] = None
        else:
            result["blank_rates"][column] = count / result["rows"]

    if key is not None:
        result["blank_keys"] = result["blank_counts"][key]
        result["distinct_nonblank_keys"] = len(seen_ids)
        result["extra_key_occurrences"] = (
            result["rows"] - result["blank_keys"] - len(seen_ids)
        )

    return result


def show_source(path, key=None, transaction=False):
    """Print a small sample first, followed by full-file measurements."""
    print("\nSOURCE:", path)
    sample = pd.read_csv(
        path, dtype="string", keep_default_na=False, nrows=SAMPLE_ROWS
    )
    print("SAMPLE rows:", len(sample))
    print("Columns:", sample.columns.tolist())
    print("Loaded types:\n", sample.dtypes)
    sample_blanks = pd.Series(count_blanks(sample), dtype="int64")
    print("Sample blank counts:\n", sample_blanks)
    if len(sample) > 0:
        print("Sample blank rates (fractions):\n", sample_blanks / len(sample))
    print("Sample extra repeated complete rows:", int(sample.duplicated().sum()))

    # These are repeated values within a column, not repeated complete rows.
    for column in sample.columns:
        repeated = sample[column].duplicated().sum()
        print("Sample repeated values in", column, ":", int(repeated))

    print("FULL FILE: scanning all records in chunks...", flush=True)
    profile = profile_file(path, key=key, transaction=transaction)
    print("Full rows:", profile["rows"])
    print("Full blank counts:\n", pd.Series(profile["blank_counts"]))
    print("Full blank rates (fractions):\n", pd.Series(profile["blank_rates"]))

    if key is not None:
        print("Blank keys:", profile["blank_keys"])
        print("Distinct nonblank keys:", profile["distinct_nonblank_keys"])
        print("Extra nonblank-key occurrences:", profile["extra_key_occurrences"])

    if transaction:
        print("Parsed dates:", profile["parsed_dates"])
        print("Nonblank date parse failures:", profile["bad_dates"])
        print("Date range:", profile["earliest_date"], "to", profile["latest_date"])
        print("Parsed prices:", profile["parsed_prices"])
        print("Nonblank price parse failures:", profile["bad_prices"])
        print("Nonfinite prices:", profile["nonfinite_prices"])
        print("Finite price range:", profile["lowest_price"], "to", profile["highest_price"])
        print("Channel frequencies:", profile["channels"])


def main():
    show_source("data/raw/transactions_train.csv", transaction=True)
    show_source("data/raw/articles.csv", key="article_id")
    show_source("data/raw/customers.csv", key="customer_id")


if __name__ == "__main__":
    main()
