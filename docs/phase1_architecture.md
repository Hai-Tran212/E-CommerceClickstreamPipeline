# Phase 1: bản đồ file và luồng dữ liệu

Phase 1 đã triển khai đủ Unit 1.1–1.7. Phạm vi kiểm chứng là fixture nhỏ đi qua PostgreSQL thật và HTTP thật. PostgreSQL và Catalog API là **source simulator**: mô phỏng nguồn từ snapshot CSV. Đây là static replay; không phải CDC và không khôi phục lịch sử thay đổi khách hàng.

## Đồ thị liên kết file

Mũi tên trong sơ đồ đầu mô tả đường đi của dữ liệu hoặc cấu hình. Các sơ đồ sau mô tả lời gọi hàm/import.

```mermaid
flowchart TD
    CFG[config/phase1.json] --> REG[scripts/phase1/register_sources.py]
    TX[fixtures/phase1/transactions.csv] --> REG
    CU[fixtures/phase1/customers.csv] --> REG
    REG --> SM[data/source_manifests/version/*.json]
    CFG --> RT[scripts/phase1/replay_transactions.py]
    CFG --> RC[scripts/phase1/replay_customers.py]
    SM --> RT
    SM --> RC
    TX --> RT
    CU --> RC
    ID[scripts/phase0/source_identity.py] --> RT
    DDL[sql/001 + 002 + 003] --> APPLY[scripts/phase1/apply_source_schema.py]
    APPLY --> PG[(PostgreSQL source tables)]
    RT --> PG
    RC --> PG
    PG --> SQL[src/ingestion/postgres.py]
    SQLCLI[scripts/phase1/extract_postgres.py] --> SQL
    SQL --> BW[src/ingestion/bronze.py]
    BW --> PQ[data/bronze/.../part-000.parquet]
    BW --> MF[data/bronze/.../manifest.json]
    MF --> CP[data/checkpoints/transactions.json or customers.json]
    CP --> SQL
    BW --> WC[data/bronze/.../completion.json]

    AR[fixtures/phase1/articles.csv] --> REP[apps/catalog_api/repository.py]
    REP --> API[apps/catalog_api/main.py]
    MOD[apps/catalog_api/models.py] --> API
    MOD --> HC[src/ingestion/catalog_client.py]
    API -->|HTTP GET| HC
    HCLI[scripts/phase1/extract_catalog.py] --> LOOP[src/ingestion/catalog.py]
    LOOP --> HC
    HC --> LOOP
    LOOP --> BW
    BW --> JL[data/bronze/.../part-000.jsonl + response.json]
    HC --> ER[data/errors/.../invalid-*.json]

    ENV[.env local / .env.example shared] --> SET[src/ingestion/settings.py]
    SET --> RT
    SET --> RC
    SET --> SQLCLI
    SET --> HCLI
    ROLE[scripts/phase1/setup_source_roles.py] --> PG
    SET --> ROLE
```

`postgres.py` và `catalog.py` dùng chung `bronze.py`. Hai nguồn SQL có checkpoint độc lập. Catalog dùng token trong một lần acquisition; khi acquisition thất bại, lần thử mới bắt đầu từ trang đầu của cùng snapshot. Token Catalog không dùng làm checkpoint của PostgreSQL.

## Danh sách file và trách nhiệm

