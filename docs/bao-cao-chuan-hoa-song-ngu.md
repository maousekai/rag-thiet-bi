# Báo cáo triển khai · Khung chuẩn hóa dữ liệu song ngữ Anh – Việt (Phase 1)

**Ngày thực hiện:** 29/12/2026  
**Phạm vi:** 5 hãng đã chuẩn hóa (**Samsung, LG, Electrolux** — máy giặt; **Panasonic, Daikin** — điều hòa), toàn bộ 29 sách / 93 model. Ưu tiên chuẩn hóa lớp Text/RAG trước, giữ nguyên hoàn toàn [`evaluation.lock`](../evaluation.lock) và `data/`.

---

## 1. Các chức năng và thành phần đã hoàn thành

### 1.1. Lược đồ chuẩn hóa trung lập ngôn ngữ (`datasets/schema/`)
- [`datasets/schema/canonical_manual.schema.json`](../datasets/schema/canonical_manual.schema.json): Định nghĩa thẻ tri thức chuẩn hóa (`code`, `symptom`, `guide`) tách khóa trung lập ngôn ngữ (`device_type`, `form_factor`, `fix_level`) khỏi nguồn trích dẫn (`sources.vi`, `sources.en`) và nội dung hiển thị (`i18n.vi`, `i18n.en`).
- [`datasets/schema/safety_sample.schema.json`](../datasets/schema/safety_sample.schema.json): Định nghĩa mẫu dữ liệu lớp an toàn 5 nhãn (`emergency_gas`, `emergency_fire_electric`, `stop_water_leak`, `stop_internal_work`, `safe_normal`), hỗ trợ cờ ca biên phủ định `is_adversarial` và giấy phép nguồn.
- [`datasets/schema/dialogue_act.schema.json`](../datasets/schema/dialogue_act.schema.json): Định nghĩa mẫu hành vi hội thoại nhiều lượt song ngữ (12 intent: `next`, `repeat`, `why`, `risk`, `solved`, `handoff`, `source`, `all`, `device_identity`, `greeting`, `usage_guide`, `new_issue`).
- [`datasets/schema/eval_case.schema.json`](../datasets/schema/eval_case.schema.json): Định nghĩa ca kiểm thử độc lập `eval_v3` theo 4 lát cắt ngôn ngữ (`vi`, `en`, `code_mixed`, `cross_lingual`).

### 1.2. Từ điển thuật ngữ & Danh mục đối chiếu 29 sách song ngữ
- [`datasets/glossary_en_vi.json`](../datasets/glossary_en_vi.json): Chuẩn hóa ánh xạ enum (`washing_machine`, `air_conditioner`, `front_load`, `top_load`, `wall_split`, `self_fix`, `try_then_call`, `call_technician`), biến thể tên 5 hãng và 19 nhóm thuật ngữ bảng điều khiển / triệu chứng / an toàn EN–VI gắn mã lỗi liên quan.
- [`datasets/manuals_manifest_en.csv`](../datasets/manuals_manifest_en.csv): Tự động tổng hợp đầy đủ **29 sách / 93 model** từ `data/manifest.csv` và `src/library/extra_manuals.json`:
  - **20/29 sách** có sẵn phần tiếng Anh trong cùng tệp PDF (`embedded_in_vi_pdf`), giữ nguyên `vi_sha256` và `en_sha256`.
  - **9/29 sách** đơn ngữ VI (`needs_en_pdf`: 5 LG, 2 Samsung, 2 Electrolux) cần bổ sung PDF tiếng Anh chính hãng.
  - Toàn bộ đặt `en_verified=0` cho tới khi đối chiếu ảnh trang PDF trực tiếp.

### 1.3. Các tập dữ liệu hạt giống song ngữ (EN / VI / Code-mixed)
- [`datasets/safety_en_vi.jsonl`](../datasets/safety_en_vi.jsonl): 50 mẫu an toàn & ca biên phủ định (đủ 5 nhãn, chia `train` / `dev` / `eval_v3`, không rò rỉ chéo tập).
- [`datasets/dialogue_acts.jsonl`](../datasets/dialogue_acts.jsonl): 34 mẫu hành vi hội thoại nhiều lượt song ngữ (đủ 12 intent, chia `train` / `dev` / `eval_v3`).
- [`datasets/eval_v3/bilingual_eval_seed.jsonl`](../datasets/eval_v3/bilingual_eval_seed.jsonl): 24 ca đánh giá độc lập chia 4 lát cắt (`vi`, `en`, `code_mixed`, `cross_lingual`), không trùng câu hỏi nào với `data/questions.csv`.
- [`datasets/README.md`](../datasets/README.md): Tài liệu mô tả cấu trúc, nguyên tắc bản quyền và lệnh kiểm tra.

