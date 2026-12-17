# Phân công đề tài 21: SNA-Insight

Phân tích mạng xã hội và phát hiện cộng đồng (★★★☆). Nhóm: **Trưởng nhóm (TN)** và **Dương**. Bản chốt, nhóm 2 người đã được giảng viên đồng ý.

Hướng riêng của nhóm (ngoài đề gốc): AI (node2vec) và security (phát hiện tài khoản bất thường, gian lận trên đồ thị).

## Nguyên tắc

- Mỗi người làm trọn phần của mình: mô hình toán, chứng minh, code, test, đoạn báo cáo. Khi vấn đáp, ai cũng phải giải thích được phần mình.
- Thuật toán lõi phải tự cài đặt. NetworkX, igraph, leidenalg chỉ dùng để đối chứng (R1).
- Mọi thay đổi vào `main` qua pull request, người còn lại duyệt (R9). Ai viết thì người đó commit, vì lịch sử commit là căn cứ tính điểm cá nhân.

## Phân công chính

Điểm khối lượng là ước lượng tương đối để so hai phần, không phải số giờ.

### Trưởng nhóm

| Mã | Việc | Yêu cầu của đề | Điểm |
|---|---|---|---|
| A1 | Tạo repo, cấu trúc 3 lớp, CI (test, độ phủ, mypy, Lean), Docker | R2, R4, R9 | 5 |
| A2 | Cấu trúc đồ thị lõi (danh sách kề / CSR), BFS | nền cho mọi phần | 3 |
| A3 | Bậc, độ gần, độ trung gian Brandes (chính xác và xấp xỉ), chứng minh | F2, T1, N3 | 8 |
| A4 | PageRank (lặp lũy thừa và thuật toán đẩy), chứng minh | F2, T2 | 6 |
| A5 | Hình thức hóa bằng Lean 4: PageRank là ánh xạ co | M6 | 6 |
| A6 | Dự đoán liên kết (láng giềng chung, Jaccard, Adamic–Adar), AUC, precision@k | F6, T6 | 4 |
| A7 | Lớp API FastAPI | R2 | 3 |
| A8 | node2vec và thử nghiệm phát hiện bất thường / gian lận | hướng mở rộng | 6 |
| A9 | Triển khai bản demo, ghép và rà báo cáo | R7, hồ sơ nộp | 3 |
| | **Tổng** | | **44** |

### Dương

| Mã | Việc | Yêu cầu của đề | Điểm |
|---|---|---|---|
| B1 | Nhập CSV, GraphML, lấy dữ liệu mở; xử lý file sai định dạng | F1, R5, R6 | 3 |
| B2 | Tarjan (liên thông mạnh, cầu, đỉnh cắt), đường ngắn nhất, đếm đường bằng Aᵏ | F3, F5, T5 | 5 |
| B3 | Louvain và Leiden, chứng minh ΔQ | F4, T3 | 8 |
| B4 | Trình bày tính NP-khó của cực đại mô-đun, thí nghiệm giới hạn phân giải | T4, M7 | 3 |
| B5 | Cộng đồng theo thời gian | F7 | 4 |
| B6 | Giao diện web React + Cytoscape.js / Sigma.js | F2–F7 (hiển thị), R6 | 8 |
| B7 | Nghiên cứu mạng đồng tác giả Việt Nam từ OpenAlex (thu thập, diễn giải) | N4 | 3 |
| | **Tổng** | | **34** |

Tỷ lệ khối lượng: TN khoảng 56%, Dương khoảng 44%.

## Việc làm chung (không tính vào điểm khối lượng)