| File | Trách nhiệm | Đọc tiếp / gọi đến |
|---|---|---|
| [config/phase1.json](../config/phase1.json) | Đường dẫn snapshot, version, batch, publication time, chunk size | Hai replay loader và register script |
| [.env.example](../.env.example) | Mẫu cấu hình công khai; mật khẩu để ở `.env` | `settings.py` |
| [settings.py](../src/ingestion/settings.py) | Đọc dotenv, resolve path, kiểm tra timezone, mở kết nối theo vai trò | Các CLI, role setup |
| [001_source_transactions.sql](../sql/001_source_transactions.sql) | Raw sales và metadata | `apply_source_schema.py` |
| [002_source_customers.sql](../sql/002_source_customers.sql) | Raw customer snapshot và metadata | `apply_source_schema.py` |
| [003_source_cursor_indexes.sql](../sql/003_source_cursor_indexes.sql) | Hai composite indexes khớp thứ tự phân trang | `postgres.py` |
| [apply_source_schema.py](../scripts/phase1/apply_source_schema.py) | Áp dụng cả nhóm DDL trong transaction của owner | Ba file SQL |
| [register_sources.py](../scripts/phase1/register_sources.py) | Đăng ký checksum chủ động, không ghi đè registration khác | `checksum_practice.py` |
| [checksum_practice.py](../scripts/phase1/checksum_practice.py) | Hash SHA-256 toàn bộ byte của file | Registration, replay, repository, Bronze |
| [source_identity.py](../scripts/phase0/source_identity.py) | ID từ version + logical filename + vị trí parsed row | Transaction replay |
| [replay_transactions.py](../scripts/phase1/replay_transactions.py) | Validate manifest, tạo tuple, commit từng chunk, kiểm tra retry/conflict | PostgreSQL, identity helper |
| [replay_customers.py](../scripts/phase1/replay_customers.py) | Giữ `FN`, `Active`, age, postal code nguyên dạng; retry snapshot an toàn | PostgreSQL, manifest validator |
| [extract_postgres.py](../scripts/phase1/extract_postgres.py) | CLI nhận source/run/window/page size | `postgres.py` |
| [postgres.py](../src/ingestion/postgres.py) | Vòng lặp keyset, serialize timestamp, lineage, checkpoint | `bronze.py` |
| [models.py](../apps/catalog_api/models.py) | Pydantic contract: 25 article fields và page envelope | Server, client |
| [repository.py](../apps/catalog_api/repository.py) | Load CSV một lần, kiểm tra ID, sort, token gắn checksum snapshot | API routes |
| [main.py](../apps/catalog_api/main.py) | Startup, `/health`, detail/list routes, HTTP status | Repository và models |
| [extract_catalog.py](../scripts/phase1/extract_catalog.py) | CLI mở HTTPX client có timeout | `catalog.py`, `catalog_client.py` |
| [catalog_client.py](../src/ingestion/catalog_client.py) | Một request, retry có giới hạn, validate, lưu evidence lỗi | HTTPX, Tenacity, models |
| [catalog.py](../src/ingestion/catalog.py) | Đi hết token, kiểm tra snapshot/thứ tự, thêm lineage | Client và Bronze writer |
| [bronze.py](../src/ingestion/bronze.py) | Attempts, staging, read-back, checksums, page/window completion | Parquet, JSONL, JSON metadata |
| [setup_source_roles.py](../scripts/phase1/setup_source_roles.py) | Tạo service roles, grant quyền, sinh secret local nếu thiếu | PostgreSQL owner |
| [check_source_permissions.py](../scripts/phase1/check_source_permissions.py) | Chứng minh SELECT được / INSERT bị từ chối | Disposable table, report local |
| [check_source_constraints.py](../scripts/phase1/check_source_constraints.py) | Probe constraint bằng temporary tables | DDL, report local |
| [verify_phase1.py](../scripts/phase1/verify_phase1.py) | Bài gate fixture qua SQL/HTTP thật; so sánh đầy đủ raw values và crash/retry | Các component trên |

## Luồng 1: CSV → source PostgreSQL

```mermaid
flowchart LR
    A[main/settings] --> B[validate_source_manifest]
    B --> C[connect_database writer]
    C --> D[replay_csv / DictReader]
    D --> E[build_record_value / source_id]
    E --> F[chunk list]
    F --> G[process_chunk / transaction]
    G --> H{SELECT existing ID}
    H -->|chưa có| I[INSERT]
    H -->|payload giống| J[already_present]
    H -->|payload khác| K[raise / rollback cả chunk]
    I --> L[commit chunk]
    J --> L
```

Trước khi mở kết nối, loader so sánh registration với file thật. Manifest không tự thay đổi để chấp nhận file mới. `build_record_value()` tạo tuple mười giá trị cho transactions. Row number tăng xuyên suốt file; đổi chunk size không đổi ID.

Customer có sẵn `customer_id`, vì vậy không cần hash row number làm khóa customer. So sánh cả bảy raw fields khi retry. Trong Phase 1 này, customer snapshot cố định: customer ID cũ với payload khác là conflict, không phải một bản cập nhật lịch sử được chấp nhận tự động. Timestamp và batch ID đã lưu được giữ nguyên khi identical retry.

## Luồng 2: PostgreSQL → Parquet Bronze → checkpoint