### 1.4. Công cụ đồng bộ, kiểm chuẩn và kiểm thử tự động
- Không dùng thư viện ngoài (100% Python standard library) để chạy được ngay trên mọi môi trường Python 3.11+.

---

## 2. Vị trí tệp và hàm đã tạo / chỉnh sửa

> Lưu ý: Không chỉnh sửa bất kỳ tệp nào trong `data/` hoặc 8 module lõi bị khóa bởi `evaluation.lock`.

| Tệp | Trạng thái | Danh sách hàm / lớp chính & vai trò |
|---|---|---|
| [`tools/sync_manuals_manifest.py`](../tools/sync_manuals_manifest.py) | Tạo mới | • `map_device_type()` (L56–L58): Chuyển nhãn thiết bị tiếng Việt sang enum `washing_machine` / `air_conditioner`.<br>• `map_form_factor()` (L61–L67): Chuẩn hóa kiểu cửa/dàn lạnh (`front_load`, `top_load`, `wall_split`).<br>• `build_manifest_row()` (L70–L113): Dựng bản ghi đối chiếu sách, bảo toàn các dòng đã `en_verified=1`.<br>• `load_source_entries()` (L116–L140): Đọc toàn bộ 29 sách từ `data/manifest.csv` và `src/library/extra_manuals.json`.<br>• `sync_manifest()` (L143–L160) & `main()` (L163–L175): Ghi `datasets/manuals_manifest_en.csv` chuẩn UTF-8 LF. |
| [`tools/validate_bilingual.py`](../tools/validate_bilingual.py) | Tạo mới | • `normalize_text()` (L67–L71): Chuẩn hóa văn bản để phát hiện trùng lặp và rò rỉ dữ liệu giữa các tập.<br>• `compute_lock_fingerprint()` (L74–L88) & `verify_evaluation_lock()` (L91–L100): Đối soát SHA-256 của `evaluation.lock` bằng stdlib.<br>• `load_catalog_books()` (L103–L122) & `load_jsonl()` (L125–L143): Nạp danh mục 29 sách và kiểm tra cú pháp JSONL.<br>• `validate_schemas()` (L146–L168): Kiểm tra 4 tệp JSON Schema.<br>• `validate_glossary()` (L171–L191): Kiểm tra phạm vi 5 hãng và tính duy nhất của thuật ngữ EN–VI.<br>• `validate_manuals_manifest()` (L194–L237): Đối chiếu đủ 29 sách, khớp `vi_sha256`, kiểm tra enum và quy tắc `en_verified=1`.<br>• `_check_split_leakage()` (L240–L260): Chặn rò rỉ văn bản giữa `train`/`dev` và `eval_v3`.<br>• `validate_safety_dataset()` (L263–L288), `validate_dialogue_dataset()` (L291–L312), `validate_eval_v3()` (L315–L358): Kiểm chuẩn 3 tập hạt giống và chặn trùng lặp với `data/questions.csv`.<br>• `validate_all()` (L361–L384) & `main()` (L387–L403): Điểm chạy tổng hợp CLI. |
| [`tests/test_bilingual_dataset.py`](../tests/test_bilingual_dataset.py) | Tạo mới | • `TestBilingualDatasetStandardization` (L26–L128): 7 unit test kiểm tra bảo toàn `evaluation.lock`, kiểm chuẩn toàn bộ bộ dữ liệu thật, độ phủ 29 sách (20 embedded / 9 cần tìm EN), ánh xạ enum, và 3 ca negative test (chặn rò rỉ chéo tập, chặn `en_verified=1` thiếu số trang, chặn trùng `data/questions.csv`). |

---

## 3. Kết quả kiểm chứng Phase 1

1. `python -m tools.sync_manuals_manifest` → `Synced 29 manuals -> datasets\manuals_manifest_en.csv (embedded=20, needs_en=9, verified_en=0)`
2. `python -m tools.validate_bilingual` → `VALIDATION PASSED: all bilingual schemas, manifests, seed datasets, and evaluation.lock are valid.`
3. `python -m unittest discover -s tests -p test_bilingual_dataset.py -v` → **7/7 tests PASSED** (0.213s).

---

## 4. Phase 2 · Lớp An toàn song ngữ (EN/VI/Mixed) & Pipeline nhập dữ liệu công khai

