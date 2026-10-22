rows = [
    {"source_record_id": "a", "price": "10.00"},
    {"source_record_id": "b", "price": "10.00"},
    {"source_record_id": "a", "price": "10.00"},
]

def keep_first(rows):
    """Keep first-seen records by source ID.

    Assumes nonblank IDs and identical payloads for repeated IDs.
    Missing or conflicting IDs require a separate policy.
    Average time: O(n); additional memory: O(u).
    """
    seen = set()
    kept = []
    for row in rows:
        record_id = row["source_record_id"]
        if record_id not in seen:
            kept.append(row)
            seen.add(record_id)
    return kept

if __name__ == "__main__":
    print("Kept:", keep_first(rows)) 