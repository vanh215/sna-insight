# SNA-Insight: phần báo cáo của Dương (B1–B7)

> Bản nháp. Trước khi nộp: đọc hiểu từng chứng minh, đối chiếu tài liệu gốc ở mục 10, và khai báo việc dùng AI (mục 9).

## 1. Phát biểu bài toán (M1)

Cho đồ thị G = (V, E, w) với n = |V|, m = |E|, w: E → ℝ⁺; mỗi cạnh có thể kèm năm t(e).

| Bài toán | Đầu vào | Đầu ra |
|---|---|---|
| Nhập dữ liệu (F1) | tệp CSV/GraphML | đồ thị CSR, hoặc lỗi chỉ rõ nguyên nhân |
| Liên thông mạnh (F3) | đồ thị có hướng G | phân hoạch V theo quan hệ "u tới được v và v tới được u" |
| Cầu, đỉnh khớp (F3) | đồ thị vô hướng G | các cạnh / đỉnh mà khi xóa làm tăng số thành phần liên thông |
| Đường đi ngắn nhất (F5) | G, s, t | một đường đi s→t ít cạnh nhất (hoặc tổng trọng số nhỏ nhất) |
| Đếm đường đi bộ (F5) | G, u, k | số dãy u = x₀, x₁, …, x_k = v với (xᵢ, xᵢ₊₁) ∈ E, cho mọi v |
| Phát hiện cộng đồng (F4) | G | phân hoạch c: V → ℕ làm Q lớn |
| Cộng đồng theo thời gian (F7) | cạnh có năm, độ dài cửa sổ, ngưỡng θ | cộng đồng mỗi lát và các sự kiện giữa hai lát liền kề |

Độ đo mô-đun (γ là tham số phân giải, mặc định 1):

Q = (1/2m) Σ_{u,v} (A_uv − γ k_u k_v / 2m)·[c(u)=c(v)] = Σ_c [ L_c/m − γ (S_c/2m)² ],

với L_c là tổng trọng số cạnh trong cộng đồng c, S_c là tổng bậc các đỉnh của c, m là tổng trọng số cạnh. Khuyên tính hai lần vào bậc. Đồ thị có hướng được đối xứng hóa trước khi tìm cộng đồng.

## 2. Cài đặt

- **Biểu diễn:** CSR (`indptr`, `indices`, `weights`). `weighted.py` thêm trọng số và nhãn; đồ thị lõi `Graph` (A2) dùng được trực tiếp cho liên thông, đường đi và cộng đồng.
- **Nhập dữ liệu:** kiểm tra cột, trọng số dương hữu hạn, năm nguyên; lỗi CSV kèm số dòng; GraphML từ chối DOCTYPE/ENTITY.
- **Tarjan:** viết không đệ quy để không tràn ngăn xếp (kiểm thử đường đi 50 000 đỉnh).
- **Louvain/Leiden:** di chuyển cục bộ bằng hàng đợi; hai vòng lặp nóng trong `community/kernels.py` dùng chung mã cho bản Python thuần và bản Numba.

## 3. Chứng minh tính đúng đắn (M2, T3, T5)

### 3.1. Số đường đi bộ độ dài k bằng (A^k)_uv

A là ma trận kề 0/1. Quy nạp theo k.
- k = 0: A⁰ = I; có đúng một đường đi độ dài 0 từ u tới u và không có đường nào tới đỉnh khác.
- Giả sử đúng với k. Mỗi đường đi độ dài k+1 từ u tới v phân tích duy nhất thành một đường đi độ dài k từ u tới x, nối thêm cạnh (x, v). Vậy số đường là Σ_x (A^k)_ux · A_xv = (A^{k+1})_uv. ∎

Cài đặt chỉ tính hàng u bằng k lần nhân vectơ với ma trận thưa: O(k(n+m)) phép cộng. Dùng số nguyên lớn của Python nên không tràn (khi số rất lớn, mỗi phép cộng không còn là O(1)).