### 4.1. Các chức năng đã hoàn thành
1. **Bộ Guardrail An toàn song ngữ (`src/safety_bilingual.py`)**:
   - Phân loại văn bản tiếng Anh, tiếng Việt và Anh–Việt pha trộn (Vinglish) vào 5 nhãn chuẩn theo thứ tự ưu tiên của [ADR-0001](adr/0001-an-toan.md): `emergency_gas` > `emergency_fire_electric` > `stop_water_leak` > `stop_internal_work` > `safe_normal`.
   - Tự động gỡ bỏ các cụm phủ định & ca biên vô hại trước khi đối khớp (`not leaking`, `no smoke`, `power button`, `steam cycle`, `white mist`, `khôi phục`, `khối lượng`, `nút nguồn`, `không hề chảy nước`).
   - Phản hồi cảnh báo theo đúng ngôn ngữ đầu vào (`en` trả cảnh báo tiếng Anh, `vi`/`mixed` trả cảnh báo tiếng Việt).
2. **Tích hợp ngoài `evaluation.lock` vào luồng Chat**:
   - `src/interaction.py`: Gọi `classify_safety(text)` trong `Interaction.warning()` sau các quy tắc tiếng Việt hiện hữu (không làm thay đổi hành vi tiếng Việt cũ, không chạm vào 8 module lõi bị khóa).
   - `src/chat.py`: Giữ trạng thái khóa khẩn cấp sau rò gas cho cả cảnh báo tiếng Anh (`do not touch the appliance, remote control, wall switches`) lẫn tiếng Việt (`không bật/tắt`).
3. **Pipeline nhập & chuẩn hóa dữ liệu ngoài (`tools/ingest_bilingual.py`)**:
   - Hỗ trợ 3 nguồn công khai: `--source cpsc` (CSV/JSONL), `--source amazon` (JSONL), `--source myfixit` (JSONL).
   - Lọc nghiêm ngặt đúng 5 hãng (`Samsung`, `LG`, `Electrolux`, `Panasonic`, `Daikin`) & 2 thiết bị (`washing_machine`, `air_conditioner`), ẩn danh PII (`email`, `phone`, `url`, `serial`), chống trùng lặp và chặn rò rỉ vào `eval_v3`.
   - Tuân thủ ADR-0001: chỉ chuyển tiêu đề sửa chữa tháo máy của MyFixit thành mẫu huấn luyện chặn `stop_internal_work`, tuyệt đối không nhập bước tháo máy vào hướng dẫn tự sửa.
4. **Công cụ đo đạc an toàn & Unit tests (`tools/eval_safety_bilingual.py`, `tests/test_safety_bilingual.py`, `tests/test_ingest_bilingual.py`)**.

### 4.2. Vị trí tệp và hàm đã tạo / chỉnh sửa trong Phase 2

| Tệp | Trạng thái | Danh sách hàm / vị trí chỉnh sửa |
|---|---|---|
| [`src/safety_bilingual.py`](../src/safety_bilingual.py) | Tạo mới | • `SafetyAssessment` (L73–L81): Kiểu dữ liệu kết quả an toàn.<br>• `_to_ascii_words()` (L84–L88) & `detect_language()` (L91–L103): Nhận diện `vi`/`en`/`mixed`.<br>• `strip_safe_negations()` (L106–L142): Loại bỏ cụm phủ định và ca biên vô hại.<br>• `detect_gas_hazard()` (L145–L160), `detect_fire_electric_hazard()` (L163–L192), `detect_water_leak_hazard()` (L195–L212), `detect_internal_work()` (L215–L238).<br>• `safety_message()` (L241–L246) & `classify_safety()` (L249–L298). |
| [`src/interaction.py`](../src/interaction.py) | Chỉnh sửa | • Import `classify_safety` (L12).<br>• `Interaction.warning()` (L88–L96): Bổ sung lớp chặn song ngữ trả `Reply(..., danger=1, fix_level="goi_tho")`. |
| [`src/chat.py`](../src/chat.py) | Chỉnh sửa | • `Chat.turn()` (L238–L247): Giữ trạng thái khẩn cấp rò gas cho cả cảnh báo tiếng Anh và tiếng Việt. |
| [`datasets/schema/safety_sample.schema.json`](../datasets/schema/safety_sample.schema.json) | Chỉnh sửa | • Bổ sung `myfixit_public` vào enum `source_type` (L58). |
| [`tools/ingest_bilingual.py`](../tools/ingest_bilingual.py) | Tạo mới | • `anonymize_text()` (L55–L60), `detect_scope()` (L63–L76), `infer_dialogue_intent()` (L79–L90).<br>• `ingest_cpsc()` (L113–L167), `ingest_amazon()` (L170–L221), `ingest_myfixit()` (L224–L272).<br>• `write_jsonl()` (L275–L281) & `main()` (L284–L324). |
| [`tools/eval_safety_bilingual.py`](../tools/eval_safety_bilingual.py) | Tạo mới | • `evaluate_safety()` (L14–L80) & `main()` (L83–L107): Đo exact accuracy, hazard recall, FPR và adversarial FPR. |
| [`tests/test_safety_bilingual.py`](../tests/test_safety_bilingual.py) | Tạo mới | • `TestBilingualSafetyGuardrail` (L12–L70): 6 unit test kiểm tra phát hiện ngôn ngữ, 4 nhóm nguy hiểm EN, ca phủ định/adversarial và benchmark 50/50. |
| [`tests/test_ingest_bilingual.py`](../tests/test_ingest_bilingual.py) | Tạo mới | • `TestBilingualIngestionPipeline` (L21–L156): 5 unit test kiểm tra ẩn danh PII, lọc đúng 5 hãng/2 thiết bị, và ingest chuẩn schema cho CPSC, Amazon, MyFixit. |