| Việc | Cách chia |
|---|---|
| Phát biểu hình thức (M1), độ phức tạp (M3) | Mỗi người viết cho phần mình |
| Test đơn vị, đối chứng, property-based; độ phủ lõi ≥ 85% (R3) | Mỗi người test phần mình |
| Mutation testing trên ít nhất một module (R3) | TN làm trên module PageRank |
| Đối chứng NetworkX trên mạng chuẩn (N1) | Mỗi người phần mình |
| Đo trên mạng khoảng 10⁶ cạnh, profiling, tối ưu (N2, R8) | TN: chỉ số trung tâm. Dương: cộng đồng |
| Dự đoán liên kết trên dữ liệu OpenAlex, tách theo năm (N4) | Dương đưa dữ liệu, TN chạy A6 |
| Báo cáo PDF 25–40 trang | Mỗi người viết chương của mình, TN ghép |
| Video demo ≤ 5 phút, slide, bảng phân công có chữ ký | Cùng làm |
| Khai báo việc dùng công cụ AI trong phụ lục (mục 1.8) | Mỗi người ghi phần mình |

## Lộ trình theo 4 giai đoạn của đề

| Giai đoạn | Trưởng nhóm | Dương | Xong khi |
|---|---|---|---|
| GĐ1. Đề cương | A1, thiết kế giao diện lớp đồ thị | Khảo sát dữ liệu, phác giao diện | Đề cương 2–3 trang, repo chạy được CI |
| GĐ2. Lõi thuật toán | A2, A3, A4, A6 | B1, B2, B3 | Lõi chạy trên dữ liệu nhỏ, khớp vét cạn / NetworkX |
| GĐ3. Bản beta | A5, A7, A8 | B4, B5, B6 | Web demo được, có số liệu sơ bộ, báo cáo nháp |
| GĐ4. Hoàn thiện | A9, N3 | B7 | Đủ hồ sơ nộp, gắn tag `v1.0` |

**Thứ tự phụ thuộc:** A2 làm trước, vì B2 và B3 dùng cấu trúc đồ thị này. Hai người cần chốt giao diện lớp đồ thị ngay ở GĐ1. B6 cần A7, nên chốt định dạng JSON của API sớm để Dương làm giao diện với dữ liệu giả.

## Công nghệ đã chốt

| Hạng mục | Chọn | Lý do |
|---|---|---|
| Lõi thuật toán | Python 3.12, NumPy | Theo quy ước của giáo trình (R2) |
| Tăng tốc | **Numba** (`@njit`) | Không cần trình biên dịch C trên Windows, chỉ thêm một dòng trước hàm, vẫn đạt yêu cầu "vòng tối ưu có số liệu trước/sau" (R8) |
| Biểu diễn đồ thị | CSR (mảng `indptr`, `indices`) | Numba chạy tốt trên mảng NumPy |
| API | FastAPI | Theo gợi ý của đề |
| Giao diện | React + Cytoscape.js | Theo gợi ý của đề |
| Kiểm thử | pytest, Hypothesis, mutmut | Test thuộc tính và mutation testing (R3) |
| Kiểu tĩnh, CI | mypy, GitHub Actions | R9 |
| Đối chứng | NetworkX, igraph, leidenalg | Chỉ dùng để so kết quả, không đưa vào lõi (R1) |

**Quy trình tối ưu hiệu năng** (mỗi người làm cho phần của mình):
1. Viết bản Python thuần, cho đúng và có test. Bản này giữ lại làm mốc đối chiếu.
2. Đo bằng `cProfile`, tìm đoạn chậm nhất.
3. Chỉ thêm `@njit` vào đoạn đó, so kết quả với bản thuần, rồi đo lại.
4. Ghi số liệu trước và sau vào báo cáo (R8: lặp đủ số lần, báo trung vị và khoảng tứ phân vị, ghi cấu hình máy).

Mức cần đạt (từ đề): chỉ số trung tâm và cộng đồng chạy trên mạng khoảng 10⁶ cạnh, so thời gian với igraph và leidenalg (N2). Đề không bắt phải nhanh bằng igraph, nhưng phải đo và giải thích chênh lệch.

## Đã thống nhất

- Nhóm 2 người đã được giảng viên đồng ý.
- Nếu thiếu thời gian, cắt A8 (không bắt buộc) trước. Không cắt A5, vì thiếu Lean thì tiêu chí mô hình toán tối đa 6,0.
- Đăng ký đề 21 sớm, vì mỗi lớp chỉ giao một đề cho một nhóm.