### 3.2. Tarjan: thành phần liên thông mạnh (SCC)

Ký hiệu disc[v] là thứ tự thăm; low[v] là disc nhỏ nhất của một đỉnh còn trên ngăn xếp mà cây con DFS gốc v tới được bằng tối đa một cạnh ngoài cây.

**Bổ đề.** Mỗi SCC C nằm trọn trong cây con DFS của đỉnh r ∈ C được thăm đầu tiên. *Chứng minh:* khi thăm r, mọi đỉnh khác của C chưa được thăm và tới được từ r qua các đỉnh chưa thăm (các đường đó nằm trong C), nên đều trở thành con cháu của r. ∎

**Mệnh đề.** Khi kết thúc v, low[v] = disc[v] khi và chỉ khi v là gốc của SCC chứa nó.
- Nếu v không phải gốc: có đường từ v tới gốc r, với disc[r] < disc[v]. Xét cạnh đầu tiên (x, y) trên đường đó rời cây con của v. y đã được thăm và thuộc cùng SCC chưa được lấy ra, nên còn trên ngăn xếp và disc[y] < disc[v]. Do đó low[v] < disc[v].
- Nếu v là gốc nhưng low[v] < disc[v]: tồn tại đỉnh y còn trên ngăn xếp, disc[y] < disc[v], tới được từ v. Đỉnh còn trên ngăn xếp luôn tới được một tổ tiên đang mở của nó; tổ tiên đó (được thăm trước v) tới được v qua cạnh cây. Vậy v cùng SCC với một đỉnh thăm sớm hơn, mâu thuẫn. ∎

Do đó khi gặp gốc v, các đỉnh trên ngăn xếp từ v trở lên chính là SCC của v (các SCC con đã được lấy ra trước, theo quy nạp trên thứ tự kết thúc). SCC được trả về theo thứ tự tô-pô ngược.

### 3.3. Cầu và đỉnh khớp

DFS trên đồ thị vô hướng không có cạnh chéo: mọi cạnh ngoài cây nối một đỉnh với tổ tiên của nó. Đồ thị ở đây đơn (cạnh lặp đã gộp).
- **Cạnh ngoài cây** không là cầu vì nằm trên chu trình.
- **Cạnh cây (p, c)** là cầu ⇔ low[c] > disc[p]: không có cạnh ngược nào từ cây con của c lên p hoặc cao hơn, nên xóa (p, c) sẽ tách cây con đó ra; ngược lại cạnh ngược đó cùng đường trên cây tạo chu trình qua (p, c).
- **Gốc** DFS là đỉnh khớp ⇔ có ít nhất hai con (hai cây con không có cạnh nối trực tiếp).
- **Đỉnh p khác gốc** là đỉnh khớp ⇔ có con c với low[c] ≥ disc[p]: cây con của c không vượt lên trên p được. ∎

### 3.4. ΔQ khi chuyển một đỉnh (T3)

**Mệnh đề.** Chuyển đỉnh i từ cộng đồng C sang D ≠ C:

ΔQ = (k_{i,D} − k_{i,C})/m − γ·k_i·(S_D − S_C + k_i)/(2m²),

trong đó k_{i,X} là tổng trọng số cạnh từ i tới các đỉnh khác i thuộc X; S_C, S_D lấy **trước** khi chuyển.

*Chứng minh.* Chỉ hai số hạng của C và D thay đổi. Gọi ℓ là trọng số khuyên tại i: L_C giảm k_{i,C}+ℓ, L_D tăng k_{i,D}+ℓ, nên phần L/m thay đổi (k_{i,D} − k_{i,C})/m. Phần bậc:
(S_C−k_i)² + (S_D+k_i)² − S_C² − S_D² = 2k_i(S_D − S_C + k_i).
Nhân với −γ/(4m²) được số hạng thứ hai. ∎

