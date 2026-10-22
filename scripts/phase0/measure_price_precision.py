from decimal import Decimal, InvalidOperation
import pandas as pd

chunks = pd.read_csv(
    "data/raw/transactions_train.csv",
    usecols=["price"],
    dtype="string",
    keep_default_na=False,
    chunksize=100_000,
)


max_integer_digits = 0
max_fractional_digits = 0
excluded = 0

# Trước cả hai vòng lặp
rows_checked = 0

for chunk in chunks:
    for raw_price in chunk["price"]:
        rows_checked += 1
        try:
            value = Decimal(raw_price)
        except InvalidOperation:
            excluded += 1
            continue

        if not value.is_finite():
            excluded += 1
            continue

        integer_digits = max(1, value.adjusted() + 1)
        fractional_digits = max(0, -value.as_tuple().exponent)

        max_integer_digits = max(max_integer_digits, integer_digits)
        max_fractional_digits = max(max_fractional_digits, fractional_digits)
    
print("Rows checked:", rows_checked)
print("Max integer digits:", max_integer_digits)
print("Max fractional digits:", max_fractional_digits)
print("Excluded:", excluded)