# Kiểm thử sample từ real H&M dataset

Ngày chạy: **10/11/2026**. Mục tiêu là kiểm tra pipeline hiện có bằng dữ liệu thật
ở phạm vi nhỏ trước khi chạy lớn hơn. Không thay đổi code trong `src/`, Spark
session settings hay SQL metrics để làm sample pass.

**Kết quả: PASSED** cho cả pipeline và independent verification. Report thực tế
ở `data/real_sample/head-1000-v1/verification.json`; input/provenance ở `sample.json`;
logs ở `logs/pipeline.log`, `logs/verification.log` và `logs/replay-repeat.log`.

| Kiểm tra đã chạy | Quan sát |
|---|---|
| SQL/HTTP acquisition | 10 transaction pages, 4 customer pages, 9 catalog pages; HTTP retry0 |
| Raw field conservation | Bronze multiset khớp sample CSV ở cả ba nguồn |
| Accepted / quarantine / identity exceptions | 1.000 / 0 / 0 |
| Gold IDs và per-event payload | Đúng đủ 1.000, kể cả 94 repeated-business-value occurrences |
| Exact Sales Value | `30.1533389830508462772` |
| Known purchasing customers | 302 |
| Unknown article/customer sales | 0 / 0; affected value0 / 0 |
| Warning thực tế | 9/815 articles thiếu description; 1 customer có age warning; không reject sales |
| Source replay lần hai | Inserted0, already present1.000 |
| Workflow retry cùng run ID | Checkpoint, completion và publication checksum không đổi |

SQL summary và daily cùng trả 1.000 lines/value như trên. Channel SQL khớp phép
tính độc lập từ raw strings:

| Channel code | Lines | Exact value |
|---|---:|---:|
| `1` | 284 | `8.377999999999999573600` |
| `2` | 716 | `21.775338983050846703600` |

Không gán ý nghĩa cửa hàng/online hay currency cho các code/value chưa được xác
nhận. Native source decimal strings được giữ nguyên, không round trước đối soát.

Runtime đã chạy: Python3.11.14, Java11, Spark3.5.7, Delta3.3.2, `local[2]`, UTC,
image `sha256:9348ffbab91fece1765aa6462a422e17e581756dd3d11917f6950208612e1ca3`.
Task logs ghi Silver khoảng213,32 giây, Gold152,79 giây trong lần chạy này, gồm
các controls/write/readback của pipeline trên Docker/Windows bind mounts. Đây là
elapsed time của một smoke test, không phải benchmark hoặc dự báo full dataset.

## Chọn sample

`scripts/validation/prepare_real_sample.py` lấy **1.000 parsed transaction rows
đầu tiên**, giữ nguyên thứ tự và giá trị của năm source fields. Sau đó script
đọc tuần tự `customers.csv` và `articles.csv`, chỉ ghi những lookup records được
sample tham chiếu. Đây là CSV streaming bằng Python; không dùng Spark để sampling.

| Nguồn / scope | Kết quả |
|---|---:|
| Transactions | 1.000 |
| Customers được tham chiếu và tìm thấy | 302 |
| Articles được tham chiếu và tìm thấy | 815 |
| Business date | 20/09/2018 |
| Lookup keys bị thiếu | 0 |
| Lượt lặp bộ giá trị nghiệp vụ ngoài lần đầu | 94 |

Các rows có cùng date/customer/article/price/channel vẫn có source occurrence
identity riêng. Không dùng `dropDuplicates` trên bộ giá trị nghiệp vụ để loại
94 lượt mua này. Source row positions là 0–999, không tính header; identity dùng
sample version `hm-head-1000-v1`, logical filename `transactions.csv` và row number.
Version này phân biệt sample với một lần chạy full nguồn trong tương lai.

Input được lấy từ ba CSV thật đã tải ở `data/raw/`. Raw directory được mount
read-only. Sample CSV, registered checksums, config, logs, Bronze và Delta outputs
đều nằm trong ignored `data/real_sample/head-1000-v1/`, không đưa real records vào Git.
`sample.json` giữ số dòng, cách chọn, kích thước source files và SHA256 của từng
sample CSV. Verifier còn so lại 1.000 rows với prefix của original transactions.
Đây không phải phép hash/scan toàn bộ transaction file 3,49 GB.

## Cách chạy lại