**Hệ quả.** Duyệt danh sách kề của i một lần là có k_{i,X} cho mọi cộng đồng lân cận; S_X được lưu sẵn và cập nhật O(1). Vậy chọn bước chuyển tốt nhất tốn O(deg i). Công thức được kiểm thử ngẫu nhiên đối chiếu với tính lại Q (`test_delta_q_formula`).

**Dừng.** Mỗi lần chuyển làm Q tăng ngặt và số phân hoạch hữu hạn, nên pha di chuyển cục bộ dừng. Gộp mỗi cộng đồng thành một đỉnh (giữ khuyên) không đổi L_c, S_c, m, nên không đổi Q.

### 3.5. Louvain có thể cho cộng đồng không liên thông, Leiden thì không

**Cơ chế.** Cho hai clique K₄ là A, B; đỉnh cầu 0 nối một cạnh vào A, một cạnh vào B, ba cạnh vào clique D = K₅. Xuất phát từ phân hoạch {A∪B∪{0}}, {D}: đỉnh 0 chuyển sang D (3 cạnh so với 2). Các đỉnh của A và B không muốn rời vì chuyển lẻ từng đỉnh làm Q giảm. Kết quả A∪B là một cộng đồng **không liên thông**, và Louvain gộp nó thành một đỉnh nên không sửa được nữa. Kiểm thử: `test_local_moving_can_disconnect_and_refinement_repairs_it`.

Lưu ý: ví dụ này xuất phát từ một phân hoạch trung gian được chọn trước. Chạy Louvain của nhóm từ phân hoạch đơn lẻ trên 1 200 đồ thị ngẫu nhiên (`experiments/disconnected_louvain.py`) chưa gặp trường hợp đứt nào. Traag và cộng sự báo cáo hiện tượng này trên mạng thực, nhất là khi lặp Louvain nhiều lần; nhóm chưa tái hiện được điều đó.

**Mệnh đề.** Mọi cộng đồng mà bản Leiden này trả về đều liên thông.

*Chứng minh.* (i) Trong pha tinh chỉnh, mỗi cộng đồng ban đầu là một đỉnh. Chỉ một đỉnh đang đứng một mình mới được gộp, và chỉ gộp vào cộng đồng có cạnh tới nó; theo quy nạp mọi cộng đồng tinh chỉnh liên thông. (ii) Đồ thị mức sau gộp theo cộng đồng tinh chỉnh, nên quy nạp theo mức: mỗi đỉnh gộp ứng với một tập đỉnh gốc liên thông. Nhánh dự phòng (tinh chỉnh không gộp được gì) gộp theo thành phần liên thông, giữ nguyên tính chất. (iii) Thuật toán chỉ kết thúc khi mỗi cộng đồng là đúng một đỉnh của mức hiện tại. ∎

Chứng minh này chỉ nói về tính liên thông. Các bảo đảm mạnh hơn của Traag và cộng sự (γ-density khi lặp đến hội tụ) không được chứng minh ở đây, và bản cài đặt chỉ chạy một lượt.

## 4. Độ khó của cực đại hóa mô-đun (T4)

**MODULARITY:** cho G và số K, có phân hoạch nào với Q ≥ K không?

**Định lý (Brandes và cộng sự, 2008).** MODULARITY là NP-đầy đủ theo nghĩa mạnh.

**Thuộc NP:** đoán phân hoạch, tính Q trong O(n+m).

**NP-khó, rút gọn từ 3-PARTITION:** cho 3k số nguyên dương a₁…a₃ₖ, Σaᵢ = kb, b/4 < aᵢ < b/2; hỏi có chia được thành k bộ ba, mỗi bộ tổng b không. Bài toán này NP-đầy đủ theo nghĩa mạnh nên được phép dựng đồ thị có kích thước đa thức theo giá trị các số.

