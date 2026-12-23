# Chứng minh tính đúng của thuật toán Brandes (T1)

Bản nháp do Claude Code soạn, đã ghi trong `docs/AI_USAGE.md`. Người nộp phải đọc, hiểu và tự trình bày lại được.

## 1. Ký hiệu

Đồ thị $G=(V,E)$ không trọng số, có hướng hoặc vô hướng (vô hướng: mỗi cạnh là hai cung ngược chiều). $n=|V|$, $m=|E|$.

- $d(s,v)$: độ dài đường đi ngắn nhất từ $s$ đến $v$ (số cạnh).
- $\sigma_{sv}$: số đường đi ngắn nhất từ $s$ đến $v$, với quy ước $\sigma_{ss}=1$. Bằng 0 nếu $v$ không tới được từ $s$.
- $\sigma_{st}(v)$: số đường đi ngắn nhất từ $s$ đến $t$ đi qua $v$. Quy ước $\sigma_{st}(t)=\sigma_{st}$.
- $P_s(w)=\{u : (u,w)\in E,\ d(s,u)+1=d(s,w)\}$: tập đỉnh đứng ngay trước $w$ trên một đường ngắn nhất từ $s$.
- Độ phụ thuộc của $s$ vào $v$:
$$\delta_s(v)=\sum_{t\ne s,\,t\ne v,\,\sigma_{st}>0}\frac{\sigma_{st}(v)}{\sigma_{st}}.$$
- Độ trung gian: $C_B(v)=\sum_{s\ne v}\delta_s(v)$.

Ở đây "đường đi" luôn là đường đi đơn (không lặp đỉnh).

## 2. Hai bổ đề

**Bổ đề 0 (đường con của đường ngắn nhất là ngắn nhất).** Nếu $P$ là đường ngắn nhất từ $s$ đến $t$ và $u$ nằm trên $P$ thì đoạn $s\to u$ của $P$ là đường ngắn nhất từ $s$ đến $u$.

*Chứng minh.* Nếu có đường $s\to u$ ngắn hơn, thay nó vào $P$ được một bước đi $s\to t$ ngắn hơn $P$. Một bước đi ngắn hơn chứa một đường đi đơn còn ngắn hơn nữa (bỏ các chu trình), mâu thuẫn với việc $P$ ngắn nhất. $\square$

**Bổ đề 1 (đếm đường đi).** Với $v\neq s$:
$$\sigma_{sv}=\sum_{u\in P_s(v)}\sigma_{su}.$$

*Chứng minh.* Mỗi đường ngắn nhất $s\to v$ có một cung cuối $(u,v)$. Theo Bổ đề 0, đoạn $s\to u$ là đường ngắn nhất, nên $d(s,u)=d(s,v)-1$, tức $u\in P_s(v)$. Ngược lại, với $u\in P_s(v)$, nối cung $(u,v)$ vào một đường ngắn nhất $s\to u$ cho đường độ dài $d(s,u)+1=d(s,v)$, tức ngắn nhất. Hai ánh xạ này nghịch đảo nhau, và các đường có cung cuối khác nhau là khác nhau. Vậy số đường là tổng theo $u$. $\square$

**Bổ đề 2 (đường qua một đỉnh).** Với $s,t,v$ phân biệt, nếu $d(s,v)+d(v,t)=d(s,t)$ thì $\sigma_{st}(v)=\sigma_{sv}\,\sigma_{vt}$; ngược lại $\sigma_{st}(v)=0$.

*Chứng minh.* Một đường ngắn nhất $s\to t$ đi qua $v$ là ghép của một đường $s\to v$ và một đường $v\to t$. Độ dài tổng bằng $d(s,t)$. Mỗi đoạn dài ít nhất $d(s,v)$ và $d(v,t)$ tương ứng, nên khi $d(s,v)+d(v,t)>d(s,t)$ không có đường nào (trường hợp 0), còn khi bằng nhau thì cả hai đoạn đều ngắn nhất. Ngược lại, ghép một đường ngắn nhất $s\to v$ với một đường ngắn nhất $v\to t$ cho một bước đi độ dài $d(s,t)$. Bước đi ngắn nhất không lặp đỉnh (nếu lặp, bỏ chu trình sẽ ngắn hơn), nên là đường đi đơn qua $v$. Cách tách đường theo $v$ là duy nhất vì $v$ xuất hiện đúng một lần. Vậy có $\sigma_{sv}\sigma_{vt}$ đường. $\square$

