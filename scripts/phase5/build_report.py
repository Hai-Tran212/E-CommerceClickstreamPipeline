"""Build the editable two-page Power BI project over the bounded CSV exports."""

import argparse
import csv
import json
import shutil
import uuid
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCHEMA = "https://developer.microsoft.com/json-schemas/fabric"


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")


def literal(value):
    if isinstance(value, bool):
        value = str(value).lower()
    elif isinstance(value, str):
        value = "'" + value.replace("'", "''") + "'"
    else:
        value = f"{value}D"
    return {"expr": {"Literal": {"Value": value}}}


def field(table, name, measure=False, label=None):
    return {
        "field": {
            "Measure" if measure else "Column": {
                "Expression": {"SourceRef": {"Entity": table}},
                "Property": name,
            }
        },
        "queryRef": f"{table}.{name}",
        "nativeQueryRef": label or name,
    }


def build(data_root, destination, original):
    data_root, destination = Path(data_root).resolve(), Path(destination).resolve()
    model_dir = destination / "Ecommerce.SemanticModel"
    report_dir = destination / "Ecommerce.Report"
    if (model_dir / "definition").exists():
        raise ValueError(
            "Choose a new --destination: this project already uses Desktop-managed TMDL"
        )
    original_model = json.loads(Path(original).read_text(encoding="utf-8-sig"))
    original_tables = {t["name"]: t for t in original_model["model"]["tables"]}
    measures = {
        m["name"]: {
            k: v
            for k, v in m.items()
            if k in ("name", "expression", "formatString", "description")
        }
        for m in original_tables["fact_sales_transactions"]["measures"]
    }
    more = {
        "Customers Active on 2+ Dates": (
            "VAR Customers = FILTER(VALUES(fact_sales_transactions[customer_key]), fact_sales_transactions[customer_key] <> -1) RETURN COALESCE(COUNTROWS(FILTER(Customers, CALCULATE(DISTINCTCOUNT(fact_sales_transactions[date_key])) >= 2)), 0)",
            "0",
            "Known customers active on at least two distinct dates within the current date/article/channel selection; not order count or lifetime activity.",
        ),
        "Repeat Customer Rate": (
            "DIVIDE([Customers Active on 2+ Dates], [Known Purchasing Customers])",
            "0.0%",
            "Selected known customers active on two or more selected dates divided by selected known purchasing customers.",
        ),
        "Unknown Customer Lines": (
            "COALESCE(CALCULATE(COUNTROWS(fact_sales_transactions), KEEPFILTERS(fact_sales_transactions[customer_key] = -1)), 0)",
            "0",
            "Selected accepted lines mapped to Unknown customer.",
        ),
        "Unknown Customer Rate": (
            "DIVIDE([Unknown Customer Lines], [Transaction Lines])",
            "0.0%",
            "Unknown customer lines divided by selected accepted lines.",
        ),
        "Known Product Sales Value": (
            "IF(SELECTEDVALUE(dim_articles[article_key], -1) <> -1 && [Transaction Lines] > 0, [Sales Value])",
            "#,0.00",
            "Selected sales value for known products with sales; Unknown and products without sales return blank.",
        ),
        "Known Product Rank": (
            "IF(NOT ISBLANK([Known Product Sales Value]), RANKX(FILTER(ALLSELECTED(dim_articles), dim_articles[article_key] <> -1 && CALCULATE([Transaction Lines]) > 0), [Sales Value], , DESC, DENSE))",
            "0",
            "Dense rank over known products with sales in the selected population. Equal values share a rank; no Top-N truncation.",
        ),
        "Published Release": (
            'SELECTEDVALUE(pipeline_audit[publication_id], "Unavailable")',
            "",
            "Trusted publication loaded by the report; independent of report slicers.",
        ),
        "Quarantined Events": (
            "MAX(pipeline_audit[quarantined_events])",
            "0",
            "Distinct quarantined events in the published pipeline scope; does not change with sales slicers.",
        ),
        "Quarantine Rate": (
            "MAX(pipeline_audit[quarantine_fraction])",
            "0.0%",
            "Published quarantined distinct events divided by all safe distinct events; separate from accepted-only Gold.",
        ),
        "Catalog Missing Description Rate": (
            "DIVIDE(MAX(pipeline_audit[incomplete_catalog_articles]), MAX(pipeline_audit[inspected_catalog_articles]))",
            "0.0%",
            "Published catalog records missing optional detail descriptions / inspected catalog records. Unknown dimension member is excluded.",
        ),
        "Audit Export UTC": (
            'SELECTEDVALUE(pipeline_audit[audit_exported_at_utc], "Unavailable")',
            "",
            "Timestamp of exported audit snapshot, not current retail activity.",
        ),
    }
    for name, (expression, fmt, description) in more.items():
        measures[name] = {
            "name": name,
            "expression": expression,
            "formatString": fmt,
            "description": description,
        }
    tables = []
    for name in (
        "fact_sales_transactions",
        "dim_articles",
        "dim_customers",
        "dim_dates",
        "dim_channels",
        "pipeline_audit",
        "quarantine_reasons",
    ):
        csv_path = data_root / f"{name}.csv"
        with csv_path.open(encoding="utf-8-sig", newline="") as stream:
            headers = next(csv.reader(stream))
        existing = {
            c["name"]: c for c in original_tables.get(name, {}).get("columns", [])
        }
        columns, conversions = [], []
        for header in headers:
            dtype = existing.get(header, {}).get("dataType", "string")
            if name == "pipeline_audit":
                if header in (
                    "accepted_events",
                    "distinct_events",
                    "quarantined_events",
                    "row_difference",
                    "incomplete_catalog_articles",
                    "inspected_catalog_articles",
                    "latest_attempt_number",
                ):
                    dtype = "int64"
                elif header in (
                    "publication_age_days",
                    "freshness_target_hours",
                    "quarantine_fraction",
                    "value_difference",
                ):
                    dtype = "double"
            elif name == "quarantine_reasons" and header == "reason_occurrences":
                dtype = "int64"
            # Source identifiers/classification codes remain text, regardless of automatic import guesses.
            if (
                header.endswith("_id")
                or header == "postal_code"
                or header == "product_code"
            ):
                dtype = "string"
            column = {
                "name": header,
                "dataType": dtype,
                "sourceColumn": header,
                "summarizeBy": "none",
                "lineageTag": str(uuid.uuid4()),
            }
            if header.endswith("_key") or header.startswith("_source"):
                column["isHidden"] = True
            if dtype == "dateTime":
                column["formatString"] = "yyyy-MM-dd"
            columns.append(column)
            m_type = {
                "int64": "Int64.Type",
                "decimal": "Currency.Type",
                "double": "type number",
                "dateTime": "type date",
            }.get(dtype, "type text")
            conversions.append('{"' + header + '", ' + m_type + "}")
        expression = [
            "let",
            f'    Source = Csv.Document(File.Contents(ReportDataRoot & "/{name}.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),',
            "    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),",
            "    Typed = Table.TransformColumnTypes(Headers, {"
            + ", ".join(conversions)
            + '}, "en-US")',
            "in",
            "    Typed",
        ]
        table = {
            "name": name,
            "columns": columns,
            "partitions": [
                {
                    "name": name,
                    "mode": "import",
                    "source": {"type": "m", "expression": expression},
                }
            ],
            "lineageTag": str(uuid.uuid4()),
        }
        if name == "fact_sales_transactions":
            table["measures"] = list(measures.values())
        tables.append(table)
    relationships = [
        {
            "name": f"sales_{key}",
            "fromTable": "fact_sales_transactions",
            "fromColumn": key,
            "toTable": table,
            "toColumn": key,
            "crossFilteringBehavior": "oneDirection",
        }
        for table, key in (
            ("dim_articles", "article_key"),
            ("dim_customers", "customer_key"),
            ("dim_dates", "date_key"),
            ("dim_channels", "channel_key"),
        )
    ]
    model = {
        "name": "Ecommerce",
        "compatibilityLevel": 1606,
        "model": {
            "culture": "en-US",
            "sourceQueryCulture": "en-US",
            "defaultPowerBIDataSourceVersion": "powerBI_V3",
            "dataAccessOptions": {
                "legacyRedirects": True,
                "returnErrorValuesAsNull": True,
            },
            "tables": tables,
            "relationships": relationships,
            "expressions": [
                {
                    "name": "ReportDataRoot",
                    "kind": "m",
                    "expression": '"'
                    + data_root.as_posix()
                    + '" meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]',
                }
            ],
            "annotations": [
                {
                    "name": "PBI_QueryOrder",
                    "value": json.dumps([t["name"] for t in tables]),
                },
                {"name": "__PBI_TimeIntelligenceEnabled", "value": "0"},
            ],
        },
    }
    write(model_dir / "model.bim", model)
    write(
        model_dir / "definition.pbism",
        {
            "$schema": f"{SCHEMA}/item/semanticModel/definitionProperties/1.0.0/schema.json",
            "version": "4.0",
            "settings": {},
        },
    )
    write(
        report_dir / "definition.pbir",
        {
            "$schema": f"{SCHEMA}/item/report/definitionProperties/2.0.0/schema.json",
            "version": "4.0",
            "datasetReference": {"byPath": {"path": "../Ecommerce.SemanticModel"}},
        },
    )
    write(
        destination / "Ecommerce.pbip",
        {
            "$schema": f"{SCHEMA}/pbip/pbipProperties/1.0.0/schema.json",
            "version": "1.0",
            "artifacts": [{"report": {"path": "Ecommerce.Report"}}],
            "settings": {"enableAutoRecovery": True},
        },
    )
    definition = report_dir / "definition"
    # Preserve the native theme references and actual Desktop schema versions.
    source_report = ROOT / "reports/phase5/Ecommerce.Report"
    if (source_report / "definition/report.json").exists():
        report = json.loads(
            (source_report / "definition/report.json").read_text(encoding="utf-8-sig")
        )
        if source_report != report_dir:
            shutil.copytree(
                source_report / "StaticResources",
                report_dir / "StaticResources",
                dirs_exist_ok=True,
            )
    else:
        with zipfile.ZipFile(ROOT / "FinalPowerBI.pbix") as archive:
            report = json.loads(archive.read("Report/definition/report.json"))
            for entry in archive.namelist():
                if entry.startswith("Report/StaticResources/"):
                    path = report_dir / entry.removeprefix("Report/")
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_bytes(archive.read(entry))
    write(definition / "report.json", report)
    write(
        definition / "version.json",
        {
            "$schema": f"{SCHEMA}/item/report/definition/versionMetadata/1.0.0/schema.json",
            "version": "2.0.0",
        },
    )
    write(
        definition / "pages/pages.json",
        {
            "$schema": f"{SCHEMA}/item/report/definition/pagesMetadata/1.1.0/schema.json",
            "pageOrder": ["sales", "audit"],
            "activePageName": "sales",
        },
    )
    z_index = 0

    def visual(page, kind, title, bounds, query=None, objects=None):
        nonlocal z_index
        z_index += 1
        name = f"{page}_{z_index:02d}"
        x, y, width, height = bounds
        contents = {
            "visualType": kind,
            "drillFilterOtherVisuals": True,
            "visualContainerObjects": {
                "title": [
                    {
                        "properties": {
                            "show": literal(bool(title)),
                            "text": literal(title),
                            "fontSize": literal(12),
                        }
                    }
                ]
            },
        }
        if query:
            contents["query"] = {
                "queryState": {
                    role: {"projections": projections}
                    for role, projections in query.items()
                }
            }
        if objects:
            contents["objects"] = objects
        value = {
            "$schema": f"{SCHEMA}/item/report/definition/visualContainer/2.15.0/schema.json",
            "name": name,
            "position": {
                "x": x,
                "y": y,
                "z": z_index,
                "width": width,
                "height": height,
                "tabOrder": z_index,
            },
            "visual": contents,
        }
        if kind == "lineChart":
            # Unknown date is a required dimension member, but has no accepted
            # sales under this contract. Do not plot its empty group as a date.
            value["filterConfig"] = {
                "filters": [
                    {
                        "name": "known_sales_dates",
                        "field": field("dim_dates", "date_key")["field"],
                        "type": "Categorical",
                        "filter": {
                            "Version": 2,
                            "From": [{"Name": "d", "Entity": "dim_dates", "Type": 0}],
                            "Where": [
                                {
                                    "Condition": {
                                        "Not": {
                                            "Expression": {
                                                "In": {
                                                    "Expressions": [
                                                        {
                                                            "Column": {
                                                                "Expression": {
                                                                    "SourceRef": {
                                                                        "Source": "d"
                                                                    }
                                                                },
                                                                "Property": "date_key",
                                                            }
                                                        }
                                                    ],
                                                    "Values": [
                                                        [{"Literal": {"Value": "-1L"}}]
                                                    ],
                                                }
                                            }
                                        }
                                    }
                                }
                            ],
                        },
                    }
                ],
            }
        write(definition / f"pages/{page}/visuals/{name}/visual.json", value)

    def text(page, value, bounds, size=12, bold=False):
        visual(
            page,
            "textbox",
            "",
            bounds,
            objects={
                "general": [
                    {
                        "properties": {
                            "paragraphs": [
                                {
                                    "textRuns": [
                                        {
                                            "value": value,
                                            "textStyle": {
                                                "fontSize": f"{size}pt",
                                                "fontWeight": "bold"
                                                if bold
                                                else "normal",
                                                "color": "#17324D",
                                            },
                                        }
                                    ]
                                }
                            ]
                        }
                    }
                ]
            },
        )

    def card(page, measure, title, bounds):
        visual(
            page,
            "cardVisual",
            title,
            bounds,
            {"Data": [field("fact_sales_transactions", measure, True)]},
            {"calloutValues": [{"properties": {"fontSize": literal(26)}}]},
        )

    def table(page, title, fields, bounds):
        visual(
            page,
            "tableEx",
            title,
            bounds,
            {"Values": fields},
            {
                "values": [{"properties": {"fontSize": literal(12)}}],
                "columnHeaders": [{"properties": {"fontSize": literal(11)}}],
            },
        )

    for page, title in (
        ("sales", "Sales and Channel Performance"),
        ("audit", "Data Quality and Pipeline Audit"),
    ):
        write(
            definition / f"pages/{page}/page.json",
            {
                "$schema": f"{SCHEMA}/item/report/definition/page/2.1.0/schema.json",
                "name": page,
                "displayName": title,
                "displayOption": "FitToPage",
                "height": 900,
                "width": 1280,
            },
        )
        text(page, title, (24, 16, 1232, 42), 23, True)
    text(
        "sales",
        "Synthetic fixture | Source sales dates: 1–3 Oct 2026 | Source price units; currency unverified",
        (24, 62, 1232, 36),
        11,
    )
    for index, (measure, title) in enumerate(
        (
            ("Sales Value", "Sales Value"),
            ("Transaction Lines", "Transaction lines"),
            ("Known Purchasing Customers", "Known customers"),
            ("Average Value per Transaction Line", "Average value / line"),
            ("Customers Active on 2+ Dates", "Customers on 2+ dates"),
        )
    ):
        card("sales", measure, title, (24 + index * 249, 110, 236, 112))
    for index, (source, column, title) in enumerate(
        (
            ("dim_dates", "full_date", "Sales date"),
            ("dim_channels", "channel_label", "Channel"),
            ("dim_articles", "article_id", "Article ID (blank = Unknown)"),
        )
    ):
        visual(
            "sales",
            "slicer",
            title,
            (24 + index * 416, 244, 400, 112),
            {"Values": [field(source, column)]},
            {"data": [{"properties": {"mode": literal("Dropdown")}}]},
        )
    visual(
        "sales",
        "lineChart",
        "Sales Value by sales date",
        (24, 378, 600, 230),
        {
            "Category": [field("dim_dates", "full_date")],
            "Y": [field("fact_sales_transactions", "Sales Value", True)],
        },
        {
            "categoryAxis": [
                {
                    "properties": {
                        "axisType": literal("Categorical"),
                        "showAxisTitle": literal(False),
                    }
                }
            ],
            "lineStyles": [
                {
                    "properties": {
                        "lineChartType": literal("linear"),
                        "showMarker": literal(True),
                    }
                }
            ],
            "title": [{"properties": {"show": literal(False)}}],
        },
    )
    table(
        "sales",
        "Channel value and share (all-channel denominator)",
        [
            field("dim_channels", "channel_label", label="Channel"),
            field("fact_sales_transactions", "Sales Value", True),
            field("fact_sales_transactions", "Channel Share", True),
        ],
        (648, 378, 608, 230),
    )
    table(
        "sales",
        "Known products: dense rank in selected scope",
        [
            field("dim_articles", "article_id", label="Article"),
            field("dim_articles", "prod_name", label="Product"),
            field(
                "fact_sales_transactions",
                "Known Product Sales Value",
                True,
                "Sales Value",
            ),
            field("fact_sales_transactions", "Known Product Rank", True, "Rank"),
        ],
        (24, 630, 600, 210),
    )
    text(
        "sales",
        "Unfiltered fixture finding: Channel 1 contributes 28 of 40 (70%). Product 0007 contributes 20. One known customer is active on two dates.\nSelections change the visuals; this note describes the complete five-line fixture.",
        (648, 636, 608, 190),
        13,
    )
    text(
        "sales",
        "Import snapshot • Published release is identified on the audit page • Line counts do not establish orders",
        (24, 856, 1232, 30),
        10,
    )
    table(
        "audit",
        "Trusted publication and historical source coverage",
        [
            field("pipeline_audit", "publication_id", label="Published run"),
            field("pipeline_audit", "published_at_utc", label="Published UTC"),
            field(
                "pipeline_audit",
                "availability_window_end_utc",
                label="Replay window end UTC",
            ),
            field(
                "pipeline_audit",
                "publication_freshness",
                label="Freshness (24h target)",
            ),
        ],
        (24, 80, 1232, 160),
    )
    for index, (measure, title) in enumerate(
        (
            ("Quarantined Events", "Quarantined events"),
            ("Quarantine Rate", "Quarantine / distinct"),
            ("Unknown Article Rate", "Unknown article / accepted"),
            ("Unknown Customer Rate", "Unknown customer / accepted"),
            ("Catalog Missing Description Rate", "Catalog missing description"),
        )
    ):
        card("audit", measure, title, (24 + index * 249, 262, 236, 112))
    table(
        "audit",
        "Latest attempted run: isolated controlled failure; trusted publication retained",
        [
            field("pipeline_audit", "latest_attempt_run", label="Attempted run"),
            field("pipeline_audit", "latest_attempt_status", label="Status"),
            field("pipeline_audit", "latest_attempt_failed_task", label="Failed task"),
            field(
                "pipeline_audit", "latest_attempt_blocked", label="Publication blocked"
            ),
            field("pipeline_audit", "attempt_scope", label="Scope"),
        ],
        (24, 396, 1232, 160),
    )
    table(
        "audit",
        "Rejection reason occurrences (not event count)",
        [
            field("quarantine_reasons", "reason", label="Reason"),
            field("quarantine_reasons", "reason_occurrences", label="Occurrences"),
        ],
        (24, 578, 500, 160),
    )
    table(
        "audit",
        "Silver / Gold reconciliation",
        [
            field("pipeline_audit", "reconciliation_status", label="Status"),
            field("pipeline_audit", "accepted_events", label="Accepted lines"),
            field("pipeline_audit", "distinct_events", label="Distinct source events"),
            field("pipeline_audit", "row_difference", label="Row difference"),
            field("pipeline_audit", "value_difference", label="Value difference"),
        ],
        (548, 578, 708, 160),
    )
    text(
        "audit",
        "Quality finding: 1 of 6 events is quarantined for NEGATIVE_PRICE. Among 5 accepted lines, one missing article retains value 7 and one missing customer retains value 8. The controlled later attempt fails its arrival gate; the trusted 5-line / value-40 publication is unchanged.\nFreshness measures publication age, not current sales. Audit values are refreshed snapshots; sales-page slicers do not change this publication-wide audit.",
        (24, 760, 1232, 122),
        11,
    )
    print(
        json.dumps(
            {
                "project": str(destination / "Ecommerce.pbip"),
                "pages": 2,
                "tables": len(tables),
                "measures": len(measures),
                "visuals": z_index,
            }
        )
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--data-root", default=str(ROOT / "data/phase4/power_bi/larger-001")
    )
    parser.add_argument("--destination", default=str(ROOT / "reports/phase5"))
    parser.add_argument(
        "--model-template", default=str(Path(__file__).with_name("model_template.json"))
    )
    args = parser.parse_args()
    build(args.data_root, args.destination, args.model_template)
