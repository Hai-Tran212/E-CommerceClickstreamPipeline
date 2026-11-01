import hashlib
import json


def source_id(dataset_version, source_file, row_number):
    part = [dataset_version, source_file, row_number]
    text = json.dumps(part, separators=(",", ":"))
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


if __name__ == "__main__":
    first = source_id("fixture-v1", "transactions.csv", 0)
    retry = source_id("fixture-v1", "transactions.csv", 0)
    second = source_id("fixture-v1", "transactions.csv", 1)
    new_version = source_id("fixture-v2", "transactions.csv", 0)

    assert first == retry  # Cùng occurrence, cùng version
    assert first != second  # Khác row number
    assert first != new_version  # Khác version

    print("Identity checks OK")
