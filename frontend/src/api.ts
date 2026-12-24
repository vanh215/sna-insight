// Hợp đồng JSON giữa giao diện và backend (xem docs/api.md).
export type Partition = { membership: number[]; modularity: number };
export type Slice = {
  start: number;
  end: number;
  modularity: number;
  communities: { id: number; members: number[] }[];
  edges: [number, number][];
};
export type TemporalEvent = { kind: string; start: number; sources: number[]; targets: number[] };
export type Analysis = {
  id: string;
  directed: boolean;
  n: number;
  m: number;
  labels: string[];
  shown: number[];
  edges: { source: number; target: number; weight: number; bridge: boolean }[];
  articulation: number[];
  bridgeCount: number;
  components: number;
  partitions: Record<"leiden" | "louvain", Partition>;
  centrality: Record<string, number[]>;
  temporal: { slices: Slice[]; events: TemporalEvent[] } | null;
};
export type Candidate = { node: number; common: number; jaccard: number; adamicAdar: number };

async function request<T>(url: string, init?: RequestInit): Promise<T> {
  let response: Response;
  try {
    response = await fetch(url, init);
  } catch {
    throw new Error("Không kết nối được máy chủ. Hãy chạy: uvicorn snainsight.api.main:app");
  }
  const data = await response.json().catch(() => null);
  if (!response.ok || data === null) {
    throw new Error(data?.error ?? `Máy chủ trả lỗi ${response.status}`);
  }
  return data as T;
}

// Mạng mẫu được gửi lên máy chủ để mọi công cụ dùng được ngay; nếu không có máy chủ
// (chạy riêng giao diện) thì hiện dữ liệu tính sẵn.
export async function loadDemo(): Promise<Analysis> {
  try {
    const response = await fetch("./demo.csv");
    if (!response.ok) throw new Error("demo.csv");
    return await upload(new File([await response.blob()], "demo.csv"), false);
  } catch {
    return request<Analysis>("./mock.json");
  }
}
export const upload = (file: File, directed: boolean) =>
  request<Analysis>(`/api/graphs?filename=${encodeURIComponent(file.name)}&directed=${directed ? 1 : 0}`, {
    method: "POST",
    body: file,
  });
export const findPath = (id: string, source: number, target: number) =>
  request<{ path: number[] | null }>(`/api/graphs/${id}/path?source=${source}&target=${target}`);
export const countWalks = (id: string, source: number, k: number) =>
  request<{ counts: string[] }>(`/api/graphs/${id}/walks?source=${source}&k=${k}`);
export const predictLinks = (id: string, source: number) =>
  request<{ candidates: Candidate[] }>(`/api/graphs/${id}/predict?source=${source}`);