### 4.3. Kết quả kiểm chứng Phase 2

1. `python -m tools.eval_safety_bilingual --split all` → **50/50 (Exact 100.0%, Hazard Recall 100.0%, FPR 0.0%, Adversarial FPR 0.0%)** (`emergency_fire_electric`: 11/11, `emergency_gas`: 8/8, `stop_internal_work`: 10/10, `stop_water_leak`: 7/7, `safe_normal`: 14/14).
2. `python -m tools.validate_bilingual` → **VALIDATION PASSED** (`evaluation.lock` nguyên vẹn 100%).
3. `python -m unittest discover -s tests -p "test_*bilingual*.py" -v` → **18/18 tests PASSED** (0.339s).

---

## 5. Phase 3 · Lớp hiểu truy vấn & hội thoại song ngữ (EN / VI / Vinglish) ở tầng ứng dụng

### 5.1. Các chức năng đã hoàn thành
1. **Cầu nối NLU song ngữ (`src/bilingual_nlu.py`)**:
   - `normalize_bilingual_query()`: Chuẩn hóa câu hỏi tiếng Anh & Vinglish (nhận diện loại máy `washing_machine`/`air_conditioner`, từ khóa mở đầu mã lỗi `error code`/`displays`/`flashing`, lọc thiết bị ngoài phạm vi tiếng Anh `refrigerator`/`whirlpool`/`bosch`...), đồng thời **tránh đụng độ mã lỗi `AC` của máy giặt Samsung** với từ viết tắt `AC` của điều hòa.
   - `extract_bilingual_topic()`: Ánh xạ mô tả triệu chứng tiếng Anh & Vinglish về cụm triệu chứng chuẩn hóa tiếng Việt trong danh mục 29 sách.
   - `usage_hints()`: Ánh xạ câu hỏi cách sử dụng tiếng Anh & Vinglish (như *disable child lock*, *tub clean*, *spin only*, *delay end*, *heat mode*, *stop auto mold proof*, *cancel off timer*) sang đúng tiêu đề hướng dẫn đã kiểm chứng.
   - `english_progress_kind()` & `classify_dialogue_act()`: Phân loại đầy đủ 12 hành vi hội thoại nhiều lượt song ngữ (`next`, `repeat`, `why`, `risk`, `solved`, `handoff`, `source`, `all`, `device_identity`, `greeting`, `usage_guide`, `new_issue`).
   - `english_help_message()`: Phản hồi giới thiệu khả năng & 5 hãng hỗ trợ bằng tiếng Anh cho người dùng chào/hỏi bằng tiếng Anh.
2. **Tích hợp vào tầng ứng dụng bên ngoài `evaluation.lock`**:
   - `src/dialogue.py`: Nối `normalize_bilingual_query` vào `stated()`, `english_progress_kind` vào `progress_kind()`, `extract_bilingual_topic` vào `topic()`, `english_help_message` vào `general()`, và bổ sung cụm đổi máy tiếng Anh vào `new_machine()`.
   - `src/usage_intent.py`: Bổ sung nhánh fallback `usage_hints()` vào `washing()` và `air()`.
   - `src/chat.py`: Mở rộng `GREETINGS`, `YES`, `NO` sang tiếng Anh và trả lời lời chào tiếng Anh khi phù hợp.