*Dựng đồ thị.* Đặt a = Σaᵢ = kb. Tạo k clique H₁…H_k, mỗi clique a đỉnh. Với mỗi aᵢ tạo một đỉnh phần tử xᵢ, nối xᵢ tới aᵢ đỉnh trong **mỗi** clique, sao cho mỗi đỉnh clique kề đúng một đỉnh phần tử. Khi đó deg xᵢ = k·aᵢ, deg đỉnh clique = a, và 2m = k·a(a+1).

*Ngưỡng.* K = (a−1)/(a+1) + 2/(k(a+1)) − 1/k.

*Ý chính.* Bài báo chứng minh trong phân hoạch tối ưu: không clique nào bị chia, không cộng đồng nào chứa hai clique, không cộng đồng nào chỉ gồm đỉnh phần tử (nhóm **không chứng minh lại** ba bổ đề này). Vậy có đúng k cộng đồng, mỗi cộng đồng gồm một clique và một tập đỉnh phần tử có tổng s_j, Σs_j = a. Số cạnh nội bộ là k·a(a−1)/2 + a, không đổi theo cách chia. Tổng bậc cộng đồng j là a² + k·s_j. Do Σ(a² + k·s_j) cố định, Σ(a² + k·s_j)² nhỏ nhất khi và chỉ khi mọi s_j = a/k = b; lúc đó mỗi tổng bậc bằng 2m/k và Q = K. Vậy Q ≥ K đạt được ⇔ chia được các aᵢ thành k nhóm tổng b; do b/4 < aᵢ < b/2 mỗi nhóm có đúng ba số. ∎

Hệ quả: trừ khi P = NP, không có thuật toán thời gian đa thức tìm phân hoạch tối ưu, nên Louvain và Leiden là heuristic.

### 4.1. Chất lượng nghiệm (M4)

Louvain và Leiden cho **cận dưới** LB (một phân hoạch cụ thể). **Cận trên** UB lấy từ bài quy hoạch tuyến tính nới lỏng: biến x_ij ∈ [0,1] cho mỗi cặp đỉnh ("cùng cộng đồng"),

max (1/2m) [ Σ_i B_ii + 2 Σ_{i<j} B_ij x_ij ], với B_ij = A_ij − k_i k_j/2m,

ràng buộc bắc cầu x_ij + x_jk − x_ik ≤ 1. Mọi phân hoạch cho một nghiệm 0/1 chấp nhận được, nên giá trị tối ưu của bài nới lỏng không nhỏ hơn Q tối ưu. Ràng buộc chỉ được thêm khi bị vi phạm; bỏ bớt ràng buộc vẫn cho cận trên hợp lệ. gap = (UB − LB)/|LB|.

| Đồ thị (không trọng số) | n | m | LB | UB | gap | Thời gian (s) |
|---|---|---|---|---|---|---|
| karate | 34 | 78 | 0,41979 | 0,41979 | 0,00% | 5,7 |
| florentine | 15 | 20 | 0,39875 | 0,39875 | 0,00% | 0,2 |
| les_miserables | 77 | 254 | 0,56001 | 0,56088 | 0,15% | 0,8 |
| davis_southern_women | 32 | 89 | 0,33601 | 0,35235 | 4,87% | 0,4 |

Số liệu từ `experiments/modularity_bounds.py` (LB: tốt nhất trong 20 seed; dừng khi không còn ràng buộc bị vi phạm hoặc sau 600 s; bộ giải HiGHS chỉ dùng để chứng nhận). Karate và florentine: nghiệm **tối ưu đã chứng nhận** (trong sai số số thực của bộ giải). Hai đồ thị còn lại: chỉ là nghiệm khả thi tốt nhất tìm được; chưa biết khoảng cách do heuristic hay do cận LP lỏng.

Với đồ thị cỡ 10⁶ cạnh, bài LP có khoảng n²/2 biến nên không giải được. Cận trên duy nhất nhóm dùng là UB = 1 (vì Q ≤ L/m ≤ 1), nên gap chỉ mang tính hình thức: với LB ≈ 0,8 là khoảng 25%.

