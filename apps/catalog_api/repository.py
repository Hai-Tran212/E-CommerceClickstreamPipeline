"""Load once, freeze the catalog, and bind tokens to its exact input bytes."""

import base64
import csv
import json
from bisect import bisect_right

from apps.catalog_api.models import Article, ArticlePage
from scripts.phase1.checksum_practice import file_sha256


class CatalogRepository:
    def __init__(self, path):
        self.version = file_sha256(path)
        self.by_id = {}
        with path.open(encoding="utf-8", newline="") as file:
            reader = csv.DictReader(file)
            if not reader.fieldnames or "article_id" not in reader.fieldnames:
                raise ValueError("Catalog requires article_id")
            for row in reader:
                if None in row or any(value is None for value in row.values()):
                    raise ValueError("Malformed catalog CSV record")
                article = Article.model_validate(row)
                if article.article_id in self.by_id:
                    raise ValueError("Duplicate catalog article_id")
                self.by_id[article.article_id] = article
        if file_sha256(path) != self.version:
            raise ValueError("Catalog changed while loading")
        self.ids = sorted(self.by_id)

    def encode_token(self, last_id):
        value = json.dumps([self.version, last_id]).encode("utf-8")
        return base64.urlsafe_b64encode(value).decode("ascii")

    def decode_token(self, token):
        try:
            version, last_id = json.loads(
                base64.b64decode(token, altchars=b"-_", validate=True)
            )
            if version != self.version or last_id not in self.by_id:
                raise ValueError("Unknown token position or snapshot")
            return last_id
        except (ValueError, TypeError, KeyError, UnicodeError) as error:
            raise ValueError("Invalid page token for this catalog snapshot") from error

    def page(self, page_size, page_token=None):
        start = 0
        if page_token is not None:
            start = bisect_right(self.ids, self.decode_token(page_token))
        selected = self.ids[start : start + page_size + 1]
        items = [self.by_id[value] for value in selected[:page_size]]
        next_token = None
        if len(selected) > page_size:
            next_token = self.encode_token(items[-1].article_id)
        return ArticlePage(
            schema_version="1",
            snapshot_version=self.version,
            items=items,
            next_page_token=next_token,
        )