Từ `ecommerce/`, dùng Docker Desktop và `.env` có owner/writer/extractor credentials
đã thiết lập ở Phase 1. Dùng image `ecommerce-phase4:local` hiện có; nếu thiếu,
build theo [Phase 4](phase4_architecture.md). Compose project riêng
`ecommerce-real-sample` có PostgreSQL database `ecommerce_real_sample`, catalog
riêng và output riêng. Không tái dùng tables/checkpoints của fixture.

Chuẩn bị chỉ chạy lần đầu; nếu folder sample tồn tại, script từ chối ghi đè và
operator dùng config/evidence đã lưu:

```powershell
docker compose -p ecommerce-real-sample -f docker-compose.real-sample.yaml run --rm --no-deps worker python -m scripts.validation.prepare_real_sample
docker compose -p ecommerce-real-sample -f docker-compose.real-sample.yaml up -d postgres catalog_api
docker compose -p ecommerce-real-sample -f docker-compose.real-sample.yaml run --rm worker python -m scripts.phase1.apply_source_schema
docker compose -p ecommerce-real-sample -f docker-compose.real-sample.yaml run --rm worker python -m scripts.phase1.setup_source_roles
docker compose -p ecommerce-real-sample -f docker-compose.real-sample.yaml run --rm worker python -m scripts.phase1.register_sources --config data/real_sample/head-1000-v1/replay.json
docker compose -p ecommerce-real-sample -f docker-compose.real-sample.yaml run --rm worker python -m scripts.phase1.replay_transactions --config data/real_sample/head-1000-v1/replay.json
docker compose -p ecommerce-real-sample -f docker-compose.real-sample.yaml run --rm worker python -m scripts.phase1.replay_customers --config data/real_sample/head-1000-v1/replay.json
docker compose -p ecommerce-real-sample -f docker-compose.real-sample.yaml run --rm worker python -m scripts.phase4.run_pipeline --config data/real_sample/head-1000-v1/workflow.json
docker compose -p ecommerce-real-sample -f docker-compose.real-sample.yaml run --rm worker python -m scripts.validation.verify_real_sample
```

Compose mount và verifier được chốt cho sample mặc định1.000 rows. Tham số row
count tùy chọn của preparation chỉ đổi việc chọn CSV; muốn chạy size khác phải
chọn rõ paths/scope tương ứng và thu evidence mới.

SQL và API đều page_size100; replay chunk_size100. Replay availability được mô
phỏng ở `2026-11-10T01:00:00Z`; đây không phải ngày mua hàng hay dữ liệu live.
Catalog API đọc sample articles và version bằng checksum của chính file đó.

## Kiểm tra kết quả

Oracle tính trực tiếp từ raw sample bằng Python `Decimal`, precision50. Verifier
không lấy Gold totals làm expected totals. Các checks chính:

1. Sample checksum và 1.000 transactions khớp original CSV prefix.
2. Từng raw field qua PostgreSQL/HTTP → Bronze giữ đúng multiset, kể cả repeated
   business values; số trang source đúng completed manifests.
3. Gold có đúng source IDs, per-event date/customer/article/channel/value, và
   `transaction_count=1`. Không chỉ so tổng count và tổng value.
4. Summary SQL, daily SQL và channel SQL khớp oracle Python về count/value;
   số known purchasing customers được kiểm tra riêng.
5. Unknown row/value exposure khớp lookup availability; reconciliation, quality
   gate và final workflow publication đều thành công.
6. Retry cùng logical run giữ nguyên checkpoint, workflow completion và publication
   checksum. Replay transaction lần hai không thêm source rows.

Verifier dùng `collect()` có giới hạn trên **sample 1.000 facts** để so với oracle
Python. Đây là code kiểm thử nhỏ. Pipeline transformations và cách ghi/readback
Delta tiếp tục dùng implementation phase 2–3; không thêm UDF, repartition/tuning,
framework hoặc dependency mới.

## Phạm vi kết luận

Sample là prefix của **một ngày**, không phải random sample và không đại diện mọi
ngày, mọi lỗi hoặc toàn bộ 31 triệu transactions. Matching lookup selection cũng
có nghĩa test này không cố tình tạo missing lookups. Các fault/quarantine/Unknown
scenarios đã có fixture gates riêng; số warning thật vẫn được giữ trong report.

Chạy thành công sample này không phải bằng chứng full-dataset performance,
Databricks/cloud deployment hay current-source freshness. Tiếp tục giữ các kết
luận đó riêng với kết quả real-data smoke test.
