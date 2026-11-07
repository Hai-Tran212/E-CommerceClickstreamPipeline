"""Frozen CSV-backed source simulator. Run with Uvicorn; ingest through HTTP."""

import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Query

from apps.catalog_api.models import Article, ArticlePage
from apps.catalog_api.repository import CatalogRepository
from src.ingestion.settings import load_environment, project_path


def create_app(csv_path=None):
    @asynccontextmanager
    async def lifespan(app):
        load_environment()
        path = csv_path or project_path(
            os.environ.get("CATALOG_CSV", "tests/fixtures/phase1/articles.csv")
        )
        app.state.catalog = CatalogRepository(path)
        yield

    app = FastAPI(title="Simulated Catalog API", lifespan=lifespan)

    @app.get("/health")
    def health():
        return {
            "status": "ok",
            "snapshot_version": app.state.catalog.version,
            "article_count": len(app.state.catalog.ids),
        }

    @app.get(
        "/v1/articles", response_model=ArticlePage, response_model_exclude_unset=True
    )
    def articles(
        page_size: int = Query(default=2, ge=1, le=100),
        page_token: str | None = Query(default=None, max_length=2048),
    ):
        try:
            return app.state.catalog.page(page_size, page_token)
        except ValueError as error:
            raise HTTPException(status_code=400, detail=str(error)) from error

    @app.get(
        "/v1/articles/{article_id}",
        response_model=Article,
        response_model_exclude_unset=True,
    )
    def detail(article_id: str):
        article = app.state.catalog.by_id.get(article_id)
        if article is None:
            raise HTTPException(status_code=404, detail="Article not found")
        return article

    return app


app = create_app()
