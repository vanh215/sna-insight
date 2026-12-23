# PageRank: hội tụ và thuật toán đẩy (T2)

## Ký hiệu
$M$ là ma trận cột ngẫu nhiên: $M_{vu}=1/\deg^+(u)$ nếu có cung $u\to v$. Đỉnh không có cung ra được thay cột bằng một phân phối cố định (đều trong PageRank thường, $e_s$ trong PageRank cá nhân hóa). Với $0<\alpha<1$ và phân phối dịch chuyển $x$:
$$F_x(r)=\alpha Mr+(1-\alpha)x .$$

## 1. Ánh xạ co
Với mọi $z$: $\|Mz\|_1=\sum_v|\sum_u M_{vu}z_u|\le\sum_u|z_u|\sum_v M_{vu}=\|z\|_1$.
Do đó $\|F_x(a)-F_x(b)\|_1=\alpha\|M(a-b)\|_1\le\alpha\|a-b\|_1$.

$(\mathbb R^n,\|\cdot\|_1)$ đầy đủ nên theo định lý Banach, $F_x$ có đúng một điểm bất động $\pi(x)$ và $r_k=F_x(r_{k-1})$ hội tụ về nó.

## 2. Số bước
$\|r_k-\pi\|_1\le\alpha^k\|r_0-\pi\|_1\le 2\alpha^k$, nên để sai số không quá $\varepsilon$ chỉ cần
$$k\ge\frac{\ln(2/\varepsilon)}{\ln(1/\alpha)} .$$

Điều kiện dừng trong mã: $\|r_k-\pi\|_1\le\alpha\|r_{k-1}-\pi\|_1\le\alpha(\|r_{k-1}-r_k\|_1+\|r_k-\pi\|_1)$, suy ra
$$\|r_k-\pi\|_1\le\frac{\alpha}{1-\alpha}\|r_k-r_{k-1}\|_1 .$$

## 3. Bất biến của phép đẩy
$\pi(x)=(1-\alpha)\sum_{k\ge0}\alpha^kM^kx$ tuyến tính theo $x$, và
$$\pi(e_u)=(1-\alpha)e_u+\alpha\,\pi(Me_u).\quad(*)$$

**Bất biến:** $\pi(e_s)=p+\pi(r)$.
Ban đầu $p=0$, $r=e_s$. Đẩy tại $u$: lấy $r_u$ ra khỏi $r$, cộng $(1-\alpha)r_u$ vào $p_u$, cộng $\alpha r_uMe_u$ vào $r$. Theo $(*)$ và tính tuyến tính, $p+\pi(r)$ không đổi.

## 4. Khối lượng công việc và sai số
$M$ bảo toàn tổng của vectơ không âm nên $\|\pi(r)\|_1=\|r\|_1$, suy ra $\|p\|_1+\|r\|_1=1$.
Chỉ đẩy khi $r_u\ge\varepsilon\,d_u$ với $d_u=\max(\deg^+(u),1)$, mỗi lần đẩy làm $\|p\|_1$ tăng ít nhất $(1-\alpha)\varepsilon d_u$. Vì $\|p\|_1\le1$:
$$\sum_{\text{các lần đẩy}}d_u\le\frac{1}{\varepsilon(1-\alpha)} .$$
Vậy thuật toán dừng, và công việc là $O(1/(\varepsilon(1-\alpha)))$, không phụ thuộc kích thước đồ thị.

Khi dừng, $r_u<\varepsilon d_u$ với mọi $u$, nên $\|\pi(e_s)-p\|_1=\|r\|_1<\varepsilon\sum_u d_u$.