```mermaid
flowchart TD
    A[extract_postgres.py main] --> B[connect_database extractor]
    B --> C[extract_postgres]
    C --> D[Đọc checkpoint riêng của source]
    D --> E[read_page / parameterized SQL]
    E --> F{Có rows?}
    F -->|Có| G[Đổi timestamp thành ISO string / thêm lineage]
    G --> H[write_batch vào .incomplete]
    H --> I[Đọc lại / so sánh / checksum]
    I --> J[Rename directory / finalize manifest.json]
    J --> K[verify_manifest]
    K --> L[atomic_json checkpoint]
    L --> E
    F -->|Không| M[finish_window / completion.json]
```

Transactions dùng `(available_at, source_record_id)`; customers dùng `(updated_at, customer_id)`. So sánh tuple xét timestamp trước, rồi ID khi timestamp bằng nhau. `WHERE`, `ORDER BY`, index dùng cùng thứ tự đó. Trang đầu không có lower predicate. Mọi trang đều có cùng `window_end` để giới hạn cửa sổ.

`read_page()` chỉ `fetchall()` một trang tối đa `page_size`; không lấy toàn bộ bảng vào RAM. Các identifier SQL lấy từ dictionary cố định `SOURCES`; dữ liệu runtime được truyền bằng `%s`.

Checkpoint chứa cursor đã hoàn tất, source/version/file, run ID và đường dẫn manifest chứng minh cursor đó. Khi resume, code xác minh manifest và cursor trước khi đọc tiếp. Đây là checkpoint local; đường dẫn tuyệt đối trong checkpoint không được thiết kế để chuyển nguyên sang máy khác.

Hai source độc lập: chạy xong transactions không có nghĩa customers đã chạy. `transactions.json` không được dùng để suy ra tiến độ customers.

## Luồng 3: CSV catalog → HTTP API → JSONL Bronze

```mermaid
flowchart TD
    A[Uvicorn / main.py lifespan] --> B[CatalogRepository đọc CSV một lần]
    B --> C[Kiểm tra ID / sort / freeze checksum version]
    C --> D[GET /v1/articles]
    E[extract_catalog.py] --> F[extract_catalog loop]
    F --> G[CatalogClient.page]
    G --> H[Tenacity / request_once]
    H -->|HTTP GET| D
    D --> I[raise_for_status]
    I --> J[ArticlePage.model_validate]
    J --> F
    F --> K[Kiểm tra thứ tự / snapshot / token]
    K --> L[write_batch JSONL + response.json]
    L --> M{next_page_token?}
    M -->|Có| G
    M -->|null| N[finish_window]
```

API giữ đủ 25 source fields khi CSV cung cấp đủ fields. Optional field bị omit vẫn được chấp nhận; không tự biến missing description thành lỗi. CSV blank `""` vẫn là `""`; optional field thật sự bị omit không bị tự thêm vào evidence. Mỗi trang thành công giữ thêm `response.json` chứa JSON envelope gốc; đây là giữ cấu trúc/giá trị JSON, không hứa giữ nguyên byte HTTP hay whitespace của response.

Token chứa checksum snapshot và ID cuối, mã hóa Base64. Base64 là encoding, không phải mã hóa bảo mật. Token từ snapshot khác, token lỗi hoặc vị trí không tồn tại bị trả 400. Page size ngoài 1–100 trả 422; article detail không tồn tại trả 404. Health chỉ thành công sau khi repository đã load.

Client retry timeout/network và 429/500/502/503/504, tối đa ba attempts mặc định. 404, malformed JSON và Pydantic validation error thất bại ngay. `Retry-After` hợp lệ được tôn trọng; nếu vượt 30 giây, client dừng batch thay vì retry sớm. Giá trị header sai dùng bounded exponential backoff. Timeout HTTPX là giới hạn từng loại chờ, không phải deadline tổng cho cả acquisition.

Lỗi được lưu dưới `data/errors/` hoặc thư mục gate. Evidence có run, route, hash token/body, status, một preview đã redact và validation reason không chứa input. Giới hạn 4096 byte; không lưu authentication headers. Một phản hồi lỗi không được coi là catalog rỗng.

## Ba loại metadata không được nhầm