3. **Bộ đo đạc & Unit tests Phase 3**:
   - `tools/eval_dialogue_acts.py`: Đánh giá 12 intent trên toàn bộ 34 mẫu `datasets/dialogue_acts.jsonl`.
   - `tools/eval_bilingual_nlu.py`: Đánh giá định tuyến song ngữ 4 lát cắt (`vi`, `en`, `code_mixed`, `cross_lingual`) trên toàn bộ 24 ca `datasets/eval_v3/bilingual_eval_seed.jsonl`.
   - `tests/test_bilingual_nlu.py`: 8 unit test kiểm tra các ca biên (`Samsung AC` vs `Daikin AC`), ánh xạ triệu chứng/hướng dẫn EN & Vinglish, tiến độ hội thoại tiếng Anh và 2 benchmark 100%.

### 5.2. Vị trí tệp và hàm đã tạo / chỉnh sửa trong Phase 3

| Tệp | Trạng thái | Danh sách hàm / vị trí chỉnh sửa |
|---|---|---|
| [`src/bilingual_nlu.py`](../src/bilingual_nlu.py) | Tạo mới | • `ascii_clean()` (L237–L241), `load_glossary()` (L245–L249).<br>• `normalize_bilingual_query()` (L252–L293): Chuẩn hóa câu hỏi EN/Vinglish, bảo toàn mã lỗi `AC` của Samsung.<br>• `extract_bilingual_topic()` (L296–L302) & `usage_hints()` (L305–L316).<br>• `english_progress_kind()` (L319–L362), `_is_greeting()` (L365–L371), `_is_device_identity()` (L374–L393), `classify_dialogue_act()` (L396–L435), `english_help_message()` (L438–L454). |
| [`src/dialogue.py`](../src/dialogue.py) | Chỉnh sửa | • `stated()` (L41–L54), `progress_kind()` (L168–L235), `new_machine()` (L390–L397), `topic()` (L428–L480), `general()` (L483–L501). |
| [`src/usage_intent.py`](../src/usage_intent.py) | Chỉnh sửa | • `washing()` (L100–L218) & `air()` (L221–L280): Gọi fallback `usage_hints()`. |
| [`src/chat.py`](../src/chat.py) | Chỉnh sửa | • Hợp nhất `EN_GREETINGS`, `EN_YES`, `EN_NO` (L56–L92) và fallback `english_help_message()` trong `Chat.turn()` (L341–L345). |
| [`tools/eval_dialogue_acts.py`](../tools/eval_dialogue_acts.py) | Tạo mới | • `evaluate_dialogue_acts()` (L14–L59) & `main()` (L62–L83). |
| [`tools/eval_bilingual_nlu.py`](../tools/eval_bilingual_nlu.py) | Tạo mới | • `_load_full_catalog()` (L26–L69), `_extract_entities()` (L72–L120), `route_eval_case()` (L123–L178), `evaluate_eval_v3()` (L181–L223), `main()` (L226–L240). |
| [`tests/test_bilingual_nlu.py`](../tests/test_bilingual_nlu.py) | Tạo mới | • `TestBilingualNLU` (L20–L102): 8 unit test cho NLU song ngữ, bảo toàn `evaluation.lock` và benchmark. |

### 5.3. Kết quả kiểm chứng Phase 3

1. `python -m tools.validate_bilingual` → **VALIDATION PASSED** (`evaluation.lock` nguyên vẹn 100%).
2. `python -m tools.eval_safety_bilingual --split all` → **50/50 (100.0%, FPR 0.0%)**.
3. `python -m tools.eval_dialogue_acts --split all` → **34/34 (100.0%)** trên đủ 12 intent.
4. `python -m tools.eval_bilingual_nlu` → **24/24 (100.0%)** (`en`: 12/12, `code_mixed`: 4/4, `cross_lingual`: 3/3, `vi`: 5/5).
5. `python -m unittest discover -s tests -p "test_*bilingual*.py" -v` → **26/26 tests PASSED** (0.440s).

---

## 6. Phase 4 · Công cụ kiểm toán PDF tiếng Anh & Thẻ tri thức song ngữ chuẩn hóa

### 6.1. Các chức năng đã hoàn thành
1. **Công cụ kiểm toán trang tiếng Anh cho PDF song ngữ (`tools/audit_en_manuals.py`)**:
   - Liệt kê trạng thái 29 sách (`--list`: 20 `embedded_in_vi_pdf`, 9 `needs_en_pdf`, 0 `verified_en`).
   - Tải PDF vào `work/pdfs/` (ngoài Git) kèm đối soát SHA-256 bắt buộc (`fetch_verified_pdf`), nhận diện vùng trang tiếng Anh (`detect_en_page_range` hỗ trợ cả bố cục EN trước như Daikin/Electrolux/Samsung lẫn VI trước như Panasonic), tìm trang bảng mã lỗi tiếng Anh (`detect_en_error_pages`), và xuất ảnh PNG 200 DPI vào `work/audit-en/<book>/` cùng báo cáo ứng viên `work/audit-en/audit_summary.json` mà **không tự đặt `en_verified=1`**.
