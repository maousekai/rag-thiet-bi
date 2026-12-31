# Bộ dữ liệu chuẩn hóa song ngữ Anh – Việt (`datasets/`)

Thư mục này lưu **khung chuẩn hóa (schema), từ điển thuật ngữ, danh mục đối chiếu sách tiếng Anh và các tập dữ liệu hạt giống song ngữ** cho 5 hãng đã chuẩn hóa (**Samsung, LG, Electrolux** — máy giặt; **Panasonic, Daikin** — điều hòa).

Mọi tệp trong `datasets/` tách biệt hoàn toàn với `data/` để giữ nguyên mã khóa [`evaluation.lock`](../evaluation.lock) và bằng chứng đánh giá v1/v2.

## Cấu trúc thư mục

- `schema/` — 4 lược đồ JSON Schema (Draft 2020-12) chuẩn hóa trung lập ngôn ngữ:
  - `canonical_manual.schema.json`: Thẻ tri thức mã lỗi / triệu chứng / hướng dẫn sử dụng có `sources.vi`, `sources.en`, `i18n.vi`, `i18n.en`.
  - `safety_sample.schema.json`: Tập dữ liệu lớp an toàn 5 nhãn (`emergency_gas`, `emergency_fire_electric`, `stop_water_leak`, `stop_internal_work`, `safe_normal`).
  - `dialogue_act.schema.json`: Tập dữ liệu hành vi hội thoại nhiều lượt song ngữ (12 intent).
  - `eval_case.schema.json`: Tập kiểm thử song ngữ độc lập `eval_v3` theo 4 lát cắt (`vi`, `en`, `code_mixed`, `cross_lingual`).
- `glossary_en_vi.json` — Bảng enum chuẩn trung lập ngôn ngữ (`device_type`, `form_factor`, `fix_level`) và từ điển thuật ngữ bảng điều khiển / triệu chứng / an toàn EN–VI.
- `manuals_manifest_en.csv` — Theo dõi trạng thái bản tiếng Anh của toàn bộ 29 sách / 93 model (20 sách có sẵn phần EN trong cùng PDF, 9 sách cần bổ sung PDF EN chính hãng). Không tự đánh dấu `en_verified=1` khi chưa đối chiếu ảnh trang PDF.
- `canonical_cards_en.jsonl` — 24 thẻ tri thức song ngữ chuẩn hóa (16 mã lỗi, 4 triệu chứng, 4 hướng dẫn sử dụng của cả 5 hãng) tuân thủ lược đồ `canonical_manual.schema.json` và quy tắc ADR-0001.
- `safety_en_vi.jsonl` — Hạt giống 50 mẫu an toàn & ca biên phủ định (EN / VI / Mixed) chia 3 tập `train`, `dev`, `eval_v3`.
- `dialogue_acts.jsonl` — Hạt giống 34 mẫu hành vi hội thoại nhiều lượt (EN / VI / Mixed).
- `eval_v3/bilingual_eval_seed.jsonl` — Hạt giống 24 ca đánh giá song ngữ độc lập, không trùng với `data/questions.csv`.

## Nguyên tắc dữ liệu & bản quyền

1. **Giữ PDF gốc và dữ liệu thô ngoài Git** (đặt trong `work/`). Chỉ commit dữ liệu đã chuẩn hóa, metadata đối chiếu (`sha256`, số trang) và các mẫu có giấy phép mở rõ ràng (`CC0-1.0`, `Public Domain`, `MIT`, v.v.).
2. **Không đưa bước tháo máy vào hướng dẫn tự sửa** theo [`docs/adr/0001-an-toan.md`](../docs/adr/0001-an-toan.md). Khi khai thác nguồn công khai như MyFixit/iFixit, chỉ trích xuất mô tả triệu chứng hoặc gán nhãn `stop_internal_work`.
3. **Không rò rỉ dữ liệu giữa `train`/`dev` và `eval_v3`**, không lấy lại câu hỏi từ `data/questions.csv`.

## Lệnh kiểm tra

```powershell
python -m tools.sync_manuals_manifest
python -m tools.audit_en_manuals --list
python -m tools.validate_bilingual
python -m tools.eval_safety_bilingual --split all
python -m tools.eval_dialogue_acts --split all
python -m tools.eval_bilingual_nlu
python -m unittest discover -s tests -p "test_*bilingual*.py" -v
```

### Kiểm toán trang tiếng Anh cho 20 PDF song ngữ sẵn có (cần mạng & `pymupdf`)

```powershell
# Kiểm tra một sách cụ thể và xuất ảnh 200 DPI vào work/audit-en/<book>/
python -m tools.audit_en_manuals --book daikin

# Quét toàn bộ 20 PDF đã có sẵn phần tiếng Anh (không tự bật en_verified=1)
python -m tools.audit_en_manuals --all-embedded
```

### Nhập dữ liệu từ nguồn công khai (đặt file gốc trong `work/`)

```powershell
# CPSC SaferProducts (CSV/JSONL) -> safety_en_vi.jsonl
python -m tools.ingest_bilingual --source cpsc --input work/cpsc.csv --output datasets/safety_en_vi.jsonl --split train --append --dry-run

# Amazon Appliances Q&A / Reviews (JSONL) -> dialogue_acts.jsonl
python -m tools.ingest_bilingual --source amazon --input work/amazon_appliances.jsonl --output datasets/dialogue_acts.jsonl --split train --append --dry-run

# MyFixit / iFixit (JSONL) -> stop_internal_work trong safety_en_vi.jsonl (tuân thủ ADR-0001)
python -m tools.ingest_bilingual --source myfixit --input work/myfixit.jsonl --output datasets/safety_en_vi.jsonl --split train --append --dry-run
```
