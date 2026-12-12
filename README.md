# E-Commerce Sales Data Pipeline

A personal data engineering project that turns H&M transaction, customer, and product snapshots into reliable tables for sales analysis. The goal is to practice building an end-to-end pipeline that preserves source records, handles retries safely, and checks data quality before publishing results.

## How it works

1. **Bronze:** Load transaction and customer snapshots into PostgreSQL, serve the product snapshot through FastAPI, and ingest both sources with completion checks.
2. **Silver:** Use PySpark and Delta Lake to validate and clean records, remove repeated deliveries, quarantine invalid sales, and join customer and product data.
3. **Gold:** Build a sales star schema for transaction-line counts, exact sales-value totals, channel analysis, and monthly product rankings.

A local Python workflow coordinates these stages, checks that records and totals are preserved, and supports retries and historical backfills. Docker Compose runs the database, API, and worker.

**Stack:** Python, PostgreSQL, FastAPI, PySpark, Delta Lake, SQL, Docker Compose.

## Current scope

Validated with synthetic fixtures and a real H&M sample of 1,000 transaction lines. Full-dataset execution remains unverified. The source interfaces simulate ingestion from static snapshots.

The [Power BI report](reports/phase5/Ecommerce.pbix) presents sales and pipeline quality for the synthetic fixture. See its [refresh guide and validation](docs/phase5_reporting.md).

For a fresh checkout, follow the [tested handoff guide](docs/handoff.md). The [completion record](docs/phase6_gate.md) links decisions, record lineage, failure investigations, and a demo route.

See the [run guide](docs/phase4_architecture.md), [metric definitions](docs/metric_dictionary.md), and [sample validation results](docs/real_sample_validation.md).
