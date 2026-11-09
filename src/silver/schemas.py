"""Raw schemas follow Phase 1 exactly; identifiers always remain strings."""

from pyspark.sql.types import ArrayType, LongType, StringType, StructField, StructType

TRANSACTION_FIELDS = ["t_dat", "customer_id", "article_id", "price", "sales_channel_id"]
CUSTOMER_FIELDS = [
    "customer_id",
    "FN",
    "Active",
    "club_member_status",
    "fashion_news_frequency",
    "age",
    "postal_code",
]
ARTICLE_FIELDS = [
    "article_id",
    "product_code",
    "prod_name",
    "product_type_no",
    "product_type_name",
    "product_group_name",
    "graphical_appearance_no",
    "graphical_appearance_name",
    "colour_group_code",
    "colour_group_name",
    "perceived_colour_value_id",
    "perceived_colour_value_name",
    "perceived_colour_master_id",
    "perceived_colour_master_name",
    "department_no",
    "department_name",
    "index_code",
    "index_name",
    "index_group_no",
    "index_group_name",
    "section_no",
    "section_name",
    "garment_group_no",
    "garment_group_name",
    "detail_desc",
]
LINEAGE_FIELDS = [
    "_run_id",
    "_ingested_at",
    "_source",
    "_source_file",
    "_source_record_id",
    "_source_version",
    "_schema_version",
]
# Phase 0 measured 21 fractional places. Seven integer places also fit the
# teaching fixtures (10.00, 20.00); DECIMAL(22,21) cannot represent those values.
PRICE_TYPE = "decimal(28,21)"
TOTAL_TYPE = "decimal(38,21)"


def string_schema(names):
    return StructType([StructField(name, StringType(), True) for name in names])


TRANSACTION_SCHEMA = string_schema(
    ["source_record_id"]
    + TRANSACTION_FIELDS
    + ["available_at", "replay_batch_id", "source_file"]
    + LINEAGE_FIELDS
).add("source_row_number", LongType(), True)
CUSTOMER_SCHEMA = string_schema(
    CUSTOMER_FIELDS + ["updated_at", "replay_batch_id"] + LINEAGE_FIELDS
)
ARTICLE_SCHEMA = string_schema(ARTICLE_FIELDS)
PAGE_SCHEMA = StructType(
    [
        StructField("schema_version", StringType(), True),
        StructField("snapshot_version", StringType(), True),
        StructField("items", ArrayType(ARTICLE_SCHEMA), True),
        StructField("next_page_token", StringType(), True),
        StructField("_corrupt_record", StringType(), True),
    ]
)