| File | Thời điểm tạo | Ý nghĩa |
|---|---|---|
| `data/source_manifests/<version>/*.json` | Đăng ký input trước replay | File CSV/version nào được phép đưa vào nguồn mô phỏng |
| `data/bronze/<source>/<run>/attempt-N/batch-N/manifest.json` | Sau khi output một trang đã được đọc lại và kiểm tra | Trang này đã hoàn tất; có thể là một physical retry delivery |
| `data/bronze/<source>/<run>/completion.json` | Sau khi đã đọc hết cửa sổ/catalog | Toàn bộ logical window đã hoàn tất; tham chiếu chuỗi page manifests không đếm lại retry copies |
| `data/checkpoints/<source>.json` | Sau page manifest | Vị trí SQL tiếp theo có thể resume |
| `data/bronze/<source>/<run>/run.json` | Khi bắt đầu logical run | Kế hoạch cố định: lower cursor ban đầu, upper boundary, source/version, page size |

Một `run_id` cố định cho một kế hoạch. Retry tạo `attempt-0002`, `attempt-0003`… thay vì ghi đè evidence cũ. Đổi window/page size/source version cần run ID mới; đổi version còn cần state directory phù hợp. Hai nguồn có thể dùng cùng run ID vì nằm dưới hai source directories.

`completed_manifests()` liệt kê mọi page delivery hợp lệ, bao gồm retry copies. `completed_windows()` xác minh và liệt kê window completion records. Silver sau này nên bắt đầu từ completed windows và các page manifests được chúng tham chiếu; nếu xử lý mọi physical delivery thì phải áp dụng identity/retry policy của source contract.

## Crash và recovery

Thứ tự bắt buộc:

```text
read page
→ write staging output
→ read back + compare values + calculate checksums
→ finalize page manifest
→ verify completed page
→ save checkpoint
→ read next page
→ publish window completion
```

| Điểm dừng | Điều còn lại | Retry làm gì? |
|---|---|---|
| Trước page manifest | `.incomplete` có thể còn file; checkpoint cũ | Bỏ qua incomplete, đọc lại từ checkpoint |
| Sau page manifest, trước checkpoint | Có completed page; checkpoint cũ | Giao lại trang đó bằng attempt mới; ID nguồn giữ nguyên |
| Sau checkpoint, trước trang kế | Completed page và checkpoint mới | Tiếp tục sau cursor đã lưu |
| Sau trang cuối, trước window completion | Checkpoint cuối đã lưu | Query trả rỗng; nối chuỗi manifests rồi publish completion |

Gate đã đo với 3 transaction rows/page size 2: crash trước manifest rồi retry có 3 completed deliveries; crash sau manifest rồi retry có 5 deliveries nhưng đúng 3 distinct source IDs, không thiếu ID. Window completion đếm 3 rows từ một chuỗi trang liên tục. Điều này là giao dữ liệu ít nhất một lần, chưa phải đảm bảo exactly-once trên mọi lớp.

Local rename/replace giúp tránh file JSON nửa chừng khi process dừng. Code flush/fsync JSON trước replace; không khẳng định đảm bảo mọi kiểu mất điện, lỗi ổ đĩa hay cloud object-store semantics. Không dùng protocol rename này nguyên xi cho S3.

## Quyền và config

| Vai trò | Dùng ở đâu? | Quyền cần thiết |
|---|---|---|
| Owner từ `POSTGRES_*` | Tạo schema, bảng/index, role và probe table | Quyền setup local |
| Writer từ `WRITER_*` | Hai replay loaders | SELECT/INSERT hai source tables |
| Extractor từ `EXTRACTOR_*` | SQL extractor | USAGE schema, SELECT source tables |

Missing extractor credentials gây lỗi; không tự dùng tài khoản owner thay thế. Role setup sinh mật khẩu ngẫu nhiên vào `.env` local khi thiếu. Không cấp UPDATE/DELETE cho writer trong mô hình immutable snapshot này. Future SELECT default grant chỉ áp dụng với bảng do owner chạy setup tạo; owner khác cần cấu hình riêng.

`check_source_permissions.py` tạo disposable table có tên ngẫu nhiên, dùng extractor SELECT, thử INSERT và bắt `InsufficientPrivilege` 42501. Transaction lỗi đã rollback trước khi SELECT lại. Cuối cùng owner xóa đúng probe table đó; dữ liệu sales/customer không bị xóa.

## Giả định vận hành cần đọc trước khi dùng dữ liệu lớn

