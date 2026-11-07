"""Acquire a frozen catalog through HTTP; retain validated records and raw pages."""

from src.ingestion.bronze import (
    atomic_json,
    finish_window,
    lineage,
    start_attempt,
    valid_name,
    verify_window,
    write_batch,
)


def extract_catalog(client, page_size, root, run_id, fail_at=None):
    valid_name(run_id)
    if not 1 <= page_size <= 100:
        raise ValueError("Catalog page_size must be between 1 and 100")
    page, payload = client.page(page_size)
    plan = {
        "run_id": run_id,
        "source": "articles",
        "source_version": page.snapshot_version,
        "source_file": "GET /v1/articles",
        "schema_version": "1",
        "window_end": None,
        "page_size": page_size,
        "cursor_before": None,
    }
    attempt_dir, attempt = start_attempt(root, "articles", run_id, plan)
    completion = attempt_dir.parent / "completion.json"
    if completion.exists():
        return verify_window(completion)
    token = None
    cursor = None
    seen_tokens = set()
    number = 0
    while True:
        ids = [article.article_id for article in page.items]
        if (
            page.snapshot_version != plan["source_version"]
            or len(ids) > page_size
            or ids != sorted(set(ids))
            or (ids and cursor is not None and ids[0] <= cursor)
            or (not ids and page.next_page_token is not None)
        ):
            error = ValueError("Invalid catalog page ordering, size or snapshot")
            client.save_error(error, token, None)
            raise error
        number += 1
        rows = []
        for article, raw in zip(page.items, payload["items"], strict=True):
            rows.append(
                lineage(
                    raw,
                    run_id,
                    "catalog_api",
                    "GET /v1/articles",
                    article.article_id,
                    page.snapshot_version,
                )
            )
        after = ids[-1] if ids else cursor
        metadata = {
            **plan,
            "attempt": attempt,
            "cursor_before": cursor,
            "cursor_after": after,
            "page_token_before": token,
            "page_token_after": page.next_page_token,
        }
        write_batch(
            attempt_dir,
            number,
            rows,
            metadata,
            "jsonl",
            raw_response=payload,
            fail_before_manifest=fail_at == "before_manifest" and number == 1,
        )
        cursor = after
        if page.next_page_token is None:
            break
        token = page.next_page_token
        if token in seen_tokens:
            error = ValueError("Catalog returned a repeated page token")
            client.save_error(error, token, None)
            raise error
        seen_tokens.add(token)
        page, payload = client.page(page_size, token)
    report = finish_window(attempt_dir.parent, plan, cursor)
    atomic_json(attempt_dir / "request_log.json", client.attempt_log)
    return report