## 3. Định lý chính

**Định lý (công thức tích lũy phụ thuộc, Brandes 2001).** Với $s$ cố định và mọi $v\neq s$:
$$\boxed{\ \delta_s(v)=\sum_{w:\ v\in P_s(w)}\frac{\sigma_{sv}}{\sigma_{sw}}\bigl(1+\delta_s(w)\bigr)\ }$$
(tổng rỗng bằng 0).

*Chứng minh.* Cố định $t\ne s,v$ với $\sigma_{st}>0$ và một đường ngắn nhất $P$ từ $s$ đến $t$ đi qua $v$. Vì $t\ne v$, $v$ có đỉnh kế tiếp $w$ trên $P$. Theo Bổ đề 0, $d(s,w)=d(s,v)+1$, nên $v\in P_s(w)$. Vì $v$ chỉ xuất hiện một lần trên $P$, $w$ xác định duy nhất. Do đó các đường qua $v$ được chia rời nhau theo $w$:
$$\sigma_{st}(v)=\sum_{w:\,v\in P_s(w)}\sigma_{st}(v,w),$$
với $\sigma_{st}(v,w)$ là số đường ngắn nhất $s\to t$ dùng cung $(v,w)$.

Tính $\sigma_{st}(v,w)$ khi $v\in P_s(w)$. Một đường dùng cung $(v,w)$ gồm đoạn $s\to v$ (ngắn nhất, $\sigma_{sv}$ cách), cung $(v,w)$, và đoạn $w\to t$. Giống chứng minh Bổ đề 2, đường này ngắn nhất khi và chỉ khi $d(s,w)+d(w,t)=d(s,t)$, và khi đó đoạn $w\to t$ ngắn nhất ($\sigma_{wt}$ cách). Vậy
$$\sigma_{st}(v,w)=\sigma_{sv}\,\sigma_{wt}\cdot[\,d(s,w)+d(w,t)=d(s,t)\,].$$
Cũng theo Bổ đề 2, $\sigma_{st}(w)=\sigma_{sw}\,\sigma_{wt}\cdot[\,d(s,w)+d(w,t)=d(s,t)\,]$ (và $\sigma_{st}(w)=\sigma_{st}$ nếu $w=t$, vì $\sigma_{wt}=1$). Chia hai đẳng thức, với mọi $w$ có $v\in P_s(w)$:
$$\frac{\sigma_{st}(v,w)}{\sigma_{st}}=\frac{\sigma_{sv}}{\sigma_{sw}}\cdot\frac{\sigma_{st}(w)}{\sigma_{st}}.$$

Lấy tổng theo $t\ne s,v$ và đổi thứ tự tổng:
$$\delta_s(v)=\sum_{w:\,v\in P_s(w)}\frac{\sigma_{sv}}{\sigma_{sw}}\sum_{t\ne s,v}\frac{\sigma_{st}(w)}{\sigma_{st}}.$$
Ta tính tổng trong, ký hiệu $S=\sum_{t\ne s,v}\sigma_{st}(w)/\sigma_{st}$. Nhắc lại $\delta_s(w)=\sum_{t\ne s,w}\sigma_{st}(w)/\sigma_{st}$. Chú ý $w\ne s$ (vì $d(s,w)\ge1$) và $w\ne v$. Hai tổng này cùng chạy trên mọi $t\notin\{s,v,w\}$ và chỉ khác nhau ở hai chỉ số:

- $t=w$ chỉ có trong $S$. Số hạng bằng $\sigma_{sw}(w)/\sigma_{sw}=1$ (theo quy ước $\sigma_{st}(t)=\sigma_{st}$).
- $t=v$ chỉ có trong $\delta_s(w)$. Số hạng là $\sigma_{sv}(w)/\sigma_{sv}$, bằng 0 vì $d(s,w)>d(s,v)$ nên $w$ không nằm trên đường ngắn nhất từ $s$ đến $v$.