Đối chứng vét cạn (`tests/test_modularity_exact.py`): duyệt mọi phân hoạch trên đồ thị ngẫu nhiên tối đa 7 đỉnh, Louvain và Leiden không bao giờ vượt giá trị tối ưu.

## 5. Giới hạn phân giải (T4, M7)

Vòng r clique K_s, hai clique kề nhau nối bằng một cạnh. Đặt l = s(s−1)/2, m = r(l+1).
- Mỗi clique một cộng đồng: Q₁ = l/(l+1) − 1/r.
- Ghép từng cặp kề (r chẵn): Q₂ = (2l+1)/(2(l+1)) − 2/r.

Q₂ − Q₁ = 1/(2(l+1)) − 1/r > 0 ⇔ **r > 2(l+1) = s(s−1)+2**. Với s = 5, ngưỡng là 22.

Kết quả tính (`experiments/resolution_limit.py`, tốt nhất trong 10 seed):

| r | Q₁ | Q₂ | Leiden: số cộng đồng | Leiden γ=2: số cộng đồng |
|---|---|---|---|---|
| 10 | 0,8091 | 0,7545 | 10 | 10 |
| 20 | 0,8591 | 0,8545 | 20 | 20 |
| 22 | 0,8636 | 0,8636 | 22 | 22 |
| 24 | 0,8674 | 0,8712 | 13 | 24 |
| 40 | 0,8841 | 0,9045 | 21 | 40 |
| 100 | 0,8991 | 0,9345 | 32 | 45 |

Đúng ngưỡng lý thuyết, thuật toán bắt đầu ghép các clique dù mỗi clique rõ ràng là một cộng đồng. Tăng γ đẩy giới hạn ra xa nhưng không xóa bỏ nó (r = 100 vẫn bị ghép).

## 6. Độ phức tạp (M3)

| Thuật toán | Thời gian | Bộ nhớ |
|---|---|---|
| Tarjan SCC, cầu, đỉnh khớp | O(n+m) | O(n+m) |
| BFS / Dijkstra (heap nhị phân) | O(n+m) / O((n+m) log n) | O(n+m) |
| Đếm đường đi bộ | O(k(n+m)) phép cộng số lớn | O(n) số lớn |
| Một lần thăm đỉnh trong Louvain/Leiden | O(deg i) | O(n) |
| Gộp đồ thị (có sắp xếp) | O(m log m) mỗi mức | O(m) |
| Ghép cộng đồng hai lát | O(c₁·c₂·s) với s là cỡ cộng đồng | O(n) |

Tổng số lần thăm đỉnh của Louvain/Leiden không có chặn đa thức chặt được chứng minh ở đây; thời gian "gần tuyến tính" là quan sát thực nghiệm.

## 7. Thực nghiệm

### 7.1. Kiểm thử (R3, N1)
Đối chứng NetworkX (SCC, cầu, đỉnh khớp, đường đi, Q), NumPy (A^k), leidenalg (karate, Q = 0,4198); kiểm thử thuộc tính bằng Hypothesis; bản Numba và bản Python thuần cho cùng kết quả.

### 7.2. Hiệu năng (N2, R8)
Đồ thị tổng hợp planted partition: n = 200 000, m = 924 913, cộng đồng cỡ 50, tỷ lệ trộn 0,2, seed 1. Máy: Intel Core i7-13620H, 16 luồng, RAM 15,7 GB, Windows 11, Python 3.13.5. Trung vị 5 lần (Python thuần 1 lần), đã biên dịch JIT trước khi đo.

| Bản chạy | Thời gian (s) | IQR (s) | Q | NMI |
|---|---|---|---|---|
| Louvain Numba | 2,69 | 0,10 | 0,7900 | 0,8403 |
| Leiden Numba | 6,11 | 0,22 | 0,7901 | 0,8402 |
| igraph Louvain | 12,22 | 1,28 | 0,7901 | 0,8411 |
| leidenalg | 19,37 | 12,38 | 0,7902 | 0,8375 |
| Louvain Python thuần | 28,09 | — | 0,7901 | 0,8412 |
| Leiden Python thuần | 46,56 | — | 0,7901 | 0,8412 |