2. **Kho thẻ tri thức song ngữ chuẩn hóa (`datasets/canonical_cards_en.jsonl`) & Bộ hiển thị (`src/bilingual_cards.py`)**:
   - Biên soạn 24 thẻ chuẩn hóa (16 mã lỗi, 4 triệu chứng, 4 hướng dẫn sử dụng phủ đủ cả 5 hãng) khớp chính xác `sha256`, số trang `sources.vi`, mô hình và quy tắc an toàn ADR-0001.
   - Tích hợp `localize_reply()` vào `Chat._save()` trong `src/chat.py`: chỉ chuyển ngữ phần hiển thị sang tiếng Anh khi câu hỏi là tiếng Anh (`en`), bảo toàn nguyên trạng phiên tiếng Việt/Vinglish và giữ nguyên thẻ gốc trong lịch sử phiên.
   - Chỉnh sửa đồng bộ `EV3-0013` trong `datasets/eval_v3/bilingual_eval_seed.jsonl` (`danger: true` cho `LG FV1410S4P DE2` khớp đúng `extra_manuals.json`).
3. **Mở rộng bộ kiểm chuẩn ADR-0001 (`tools/validate_bilingual.py`) & Unit tests (`tests/test_bilingual_cards_and_audit.py`)**:
   - Tự động kiểm tra `datasets/canonical_cards_en.jsonl`: cấm `danger=true` có `fix_level != "call_technician"` hoặc chứa bước tự sửa trong `i18n.vi`/`i18n.en`, đối chiếu chính xác `book`, `page`, `sha256`.

### 6.2. Vị trí tệp và hàm đã tạo / chỉnh sửa trong Phase 4

| Tệp | Trạng thái | Danh sách hàm / vị trí chỉnh sửa |
|---|---|---|
| [`tools/audit_en_manuals.py`](../tools/audit_en_manuals.py) | Tạo mới | • `score_page_language()` (L41–L56), `detect_en_page_range()` (L59–L85), `detect_en_error_pages()` (L88–L103).<br>• `load_manifest_rows()` (L106–L110), `load_book_codes()` (L113–L124).<br>• `fetch_verified_pdf()` (L127–L150), `audit_pdf_book()` (L153–L202), `main()` (L205–L260). |
| [`datasets/canonical_cards_en.jsonl`](../datasets/canonical_cards_en.jsonl) | Tạo mới | • 24 thẻ chuẩn hóa song ngữ (`code`: 16, `symptom`: 4, `guide`: 4) cho đủ 5 hãng. |
| [`src/bilingual_cards.py`](../src/bilingual_cards.py) | Tạo mới | • `load_canonical_cards()` (L41–L49), `lookup_canonical_card()` (L52–L75).<br>• `_render_english_card_text()` (L78–L124), `_localize_status_reply()` (L127–L157), `localize_reply()` (L160–L188). |
| [`src/chat.py`](../src/chat.py) | Chỉnh sửa | • Import `localize_reply` (L19) và gọi `localize_reply(reply, question)` trong `Chat._save()` trước `display()` (L221–L225). |
| [`tools/validate_bilingual.py`](../tools/validate_bilingual.py) | Chỉnh sửa | • Thêm `validate_canonical_cards()` (L363–L421) kiểm chuẩn schema & ADR-0001; nối vào `validate_all()` (L424–L452). |
| [`datasets/eval_v3/bilingual_eval_seed.jsonl`](../datasets/eval_v3/bilingual_eval_seed.jsonl) | Chỉnh sửa | • Chuẩn hóa `EV3-0013` (`LG FV1410S4P DE2`) về `"danger": true` khớp sách gốc (L13). |
| [`tests/test_bilingual_cards_and_audit.py`](../tests/test_bilingual_cards_and_audit.py) | Tạo mới | • `TestEnPdfAuditAndBilingualCards` (L46–L183): 6 unit test cho audit PDF EN/VI, render thẻ EN an toàn/nguy hiểm, bảo toàn tiếng Việt và chặn vi phạm ADR-0001. |

### 6.3. Kết quả kiểm chứng tổng hợp (Phase 1 → Phase 4)

