# Day 16 · Đề D · Tìm lỗ hổng độ phủ do ảnh gần trùng

Bài làm cá nhân (mã `2A202603172`), dữ liệu KITTI raw, camera màu trái `image_02`.

Nộp toàn bộ thư mục `D/`: báo cáo này, `submission.json`, `data_manifest.csv`, `evidence/{quota,observations,pairs}.csv`, `results/`, `meta.csv`, `tools/` và `requirements.txt`. Không nộp ảnh KITTI, ảnh ghép, môi trường `.venv` hoặc trọng số mô hình.

## Vấn đề và nghiên cứu

**Bối cảnh.** Kho ảnh trông có vẻ đã đủ, nhưng phần lớn là các frame liên tiếp từ cùng một chuyến xe (10 Hz).

**Câu hỏi.** Sau khi gộp các ảnh gần trùng và đếm theo cảnh, điều kiện nào thực sự còn thiếu?

**Giả thuyết.** Đếm theo ảnh làm độ phủ trông cao hơn thực tế. Sau khi gộp thành cảnh, ít nhất một ô trong ma trận sẽ rơi xuống dưới chỉ tiêu, dù khi đếm theo ảnh thì ô đó vẫn đủ.

**Tài liệu đã đọc.**
- Slide 24 của bài học: frame liên tiếp, dùng SHA-256 để bắt ảnh trùng chính xác và pHash để bắt ảnh gần trùng.
- Trang KITTI (R13), https://www.cvlibs.net/datasets/kitti/: mô tả bộ raw data (10 Hz, synced+rectified) và giấy phép.
- README của thư viện ImageHash (https://github.com/JohannesBuchner/imagehash): pHash dựa trên DCT, so sánh bằng khoảng cách Hamming trên 64 bit.

**Lý do chọn phương pháp.**
- **pHash:** chạy được trên CPU, nhanh (136 ảnh chạy trong vài giây) và chịu được thay đổi nhỏ về sáng tối hay dịch khung. Như vậy là đủ để bắt các frame liên tiếp.
- **So với anchor:** mỗi frame được so với frame đầu cảnh, không so với frame ngay trước. Lý do: nếu so từng cặp liền kề thì các bước nhỏ sẽ nối thành một chuỗi, và cả drive bị gộp thành một cảnh.
- **`trip_id`:** dùng để không bao giờ gộp hai drive khác nhau (trừ khi trùng SHA-256).

## Dữ liệu và quyền sử dụng

**Nguồn.** KITTI raw, bản synced+rectified, ngày 2011-09-26, chỉ dùng `image_02`. Mỗi drive là một `trip_id`.

| drive (`trip_id`) | `loai_duong` | số frame gốc | số ảnh dùng | `co_nguoi=co` / `khong` |
|---|---|---|---|---|
| 2011_09_26_drive_0002 | city | 77 | 25 | 15 / 10 |
| 2011_09_26_drive_0048 | city | 22 | 11 | 0 / 11 |
| 2011_09_26_drive_0060 | city | 78 | 25 | 19 / 6 |
| 2011_09_26_drive_0020 | residential | 86 | 25 | 25 / 0 |
| 2011_09_26_drive_0079 | residential | 100 | 25 | 0 / 25 |
| 2011_09_26_drive_0052 | road | 78 | 25 | 0 / 25 |
| **Tổng** | | **421** | **136** | **59 / 77** |

**Lấy mẫu.**
- Dùng `--step 2 --max_per_drive 25`, nghĩa là lấy 1 trong 2 frame, tối đa 25 ảnh mỗi drive. Thực tế là 25 frame chẵn đầu tiên (frame 0–48) của mỗi drive.
- Drive 0048 ngắn nên chỉ được 11 ảnh. Script `kitti_make_meta.py` chỉ nhận một giá trị `--step` cho mọi drive, nên tôi chọn step 2 chung thay vì step 1 cho 0048.

**Gán trục.**
- `loai_duong` lấy theo mục chứa drive trên trang KITTI raw. Danh sách drive theo mục chỉ hiện khi đã đăng nhập, nên phải đối chiếu lại thủ công.
- `co_nguoi` gán bằng mắt theo quy tắc: `co` nếu thấy người đi bộ hoặc người đi xe đạp, kể cả khi chỉ thấy một phần. Người ngồi trong ô tô không tính.

**Quyền sử dụng.**
- Giấy phép CC BY-NC-SA 3.0. Trang chủ KITTI ghi: *"All datasets and benchmarks on this page are copyright by us and published under the Creative Commons Attribution-NonCommercial-ShareAlike 3.0 License"*. Kiểm ngày 2026-11-30.
- Chỉ dùng phi thương mại, cho lab học tập, có ghi nguồn. Tải về cần đăng nhập.
- Đặt `rights_status=allowed`, `share_allowed=no`, `role=pool`.
- **Không nộp ảnh gốc**, chỉ nộp ID và checksum SHA-256 trong `data_manifest.csv`. Các ảnh ghép `pair_sheets/` chỉ giữ ở máy và chiếu khi demo.

**Giới hạn của dữ liệu.**
- KITTI gần như chỉ có cảnh ban ngày, trời khô, ở Karlsruhe. Không phủ được điều kiện đêm hay mưa, nên trục thời điểm/thời tiết không đo được.
- `co_nguoi` do một người gán, chưa có ai chấm chéo.
- Chỉ dùng 50 frame đầu của mỗi drive, nên phần sau của drive (có thể có người hoặc không) không được xét.

## Cài đặt và chạy lại

**Môi trường:** Python 3.12.10, ImageHash 4.3.2, pandas 3.1.1, pillow 13.0.0, numpy 2.5.5, scipy 1.18.1, PyWavelets 1.10.0 (xem `requirements.txt`).

**Cấu hình đã chốt trước khi kiểm bằng mắt:** `T=10`, `G=50`, `seed=16`. Cấu hình này được chọn sau khi chạy thử trên 2 drive (0048, 0052; 36 ảnh), và không chỉnh lại sau khi đã xem kết quả kiểm bằng mắt.

**Chạy lại trên PowerShell, từ thư mục `D/`.** Ảnh không có trong gói nộp; tải lại 6 drive ở bảng trên, giữ cấu trúc `2011_09_26/<drive>_sync/image_02/data/`. Thay `$KittiRoot` bằng đường dẫn KITTI trên máy. Giá trị dưới đây đúng với workspace hiện tại. Dùng `meta.csv` đã lưu nhãn trong gói để tái lập kết quả.

```powershell
$KittiRoot = "../../kitti"
$RunOut = "../../tmp/out_D_demo"
python -m pip install --extra-index-url https://download.pytorch.org/whl/cpu -r requirements.txt
python tools/d16_trackD.py --meta meta.csv --images $KittiRoot --quota evidence/quota.csv --axes loai_duong co_nguoi --T 10 --G 50 --seed 16 --out $RunOut
# Dùng lại nhãn kiểm đã lưu trong gói.
Copy-Item evidence/pairs.csv "$RunOut/evidence/pairs_to_check.csv"
New-Item -ItemType Directory -Force "$RunOut/finalized/evidence" | Out-Null
python tools/d16_finalize.py --out $RunOut --submit "$RunOut/finalized" --quota evidence/quota.csv
# Kết quả: gộp sai 0/15, tách sai 15/15, OK.
python tools/d16_trip_coverage.py --meta meta.csv --coverage "$RunOut/coverage_before_after.csv" --out "$RunOut/coverage_by_trip.csv"
```

Lệnh tạo metadata ban đầu (chưa gán nhãn), chỉ dùng nếu muốn tạo lại từ đầu:

```powershell
python tools/kitti_make_meta.py --root $KittiRoot --camera image_02 --step 2 --max_per_drive 25 --category 2011_09_26_drive_0048=city 2011_09_26_drive_0002=city 2011_09_26_drive_0060=city 2011_09_26_drive_0020=residential 2011_09_26_drive_0079=residential 2011_09_26_drive_0052=road --checked_by "Hoang Kim Chi" --out "../../tmp/meta_unlabeled.csv"
# Sau đó cần gán co_nguoi và thông tin quyền sử dụng trước khi phân tích.
```

**Bước chạy lại khi demo:** lệnh `d16_trackD.py`. Cách gộp là tất định, nên chạy lại sẽ cho đúng bảng như ở mục dưới. Ảnh ghép được tạo ở `$RunOut/pair_sheets/`; các đường dẫn `reference` trong `evidence/pairs.csv` được hiểu tương đối từ thư mục kết quả này. Ảnh kiểm trước đây vẫn giữ ở `../out_D/` trong workspace gốc.

## Đối chứng và kết quả

**Điều kiện so sánh.**
- Cùng 136 ảnh, cùng 6 ô `loai_duong × co_nguoi`, cùng quota.
- Đơn vị đánh giá là `scene`.
- Baseline đếm ảnh. Phương pháp đề xuất đếm cảnh ước lượng bằng pHash, có ràng buộc `trip_id` (`scene_basis=estimate`).
- **Quota là chỉ tiêu giả định do guideline đặt ra** (`evidence/quota.csv`), không lấy từ một yêu cầu thực tế.

**Tổng quát.**
- 136 ảnh → **41 cảnh ước lượng** (41/136 = 30%), từ 6 `trip_id`.
- Có 0 cặp trùng SHA-256. 0 ảnh rơi vào ô `unknown`.

| cell_id | target | n_images (baseline) | n_scenes (pHash, T=10) | thiếu theo ảnh | thiếu theo cảnh pHash | số trip_id | thiếu theo trip |
|---|---|---|---|---|---|---|---|
| city_co | 4 | 34 | 5 | 0 | 0 | 2 | **2** |
| city_khong | 2 | 27 | 10 | 0 | 0 | 3 | 0 |
| residential_co | 3 | 25 | 9 | 0 | 0 | 1 | **2** |
| residential_khong | 2 | 25 | 12 | 0 | 0 | 1 | **1** |
| road_co | 2 | 0 | 0 | **2** | **2** | 0 | **2** |
| road_khong | 2 | 25 | 6 | 0 | 0 | 1 | **1** |
| **Tổng lượt cảnh thiếu** | 15 | | | **2** | **2** | | **8** |

Một cảnh có thể xuất hiện ở nhiều ô nếu nhãn `co_nguoi` thay đổi trong cảnh. Vì vậy tổng số cảnh theo ô có thể lớn hơn số ID cảnh duy nhất (41 với pHash, 18 với embedding).

Nguồn: `results/summary.md`, `results/coverage_before_after.csv`, `results/coverage_by_trip.csv`. Bảng gốc của script nằm trong `results/summary.md`.

**Đọc kết quả.**
1. **Theo ảnh**, chỉ thiếu ô `road_co` (2 lượt cảnh), vì không có ảnh nào.
2. **Theo cảnh pHash (T=10)**, kết quả cũng chỉ thiếu `road_co`: 2/15 lượt cảnh. Lý do là pHash ở T=10 **chia nhỏ quá mức**: một đoạn lái liên tục bị tách thành 6–12 "cảnh". Ví dụ drive 0079 có 25 ảnh → 12 cảnh, drive 0020 có 25 ảnh → 9 cảnh. Ngoại lệ là drive 0060: xe đứng chờ ở ngã tư nên 25 ảnh → 1 cảnh.
3. Kiểm bằng mắt cho thấy cả 15/15 cặp bị tách tại ranh giới đều là ảnh gần trùng (xem mục dưới), cho thấy xu hướng tách nhiều cụm trên mẫu đã kiểm. Tôi thêm một cách đếm tham khảo: mỗi drive (`trip_id`) tính là 1 đơn vị trong mỗi ô nó có ảnh. Lý do: mỗi drive chỉ lấy tối đa 5 giây đầu (frame 0–48), một đoạn ngắn và liên tục. Theo cách đếm này, **5/6 ô thiếu, tổng thiếu 8/15 lượt** (city_co 2, residential_co 2, residential_khong 1, road_co 2, road_khong 1). Đây là kịch bản đếm theo chuyến, chưa chứng minh được là cận dưới của số cảnh độc lập.
4. **Kết luận về giả thuyết:**
   - Dùng pHash T=10 như cấu hình đã chốt thì giả thuyết **chưa được xác nhận**: số ô thiếu không tăng so với baseline (cùng là 1 ô).
   - Đếm theo `trip_id`, giả sử mỗi drive ngắn là một đơn vị cảnh, thì giả thuyết **được ủng hộ trong giả định này**: thêm 4 ô rơi xuống dưới chỉ tiêu, dù đếm theo ảnh thì các ô này có 25–34 ảnh.
   - Chưa xác minh toàn bộ ranh giới cảnh nên không khẳng định số cảnh thật nằm giữa hai cách đếm. Cả hai đều chưa phải "số cảnh độc lập đã xác minh" (`scene_basis=estimate`).

**Độ nhạy theo T** (thử thách bổ sung; nguồn `results/threshold_sweep.csv`, G=50):

| T | 0 | 4 | 6 | 8 | 10 | 12 | 16 | 20 |
|---|---|---|---|---|---|---|---|---|
| số cảnh ước lượng (trên 136 ảnh) | 120 | 78 | 66 | 50 | 41 | 35 | 23 | 16 |

- Số cảnh giảm đều khi T tăng, và ngay cả T=20 vẫn còn 16 cảnh, gần gấp 3 lần 6 `trip_id`.
- T=0 cho 120 cảnh chứ không phải 136, vì có những frame liên tiếp có pHash giống hệt nhau (Hamming = 0), nhưng không có cặp nào trùng SHA-256.
- Kết luận: kết quả "thiếu bao nhiêu" phụ thuộc mạnh vào T. Với ảnh xe chạy, pHash so với anchor nhạy với chuyển động camera (vật thể gần xe dịch nhanh trong khung).

## Phân tích lỗi và bước tiếp theo

**Kiểm bằng mắt** (`evidence/pairs.csv`):
- Có 30 cặp, chọn bằng `seed=16`: 15 cặp đã gộp (Hamming 4–10, trung vị 6) và 15 cặp bị tách tại ranh giới cảnh (Hamming 2–14, trung vị 8).
- **Gộp sai:** 0/15 cặp (`grouped=true`, `near_duplicate=false`).
- **Tách sai:** 15/15 cặp (`grouped=false`, `near_duplicate=true`). Mọi cặp ở ranh giới đều là hai frame cách nhau 2 frame (0,2 giây) cùng một chỗ.

**Ví dụ ca sai** (ảnh nằm ở `out_D/pair_sheets/`, không nộp vì `share_allowed=no`, chiếu khi demo):
- **Ví dụ cặp trùng đúng:** `k-0002 | k-0003` (drive 0002, frame 2 và 4, Hamming 4, đã gộp). Hai ảnh gần như giống hệt: cùng đường ray tàu điện, hai người đi xe đạp ở cùng vị trí.
- **Tách sai, ca rõ nhất:** `k-0083 | k-0084` (drive 0052, frame 42 và 44, **Hamming 2**). Hai ảnh gần như y hệt (xe tải đỏ, xe bồn, cầu vượt), vậy mà vẫn bị tách. Nguyên nhân: thuật toán so với **anchor** của cảnh chứ không so với frame liền trước. Anchor của cảnh là `k-0075` (frame 26). `k-0083` cách anchor 10 bit (≤ T) nên vẫn cùng cảnh. `k-0084` cách anchor 12 bit (> T) nên mở cảnh mới, dù chỉ cách frame liền trước 2 bit.
- **Tách sai, Hamming cao:** `k-0042 | k-0043` (drive 0020, **Hamming 14**). Cùng đoạn đường rợp cây, cùng một người đi xe đạp. Hamming tăng vì có bóng nắng và người đi xe đạp đang di chuyển trong khung.

**Giới hạn của phương pháp.**
- Quy tắc anchor với T cố định tránh được việc nối chuỗi cả drive, nhưng với camera đang chạy thì nó cắt một đoạn liên tục thành nhiều "cảnh".
- 30 cặp chỉ là mẫu. Chưa xác nhận ranh giới **từng cảnh**, nên `scene_basis` giữ là `estimate`.

**Hướng sửa.**
- Định nghĩa cảnh theo vị trí địa lý: dùng GPS trong `oxts/` của KITTI và gộp các frame cách nhau dưới khoảng X mét.
- Hoặc tăng T, kèm kiểm tra bằng mắt trên một tập khác. Không chỉnh lại T trên chính tập đã kiểm.

**Kế hoạch thu bù** (kịch bản đếm theo `trip_id`; quota giả định):

| ô | thiếu | nguồn đề xuất |
|---|---|---|
| road_co | 2 | Drive mục Road của KITTI có người đi bộ hoặc xe đạp. Cần tìm thêm vì đường liên tỉnh ít người, có thể ô này khó đạt. |
| city_co | 2 | Thêm 2 drive City có người (ví dụ drive dài như 0005 hoặc 0009, cần kiểm bằng mắt). |
| residential_co | 2 | Thêm 2 drive Residential có người đi bộ hoặc xe đạp. |
| residential_khong | 1 | Thêm 1 drive Residential khác không có người. Lấy đoạn sau của drive 0020/0079 không làm tăng số trip độc lập trong kịch bản này. |
| road_khong | 1 | Thêm 1 drive Road (ví dụ 0015 hoặc 0027). |

Muốn có điều kiện đêm hoặc mưa thì KITTI không đáp ứng được. Có thể dùng BDD100K (có nhãn thời điểm và thời tiết), **sau khi đọc và kiểm giấy phép** của BDD100K.

## Thử thách bổ sung: so sánh pHash với embedding ResNet18

**Mục đích.** Kiểm tra xem kết luận "ô nào thiếu" có phụ thuộc vào cách đo độ giống hay không.

**Phương pháp.**
- Script `tools/d16_embed_compare.py`. Mô hình ResNet18 của torchvision, trọng số `ResNet18_Weights.IMAGENET1K_V1`, bỏ lớp phân loại.
- Mỗi ảnh thành một vector 512 chiều, chuẩn hóa L2. Cosine giữa hai ảnh là tích vô hướng.
- Gộp theo **đúng quy tắc anchor như pHash**: cùng `trip_id`, cùng G=50. Một frame cùng cảnh với anchor nếu cos(ảnh, anchor) ≥ τ.
- Như vậy hai phương pháp chỉ khác nhau ở thước đo độ giống, đáp ứng yêu cầu so sánh công bằng.
- Chạy trên CPU (torch 2.15.0+cpu, torchvision 0.29.2+cpu).

**Chọn τ.**
- **τ = 0,90 (mặc định), chốt trước khi xem bất kỳ kết quả nào.** Không dò lại τ.
- Script chỉ xuất `tau_sweep.csv` cho toàn bộ dữ liệu, không có bảng riêng cho drive 0048. Vì vậy tôi giữ mặc định và báo cáo toàn bộ bảng dưới đây.

| τ | 0,70 | 0,80 | 0,85 | **0,90** | 0,93 | 0,95 | 0,97 | 0,99 |
|---|---|---|---|---|---|---|---|---|
| số cảnh embedding (trên 136 ảnh) | 6 | 7 | 9 | **18** | 23 | 38 | 70 | 120 |

**Quyền của mô hình.**
- Trang tài liệu torchvision (docs.pytorch.org/vision/stable/models.html, mục "General information on pre-trained weights") ghi rằng trọng số huấn luyện sẵn *"may have their own licenses or terms and conditions derived from the dataset used for training"*.
- Trang này cũng ghi: *"It is your responsibility to determine whether you have permission to use the models for your use case."*
- Trang riêng của ResNet18 không ghi giấy phép cho trọng số.
- Trọng số huấn luyện trên ImageNet-1K. Ở đây chỉ dùng để trích đặc trưng trong lab phi thương mại, không phân phối lại trọng số.

**Lệnh chạy.**
```powershell
# Chạy sau các lệnh pHash ở trên, dùng nhãn 37 cặp đã lưu trong gói.
python tools/d16_embed_compare.py --meta meta.csv --images $KittiRoot --out $RunOut --axes loai_duong co_nguoi --quota evidence/quota.csv --tau 0.90 --G 50 --extra_pairs results/embed/disagree_checked.csv
```

Lưu ý: nhãn kiểm bằng mắt phải lưu ra file riêng (`disagree_checked.csv`). Mỗi lần chạy, script ghi đè `disagree_to_check.csv`.

**Kết quả trên các cặp đã kiểm** (`results/embed/method_compare.csv`):

| Tập cặp | Phương pháp | gộp đúng | gộp sai | tách sai | tỉ lệ đúng |
|---|---|---|---|---|---|
| 30 cặp lấy mẫu từ pHash | pHash (T=10) | 15 | 0 | 15 | 15/30 |
| | ResNet18 (τ=0,90) | 26 | 0 | 4 | 26/30 |
| 53 cặp (30 + 37 bất đồng, bỏ trùng) | pHash (T=10) | 21 | 0 | 32 | 21/53 |
| | ResNet18 (τ=0,90) | 43 | 0 | 10 | 43/53 |

- 37 cặp bất đồng là các cặp frame liền kề mà hai phương pháp quyết định khác nhau. Trong đó:
  - 30 cặp pHash tách, embedding gộp;
  - 7 cặp pHash gộp, embedding tách.
- Kiểm bằng mắt cả 37 cặp: **37/37 là gần trùng**.
- **Giới hạn quan trọng:** trong cả 53 cặp, không có cặp nào kiểm ra là *không* gần trùng. Vì vậy tập cặp này **chỉ đo được lỗi tách sai, không đo được lỗi gộp sai**. Embedding gộp mạnh hơn (18 cảnh so với 41), nên nếu có rủi ro gộp nhầm hai cảnh khác nhau thì rủi ro đó chưa được kiểm.

**Số cảnh theo drive (pHash → embedding):** 0002: 6 → 4 · 0020: 9 → 2 · 0048: 7 → 2 · 0052: 6 → 2 · 0060: 1 → 2 · 0079: 12 → 6. Tổng 41 → 18.

**Độ phủ theo từng phương pháp** (`results/embed/coverage_compare.csv`):

| cell_id | target | n_images | cảnh pHash | cảnh embedding | thiếu (pHash) | thiếu (embedding) |
|---|---|---|---|---|---|---|
| city_co | 4 | 34 | 5 | 6 | 0 | 0 |
| city_khong | 2 | 27 | 10 | 4 | 0 | 0 |
| residential_co | 3 | 25 | 9 | 2 | 0 | **1** |
| residential_khong | 2 | 25 | 12 | 6 | 0 | 0 |
| road_co | 2 | 0 | 0 | 0 | **2** | **2** |
| road_khong | 2 | 25 | 6 | 2 | 0 | 0 |
| **Tổng lượt cảnh thiếu** | 15 | | 41 | 18 | **2/15** | **3/15** |

**Đổi cách đo có làm đổi kết luận "ô nào thiếu" không? Có, một phần.**
- Với embedding, ô `residential_co` rơi xuống dưới chỉ tiêu: 2 cảnh so với target 3. Ô này lại có 25 ảnh và 9 cảnh pHash.
- Với cả ba cách đếm có kiểm bằng mắt hỗ trợ (pHash, embedding, theo trip), số lượt cảnh thiếu lần lượt là 2/15, 3/15 và 8/15.
- Embedding nằm giữa pHash và cách đếm theo trip.

**Ví dụ bất đồng** (ảnh ở `out_D/embed/disagree_sheets/`, không chia sẻ vì `share_allowed=no`):
- **pHash tách, embedding gộp, đúng:** `k-0064 | k-0065` (drive 0052, kẹt xe dưới cầu vượt, cosine liền kề 0,980). Bố cục cảnh gần như không đổi; pHash vẫn tách vì Hamming tới anchor vượt T.
- **pHash gộp, embedding tách, sai:** `k-0092 | k-0093` (drive 0060, xe đứng ở ngã tư, chỉ có người đi xe đạp chạy ngang). Cosine liền kề là 0,945, nhưng cosine tới anchor đã dưới 0,90 nên embedding mở cảnh mới.
  - Embedding nhạy với **vật thể chuyển động nổi bật** (người đi xe đạp) trong một cảnh tĩnh. pHash, vốn dựa trên cấu trúc sáng tối tổng thể, thì không.
  - Đây là kiểu sai ngược với pHash: pHash nhạy với chuyển động của camera.
- **Cả hai cùng tách sai:** `k-0083 | k-0084` (cosine liền kề 0,983). Embedding cũng tách tại đây, cùng nguyên nhân so với anchor.

**Phạm vi kết luận.**
- Trên **53 cặp ảnh trong 6 drive này**, với τ=0,90 và T=10, embedding ít tách sai hơn pHash (10/53 so với 32/53). Cả hai đều chưa có ca gộp sai, nhưng tập cặp không đủ để đo gộp sai.
- Không kết luận "embedding tốt hơn" nói chung.

**Giới hạn của phần này.**
- Số cặp ít, chỉ một người chấm, chưa kiểm lại lần 2.
- 30 cặp gốc lấy mẫu từ kết quả pHash; 37 cặp bất đồng chỉ gồm frame liền kề.
- Không có cặp âm (khác cảnh), nên không đo được gộp sai.

## Demo và đóng góp

**Đóng góp.** Bài làm một mình, toàn bộ các bước do tôi thực hiện. Có dùng trợ lý AI (Claude Code) để:
- tải dữ liệu, chạy script,
- gán nhãn `co_nguoi` và `near_duplicate` bằng cách xem từng ảnh,
- tra cứu giấy phép trên trang KITTI,
- soạn báo cáo.

**Giới hạn kiểm chứng.** Chỉ có một người kiểm, không chấm chéo. Mỗi cặp mới kiểm một lần, chưa kiểm lại 5 cặp lần 2 để đo độ nhất quán.

**Demo.**
1. Chạy lại `d16_trackD.py` với T=10, G=50, seed=16 và cho thấy ra đúng bảng trên.
2. Mở `pair_sheets/k-0083__k-0084.png` để giải thích ca tách sai do so với anchor: Hamming giữa hai frame liền kề chỉ là 2, nhưng `k-0084` cách anchor `k-0075` tới 12 bit (> T=10).

**Thử thách bổ sung.**
- Phân tích độ nhạy theo T: `results/threshold_sweep.csv`.
- Cách đếm tham khảo theo `trip_id`: `results/coverage_by_trip.csv`.
- So sánh với embedding ResNet18, cùng quy tắc anchor: mục "Thử thách bổ sung" ở trên và `results/embed/`. Script `d16_embed_compare.py` do Claude viết theo yêu cầu của tôi.