Đọc bảng cẩn thận:
- So với thư viện **chưa công bằng tuyệt đối**: `leidenalg.find_partition` mặc định chạy 2 vòng lặp, bản của nhóm chạy 1; số đo của leidenalg dao động lớn (IQR 12 s).
- Numba nhanh hơn Python thuần khoảng 10 lần (Louvain) và 8 lần (Leiden).
- cProfile cho thấy sau khi dùng Numba, thời gian chủ yếu ở sắp xếp khi gộp đồ thị. Đã thay sắp xếp n nhãn trong `_renumber` bằng sắp xếp c nhãn: một lượt profile giảm từ 6,26 s xuống 5,81 s, trung vị Leiden từ 6,44 s xuống 6,11 s. Mức cải thiện này nhỏ, nằm trong độ dao động.

### 7.3. Đối chiếu trên mạng thật SNAP (N2)

com-Amazon (n = 334 863, m = 925 872) và com-DBLP (n = 317 080, m = 1 049 866), tải ngày 23/12/2026, cùng máy ở mục 7.2. Trung vị 5 lần (bản Python thuần 1 lần). NMI chỉ tính trên các đỉnh thuộc đúng một cộng đồng trong danh sách top 5000 (Amazon: 3 179 đỉnh; DBLP: 79 535 đỉnh), vì cộng đồng thật chồng lấn và không phủ hết mạng.

**com-Amazon**

| Bản chạy | Thời gian (s) | IQR (s) | Q | NMI | Số cộng đồng |
|---|---|---|---|---|---|
| louvain numba | 2,88 | 0,28 | 0,9262 | 0,9148 | 256 |
| leiden numba | 6,09 | 0,73 | 0,9230 | 0,8948 | 185 |
| igraph louvain | 14,36 | 6,11 | 0,9261 | 0,9176 | 241 |
| leidenalg 1 vòng | 8,92 | 7,07 | 0,9246 | 0,9031 | 226 |
| leidenalg 2 vòng | 11,53 | 14,66 | 0,9295 | 0,9104 | 292 |
| louvain python | 22,97 | — | 0,9261 | 0,9127 | 251 |
| leiden python | 30,80 | — | 0,9236 | 0,8948 | 180 |

**com-DBLP**

| Bản chạy | Thời gian (s) | IQR (s) | Q | NMI | Số cộng đồng |
|---|---|---|---|---|---|
| louvain numba | 0,97 | 0,03 | 0,8195 | 0,5410 | 242 |
| leiden numba | 2,29 | 1,90 | 0,8175 | 0,5238 | 155 |
| igraph louvain | 19,50 | 11,15 | 0,8205 | 0,5387 | 249 |
| leidenalg 1 vòng | 6,48 | 0,50 | 0,8198 | 0,5280 | 158 |
| leidenalg 2 vòng | 19,20 | 9,74 | 0,8265 | 0,5348 | 219 |
| louvain python | 10,11 | — | 0,8208 | 0,5378 | 227 |
| leiden python | 80,37 | — | 0,8182 | 0,5253 | 162 |

Đọc bảng:
- Bản Numba nhanh hơn igraph và leidenalg trong các lần đo này. IQR của hai thư viện rất lớn (tới 15 s), nên không nên kết luận chính xác hơn mức "cùng cỡ hoặc nhanh hơn". igraph chạy cấu hình mặc định, không tinh chỉnh.
- Q của nhóm thấp hơn leidenalg 2 vòng khoảng 0,007–0,009. Leiden của nhóm còn thấp hơn Louvain của nhóm một chút. Giả thuyết (chưa kiểm chứng): do bản Leiden chỉ chạy một lượt, chưa lặp lại từ phân hoạch vừa tìm được.
- NMI thấp trên DBLP không có nghĩa thuật toán sai: "cộng đồng thật" là nơi công bố, còn cực đại mô-đun cho ra các cụm lớn hơn nhiều (giới hạn phân giải, mục 5).