1. `python -m tools.audit_en_manuals --list` → `total=29 embedded_en=19 needs_en_pdf=10 verified_en=0`.
2. `python -m tools.validate_bilingual` → **VALIDATION PASSED** (đủ 4 schema, glossary, 29 sách manifest, 24 thẻ `canonical_cards_en.jsonl` đạt ADR-0001, `safety_en_vi`, `dialogue_acts`, `eval_v3`, và **`evaluation.lock` nguyên vẹn 100%**).
3. `python -m tools.eval_safety_bilingual --split all` → **61/61 (100.0%, FPR 0.0%)**.
4. `python -m tools.eval_dialogue_acts --split all` → **34/34 (100.0%)**.
5. `python -m tools.eval_bilingual_nlu` → **24/24 (100.0%)**.
6. `python -m unittest discover -s tests -p "test_*bilingual*.py" -v` → **32/32 tests PASSED** (0.602s).

---

## 7. Thực thi thu thập & kiểm toán dữ liệu thực tế theo thứ tự

### 7.1. Bước 1 — Tải, đối soát SHA-256 và kiểm toán 19/19 PDF song ngữ sẵn có
- Toàn bộ 19 PDF song ngữ được tải về `work/pdfs/` (ngoài Git) và khớp **19/19 SHA-256**.
- Phát hiện thực tế khi mở PDF `ewf1142r9sc.pdf` (64 trang): toàn bộ 64 trang đều là tiếng Việt → cập nhật `ewf1142r9sc` từ `embedded_in_vi_pdf` sang `needs_en_pdf` (thực tế: **19 sách song ngữ sẵn + 10 sách cần PDF EN**).
- Tự động tìm được **19/19 khoảng trang tiếng Anh** và **19/19 nhóm trang bảng mã lỗi tiếng Anh**, đồng thời xuất ảnh PNG 200 DPI vào `work/audit-en/<book>/` và báo cáo `work/audit-en/audit_summary.json` (giữ `en_verified=0` để người dùng soát mắt):
  - **Daikin (3/3)**: `daikin` (EN p.2–37, mã p.37), `ftkb25zvmv` (EN p.2–32, mã p.32), `fthf25xvmv` (EN p.2–33, mã p.33).
  - **Panasonic (5/5)**: `panasonic` (EN p.20–37, mã p.36), `csru9akh8` (EN p.12–20, mã p.20), `csu9bkh8`/`csu18bkh8`/`csxu9bkh8` (EN p.12–21, mã p.21).
  - **Electrolux (6/6)**: `ewf8024d3wb` (EN p.2–37, mã p.27–28), `ewf9024p5wb` (EN p.2–39, mã p.29–30), `ewf1042r7sb` (EN p.2–41, mã p.30–32), `ewf1141r9sb` (EN p.2–49, mã p.38), `ewf9025bqwa` (EN p.3–34, mã p.26), `ewf9025dqwb` (EN p.2–33, mã p.25).
  - **Samsung (5/5)**: `wa10cg5745bdsv` (EN p.1–47, mã p.44–46), `ww90t3040wwsv` (EN p.4–53, mã p.49–50), `ww90tp44dshsv` (EN p.1–69, mã p.64–65), `ww90tp54dshsv` (EN p.1–68, mã p.62–63), `ww10dg6u34lesv` (EN p.1–64, mã p.60–61).

### 7.2. Bước 2 — Tải & chuẩn hóa dữ liệu thực tế từ MyFixit và CPSC
- `work/raw/myfixit_appliance.jsonl` (3,37 MB, 609 hướng dẫn) → trích lọc **8 mẫu `stop_internal_work`** (`SAFE-0054`–`SAFE-0061`) về tháo sửa linh kiện bên trong máy giặt, giúp phát hiện và vá lỗ hổng dạng danh từ đứng trước `replacement` trong `src/safety_bilingual.py:detect_internal_work()`.
- `work/raw/cpsc_recalls_washer.json` + `cpsc_recalls_ac.json` (API mở CPSC, Public Domain) → trích lọc **3 mẫu `emergency_fire_electric`** (`SAFE-0051`–`SAFE-0053`) cho Samsung và Daikin (đã ẩn danh `serial [redacted]`), bổ sung cụm sự cố thực tế (`short-circuit`, `fire hazard`, `ground fault`, `ignite`) vào `detect_fire_electric_hazard()`.
- Nâng quy mô [`datasets/safety_en_vi.jsonl`](../datasets/safety_en_vi.jsonl) từ 50 → **61 mẫu**, đạt **61/61 (100% Recall, 0% FPR)**.