Vậy $S=1+\delta_s(w)$.

Thay vào trên, suy ra công thức cần chứng minh. $\blacksquare$

## 4. Tính đúng của thuật toán (bất biến vòng lặp)

Thuật toán trong `centrality.py` với mỗi nguồn $s$: (a) chạy BFS ghi `dist`, `sigma`, `preds` và thứ tự thăm `order`; (b) duyệt `order` ngược, với mỗi $w$ và mỗi $v\in$ `preds[w]` cộng `sigma[v]/sigma[w]*(1+delta[w])` vào `delta[v]`.

**Giai đoạn (a).** Khi BFS lấy $w$ ra khỏi hàng đợi, `dist[w]` đã đúng (tính chất BFS: đỉnh ra khỏi hàng đợi theo thứ tự không giảm của khoảng cách). `sigma[v]` được cộng `sigma[w]` đúng lúc `dist[v]==dist[w]+1`, nên khi $v$ ra khỏi hàng đợi, `sigma[v]`$=\sum_{u\in P_s(v)}$`sigma[u]` (mọi $u\in P_s(v)$ có khoảng cách nhỏ hơn nên đã được xử lý trước $v$, và `sigma[u]` đã đúng theo quy nạp). Theo Bổ đề 1 đó là $\sigma_{sv}$.

**Giai đoạn (b).** *Bất biến:* khi $w$ được lấy ra từ cuối `order`, `delta[w]`$=\delta_s(w)$.
- *Cơ sở:* đỉnh xa nhất không có đỉnh nào nhận nó làm tiền thân, tổng rỗng nên $\delta_s=0$, đúng với khởi tạo 0.
- *Bước quy nạp:* mọi $w'$ có $w\in P_s(w')$ có khoảng cách $d(s,w)+1$, nên đứng sau $w$ trong `order` và đã được xử lý trước $w$ khi duyệt ngược. Mỗi $w'$ đã cộng đúng số hạng $\frac{\sigma_{sw}}{\sigma_{sw'}}(1+\delta_s(w'))$ vào `delta[w]` (dùng giả thiết quy nạp cho $w'$). Theo Định lý, tổng này bằng $\delta_s(w)$.

Cuối cùng `scores[w] += delta[w]` với $w\ne s$ cho $C_B(w)=\sum_s\delta_s(w)$.

## 5. Độ phức tạp

Mỗi nguồn: BFS tốn $O(n+m)$; mỗi cung $(v,w)$ với $v\in P_s(w)$ được dùng đúng một lần ở giai đoạn (b), tổng $\le m$ lần, nên $O(n+m)$. Với $n$ nguồn: $O(nm)$ thời gian (khi đồ thị liên thông $m\ge n-1$). Bộ nhớ $O(n+m)$ vì `preds` được dựng lại cho mỗi nguồn.

## 6. Chuẩn hóa và lưu ý

- Đồ thị vô hướng: mỗi cặp không thứ tự $\{s,t\}$ bị đếm hai lần (một lần từ mỗi đầu), nên chia 2 nếu không chuẩn hóa.
- Chuẩn hóa chia cho $(n-1)(n-2)$, tức số cặp có thứ tự $(s,t)$ với $s,t\ne v$. Cách này trùng với NetworkX.
- `sigma` lưu bằng số thực 64 bit, nên số đường đi lớn hơn $2^{53}$ có thể mất độ chính xác. Kết quả vẫn dùng được nhưng không còn "chính xác" theo nghĩa số nguyên.

## 7. Câu hỏi thầy có thể hỏi

1. Vì sao đoạn đầu của một đường ngắn nhất cũng ngắn nhất? (Bổ đề 0)
2. Vì sao phải duyệt ngược thứ tự BFS? (để $\delta_s(w)$ đã xong khi dùng, bất biến ở mục 4)
3. Vì sao độ phức tạp là $O(nm)$ mà không phải $O(n^3)$?
4. Công thức khác gì nếu đồ thị có trọng số? (BFS thành Dijkstra, $O(nm+n^2\log n)$)