## 8. Mạng đồng tác giả Đại học Bách khoa Hà Nội (B7, N4)

**Nguồn:** OpenAlex API, giấy phép CC0, truy cập 21/12/2026; bài công bố 2018–2025 có tác giả thuộc Hanoi University of Science and Technology (I94518387). Cạnh nối hai tác giả **thuộc trường** có bài chung; bỏ bài trên 25 tác giả. Dữ liệu chứa tên người nên để trong `data/raw/`, không đưa lên kho mã.

**Kết quả đã tính:** 11 461 bài; 6 532 tác giả, 18 000 cạnh; 276 thành phần liên thông, thành phần lớn nhất 5 704 đỉnh (87%); 914 cầu, 625 đỉnh khớp; Leiden cho 314 cộng đồng, Q = 0,877.

| Giai đoạn | Tác giả | Cộng đồng | Q | Cộng đồng tiếp tục từ giai đoạn trước |
|---|---|---|---|---|
| 2018–2019 | 1 252 | 175 | 0,940 | — |
| 2020–2021 | 1 991 | 189 | 0,903 | 14 |
| 2022–2023 | 2 843 | 249 | 0,929 | 19 |
| 2024–2025 | 3 199 | 270 | 0,940 | 20 |

**Diễn giải (là giả thuyết, chưa kiểm chứng):**
- Q cao gợi ý hợp tác tập trung trong các nhóm nhỏ, có thể ứng với phòng thí nghiệm hoặc bộ môn. Nhóm chưa đối chiếu cộng đồng với đơn vị thật.
- Số tác giả có đồng tác giả tăng khoảng 2,5 lần, có thể do công bố nhiều hơn hoặc do OpenAlex phủ dữ liệu tốt hơn.
- Rất ít cộng đồng được coi là "tiếp tục" (Jaccard ≥ 0,3); có thể do sinh viên tham gia ngắn hạn. Cần thử các ngưỡng khác trước khi kết luận.
- Hạn chế: OpenAlex có thể gộp hoặc tách nhầm tác giả trùng tên.

### 8.1. Dự đoán liên kết, chia theo năm (N4)

Học trên các cặp đồng tác giả đến hết năm Y, dự đoán các cặp **mới** xuất hiện sau năm Y. Ba điểm số và hàm đánh giá là mã A6 (`linkpred.py`); script: `experiments/linkpred_coauthor.py`. AUC so các cặp mới với 100 000 cặp chưa từng cộng tác lấy ngẫu nhiên, trung bình 5 seed (chênh giữa các seed không quá 0,0004).

- **Tác giả đã có:** chỉ xét tác giả đã xuất hiện trong tập học.
- **Mọi tác giả:** gồm cả người mới. Người mới không có láng giềng trong tập học nên luôn được 0 điểm.

| Học đến năm | Tập đỉnh | n | Cặp học | Cặp mới | p: cặp mới có láng giềng chung | AUC láng giềng chung | AUC Jaccard | AUC Adamic–Adar |
|---|---|---|---|---|---|---|---|---|
| 2022 | đã có | 3 654 | 9 215 | 1 302 | 0,307 | 0,6497 | 0,6493 | 0,6499 |
| 2022 | mọi tác giả | 6 532 | 9 215 | 8 785 | 0,046 | 0,5214 | 0,5214 | 0,5214 |
| 2023 | đã có | 4 551 | 11 982 | 1 034 | 0,351 | 0,6717 | 0,6712 | 0,6719 |
| 2023 | mọi tác giả | 6 532 | 11 982 | 6 018 | 0,060 | 0,5281 | 0,5281 | 0,5282 |
| 2024 | đã có | 5 450 | 14 755 | 639 | 0,366 | 0,6793 | 0,6787 | 0,6796 |
| 2024 | mọi tác giả | 6 532 | 14 755 | 3 245 | 0,072 | 0,5332 | 0,5331 | 0,5332 |