- Một replay writer và một extractor cho mỗi source/state directory. Chưa có distributed lock hay điều phối nhiều worker.
- Replay hoàn tất các chunk của batch trước khi extract; không publish thêm record có key nằm sau lưng cursor. Batch sau phải có timestamp lớn hơn upper boundary trước đó. Composite key giải quyết ties, không tự giải quyết late commits.
- Một snapshot version cố định cho nguồn mô phỏng trong bài lab. `_source_version` là version cấu hình của snapshot đó; schema hiện tại không phải registry nhiều version trộn chung. Muốn chuyển snapshot, chuẩn bị môi trường nguồn/state riêng và đăng ký version mới; không chỉ đổi tên version trong config rồi trộn dữ liệu vào bảng cũ.
- Customer updates/corrections/deletes và CDC thực không nằm trong Phase 1.
- Chưa chạy replay toàn bộ 31 triệu transaction rows. Loader từng-row dễ đọc nhưng sẽ chậm ở quy mô đó; tối ưu bulk load là công việc sau khi đã hiểu đúng logic.
- Raw strings được giữ nguyên; parse giá, ngày, age và quy tắc chất lượng thuộc Silver. Unresolved lookup không gây foreign-key rejection tại nguồn.

## Cách tự đọc và giải thích lại

Đọc theo bốn vòng thay vì đọc hết mọi file cùng lúc:

1. `config/phase1.json` → `register_sources.py` → hai replay loaders → `source_identity.py`. Giải thích một CSV row trở thành tuple và source record như thế nào.
2. `extract_postgres.py` → `postgres.py` → `bronze.py`. Theo dõi một trang có hai rows từ query đến manifest và checkpoint.
3. `models.py` → `repository.py` → `main.py` → `catalog_client.py` → `catalog.py`. Theo dõi một page token từ server sang client rồi trở lại server.
4. `setup_source_roles.py` → `check_source_permissions.py` → `verify_phase1.py` → các tests. Giải thích điều gì đã được quan sát, điều gì chỉ là giả định của lab.

Bạn có thể giải thích lại theo sáu câu sau. MCQ và coding challenge sẽ đưa sau phần phân tích của bạn:

1. Ai đọc CSV? Ai chỉ đọc SQL/HTTP? Vì sao chia như vậy?
2. File checksum, source record ID, page token và checkpoint khác nhau thế nào?
3. Vì sao SQL cursor cần cả timestamp và ID? Trang đầu khác trang sau ở đâu?
4. Chính xác lúc nào checkpoint được ghi? Crash trước/sau manifest khác nhau ra sao?
5. API server, client validation và Bronze writer đảm nhiệm ba việc gì khác nhau?
6. Manifest một trang và completion cả window khác nhau thế nào? Silver nên tìm dữ liệu từ đâu?

## Kiểm chứng

Kết quả quan sát ngày 2026-11-07: Ruff đạt; **72 tests passed** gồm các kiểm thử PostgreSQL được bật; gate SQL/HTTP thật đạt với 3 transactions, 3 customers, 3 articles và so sánh đầy đủ raw values. TestClient hiện phát một upstream Starlette deprecation warning; các kiểm thử vẫn đạt. Chưa suy rộng kết quả fixture thành kiểm chứng toàn bộ dataset.

- `tests/phase0/`: giữ các kiểm thử foundation trước đó.
- `tests/phase1/test_replay_transactions.py`: identity/retry/conflict/manifest/chunk rollback.
- `tests/phase1/test_source_registration.py`: registration lặp an toàn và từ chối source drift.
- `tests/phase1/test_source_constraints.py`: schema, raw types, indexes, accepted/rejected probes.
- `tests/phase1/test_postgres_extraction.py`: keyset ties, upper window, independent checkpoints, crash recovery, customer retry và permissions.
- `tests/phase1/test_catalog_api.py`: routes, snapshot/token, fields, omitted description, bad requests.
- `tests/phase1/test_catalog_client.py`: transient/permanent failures, invalid models, timeouts và Retry-After.
- `tests/phase1/test_bronze.py`: read-back, checksum corruption, incomplete exclusion và API acquisition.
- `scripts/phase1/verify_phase1.py`: fixture gate qua PostgreSQL + local HTTP thật; report nằm ở đường dẫn được `data/probes/phase1_latest.json` tham chiếu.

Lệnh chạy ở [README](../README.md). Các semantics tham khảo: [HTTPX timeouts](https://www.python-httpx.org/advanced/timeouts/), [Tenacity](https://tenacity.readthedocs.io/en/latest/), [FastAPI lifespan](https://fastapi.tiangolo.com/advanced/events/), [PostgreSQL default privileges](https://www.postgresql.org/docs/16/sql-alterdefaultprivileges.html).
