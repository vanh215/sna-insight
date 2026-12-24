# Hợp đồng API giữa giao diện (B6) và backend (A7)

Cài đặt: `src/snainsight/api/main.py`; kiểu TypeScript ở `frontend/src/api.ts`. Đỉnh được gọi bằng chỉ số 0..n-1, tên nằm trong `labels`.

| Yêu cầu | Kết quả |
|---|---|
| `POST /api/graphs?filename=a.csv&directed=0` (thân: nội dung tệp) | `Analysis` |
| `GET /api/graphs/{id}/path?source=0&target=5` | `{"path": [0,2,5]}` hoặc `{"path": null}` |
| `GET /api/graphs/{id}/walks?source=0&k=3` | `{"counts": ["0","4",…]}` (chuỗi, vì số có thể rất lớn; k ≤ 50) |
| `GET /api/graphs/{id}/predict?source=0` | `{"candidates":[{"node","common","jaccard","adamicAdar"}]}` |

Lỗi: mã 4xx, `{"error": "thông báo", "line": 2}` (`line` có thể null).

`Analysis`: `id, directed, n, m, labels, shown` (đỉnh được vẽ, tối đa 1500), `edges[{source,target,weight,bridge}]`, `articulation[]`, `bridgeCount`, `components`, `partitions.{leiden,louvain}.{membership,modularity}`, `centrality.{tên: [giá trị theo đỉnh]}`, `temporal` (null nếu không có năm) gồm `slices[{start,end,modularity,communities[{id,members}],edges}]` và `events[{kind,start,sources,targets}]`, `kind` ∈ birth, continue, split, merge, death.

Độ đo trung tâm bỏ qua trọng số. `degree` là bậc ra chia (n-1). `closeness` chỉ có với đồ thị vô hướng; `closeness` và `betweenness` chỉ tính khi n <= 5000. `temporal` là null nếu có hơn 100 mốc thời gian khác nhau. Dự đoán liên kết coi đồ thị là vô hướng. Tệp tải lên tối đa 20 MB. `id` là chuỗi ngẫu nhiên, máy chủ chỉ giữ 8 đồ thị gần nhất. Hai giới hạn 5000 đỉnh và 20 MB đổi được bằng biến môi trường `SNA_MAX_EXACT` và `SNA_MAX_UPLOAD_MB`.