Precision@100 (tập đỉnh "đã có"):

| Học đến năm | Đoán ngẫu nhiên | Láng giềng chung | Jaccard | Adamic–Adar |
|---|---|---|---|---|
| 2022 | 0,00020 | 0,07 | 0,00 | 0,07 |
| 2023 | 0,00010 | 0,04 | 0,00 | 0,04 |
| 2024 | 0,00004 | 0,01 | 0,00 | 0,01 |

**Vì sao ba AUC gần như bằng nhau (đã chứng minh).** Cả ba điểm số dương đúng trên các cặp có láng giềng chung. Gọi p, q là tỷ lệ cặp mới và cặp âm có láng giềng chung, A₂ là AUC tính riêng trong nhóm điểm dương. Xét bốn trường hợp (dương/không dương của mỗi bên) được

AUC = 0,5 + (p − q)/2 + p·q·(A₂ − 0,5).

Ở đây q < 0,01 nên số hạng cuối, số hạng duy nhất phụ thuộc cách chấm điểm, không quá khoảng 0,002. AUC vì thế đo gần như chỉ **độ phủ** p.

**Kết quả tính được:**
- Với tác giả đã có, AUC khoảng 0,65–0,68: chỉ 31–37% cặp mới có láng giềng chung.
- Với mọi tác giả, AUC chỉ 0,52–0,53. Số cặp mới giữa các tác giả đã có chỉ chiếm 15–20% tổng số cặp mới, tức 80–85% cặp mới có ít nhất một người chưa xuất hiện trước đó.
- Precision@100 của láng giềng chung và Adamic–Adar là 0,01–0,07: thấp về giá trị tuyệt đối, nhưng gấp hàng trăm lần đoán ngẫu nhiên.
- Jaccard không trúng cặp nào trong 100 cặp đầu. Có 373–554 cặp đạt Jaccard = 1 (tức hai người có đúng cùng một tập cộng tác viên) và không cặp nào trở thành đồng tác giả.

**Hạn chế và điểm cần kiểm chứng thêm:** dữ liệu chỉ chia được theo năm; bỏ bài trên 25 tác giả; OpenAlex có thể gộp hoặc tách nhầm tác giả; nhiều cặp bằng điểm được xếp theo chỉ số đỉnh, nên precision@10 (0 đến 0,1) quá nhạy để kết luận. Có thể dự đoán tốt hơn nếu dùng thêm thông tin ngoài láng giềng chung (đơn vị, chủ đề), nhưng nhóm chưa thử.

## 9. Khai báo sử dụng AI (PDF §1.8)

Công cụ: Claude (Claude Code). Đã dùng để: viết mã B1–B7, kiểm thử, script thí nghiệm, giao diện và bản nháp chương này. **Sinh viên cần tự bổ sung:** phần nào đã sửa, đã kiểm tra bằng cách nào.

## 10. Tài liệu tham khảo

Nhóm cần mở và đối chiếu từng tài liệu trước khi nộp.
1. R. Tarjan, "Depth-first search and linear graph algorithms", SIAM J. Computing, 1972.
2. V. Blondel và cộng sự, "Fast unfolding of communities in large networks", J. Stat. Mech., 2008.
3. V. Traag, L. Waltman, N. J. van Eck, "From Louvain to Leiden", Scientific Reports, 2019.
4. U. Brandes và cộng sự, "On modularity clustering", IEEE TKDE, 2008.
5. S. Fortunato, M. Barthélemy, "Resolution limit in community detection", PNAS, 2007.
6. OpenAlex, https://openalex.org.