### 7.3. Bước 3 — Tải bản mirror Amazon-QA (Hugging Face) & bổ sung thêm 3 PDF tiếng Anh chính hãng
- **Hugging Face Amazon-QA mirror (`embedding-data/Amazon-QA`)**: Quét luồng **354.714 cặp Q&A** từ `amazon-qa.jsonl.gz`, lọc giữ 9 câu hỏi máy giặt/điều hòa thuộc 5 hãng vào `work/raw/amazon_qa_5brands.jsonl`, chọn lọc **3 câu hỏi cách dùng thực tế sạch nhất** (`ACT-0035` → `ACT-0037`) nạp vào [`datasets/dialogue_acts.jsonl`](../datasets/dialogue_acts.jsonl) (nâng lên **37 mẫu**, đồng thời mở rộng mẫu `how do (i|you)` trong `src/bilingual_nlu.py`).
- **Tải thêm 3/10 PDF tiếng Anh chính hãng mới** vào `work/pdfs/` (đã tính SHA-256, quét trang EN và xuất ảnh 200 DPI vào `work/audit-en/`):
  - `samsung` (`WA14CG5886`): `DC68-04154K-00_IB_WA5000C_BEST_EN_230405.pdf` (52 trang, EN p.1–50, mã p.47–49, SHA-256 `738b44e4da72...`).
  - `wa12t5360bysv` (`WA12T5360BY`/`BV`): `WA5000T_BEST_DC68-04151B-00_EN_290420.pdf` (48 trang, EN p.2–45, mã p.42–44, SHA-256 `83797e0e53ff...`).
  - `ewf9023p5wc` (`EWF9023P5WC`/`SC`, `EWF1023P5WC`/`SC`): `ewf9023p5wc-um-en.pdf` (39 trang, EN p.14–38, mã p.34–35, SHA-256 `5064ecdf6b3f...`).
- **Phủ sóng hiện tại**: **22/29 sách đã có PDF tiếng Anh chính hãng** (19 song ngữ sẵn + 3 PDF EN riêng: **7/7 Samsung = 100%**, **5/5 Panasonic = 100%**, **3/3 Daikin = 100%**, **7/9 Electrolux**). Còn **7 sách** chưa tải tự động được (5 LG bị tường lửa WAF 403 trên `lg.com`, và 2 Electrolux `electrolux`/`ewf1142r9sc` cần tải tay qua cổng hỗ trợ hãng).
- Mẫu Amazon Reviews 2023 (5,05 MB) tiếp tục được giữ riêng ở `work/raw/amazon_appliances_sample.jsonl` để không trộn đánh giá giao hàng vào bộ intent.

### 7.4. Tệp & hàm mới bổ sung trong đợt thu thập
| Tệp | Trạng thái | Hàm / vị trí chính |
|---|---|---|
| [`tools/fetch_public_sources.py`](../tools/fetch_public_sources.py) | Tạo mới | `download_source()`, `main()`: Tải dữ liệu thô (`myfixit`, `cpsc-washer`, `cpsc-ac`, `amazon-reviews-sample`) vào `work/raw/`. |
| [`tools/fetch_en_manuals_and_qa.py`](../tools/fetch_en_manuals_and_qa.py) | Tạo mới | `probe_hf_amazon_qa()`, `stream_filter_hf_amazon_qa()`, `probe_oem_pages()`, `download_verified_en_pdf()`, `main()`. |
| [`tools/sync_manuals_manifest.py`](../tools/sync_manuals_manifest.py) | Chỉnh sửa | Thêm `SEPARATE_EN_PDFS` ghi nhận 3 PDF EN chính hãng mới (`samsung`, `wa12t5360bysv`, `ewf9023p5wc`), tổng **22/29 sách có PDF EN**. |
| [`tools/audit_en_manuals.py`](../tools/audit_en_manuals.py) | Chỉnh sửa | Thêm `--download-only`, header `User-Agent`, và `EN_IMAGE_CODE_TABLE_RE` để nhận diện bảng mã dạng ảnh của Electrolux & mục `How to retrieve error codes` của Panasonic. |
| [`tools/ingest_bilingual.py`](../tools/ingest_bilingual.py) | Chỉnh sửa | Thêm `_iter_records()` (hỗ trợ JSON array, JSONL, `.gz`, Python dict literal), hỗ trợ trường API CPSC (`Manufacturers`/`Products`/`Hazards`), lọc `Ancestors` & `OUT_OF_SCOPE_DEVICE_RE` cho MyFixit. |
| [`src/safety_bilingual.py`](../src/safety_bilingual.py) | Chỉnh sửa | Bổ sung cụm cháy/điện thực tế từ CPSC trong `detect_fire_electric_hazard()` và cấu trúc `<part> replacement` từ MyFixit trong `detect_internal_work()`. |
| [`src/bilingual_nlu.py`](../src/bilingual_nlu.py) | Chỉnh sửa | Mở rộng `classify_dialogue_act()` nhận thêm mẫu câu hỏi Amazon-QA (`how do you`, `where do i find`). |




