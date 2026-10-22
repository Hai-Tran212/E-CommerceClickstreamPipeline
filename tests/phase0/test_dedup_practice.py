from scripts.phase0.dedup_practice import keep_first


def test_retry_removed_separate_occurrences_kept():
    rows = [
        {"source_record_id": "a", "price": "10.00"},
        {"source_record_id": "b", "price": "10.00"},
        {"source_record_id": "a", "price": "10.00"},
    ]

    kept = keep_first(rows)

    assert len(kept) == 2
    assert kept[0] == rows[0]
    assert kept[1] == rows[1]


def test_empty_input():
    assert keep_first([]) == []