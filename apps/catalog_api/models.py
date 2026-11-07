"""API schema v1: exact string codes; optional descriptive fields."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class Article(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")

    article_id: str = Field(min_length=1)
    product_code: str | None = None
    prod_name: str | None = None
    product_type_no: str | None = None
    product_type_name: str | None = None
    product_group_name: str | None = None
    graphical_appearance_no: str | None = None
    graphical_appearance_name: str | None = None
    colour_group_code: str | None = None
    colour_group_name: str | None = None
    perceived_colour_value_id: str | None = None
    perceived_colour_value_name: str | None = None
    perceived_colour_master_id: str | None = None
    perceived_colour_master_name: str | None = None
    department_no: str | None = None
    department_name: str | None = None
    index_code: str | None = None
    index_name: str | None = None
    index_group_no: str | None = None
    index_group_name: str | None = None
    section_no: str | None = None
    section_name: str | None = None
    garment_group_no: str | None = None
    garment_group_name: str | None = None
    detail_desc: str | None = None


class ArticlePage(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")

    schema_version: Literal["1"]
    snapshot_version: str = Field(min_length=1)
    items: list[Article]
    next_page_token: str | None
