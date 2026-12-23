import { useEffect, useMemo, useState } from "react";
import { Analysis, Candidate, countWalks, findPath, loadDemo, predictLinks, upload } from "./api";
import { GraphView } from "./GraphView";

const COLORS = ["#2563eb", "#f59e0b", "#10b981", "#8b5cf6", "#ef4444", "#06b6d4", "#84cc16", "#ec4899", "#a16207", "#64748b"];
const color = (c: number | undefined) => (c === undefined ? "#d1d5db" : COLORS[c % COLORS.length]);
const EVENT_NAMES: Record<string, string> = { birth: "Hình thành", continue: "Tiếp tục", split: "Phân tách", merge: "Sáp nhập", death: "Tan rã" };

export function App() {
  const [data, setData] = useState<Analysis | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [directed, setDirected] = useState(false);
  const [algorithm, setAlgorithm] = useState<"leiden" | "louvain">("leiden");
  const [slice, setSlice] = useState(-1); // -1: toàn bộ mạng
  const [source, setSource] = useState(0);
  const [target, setTarget] = useState(1);
  const [k, setK] = useState(3);
  const [path, setPath] = useState<number[] | null>(null);
  const [message, setMessage] = useState("");
  const [walks, setWalks] = useState<string[] | null>(null);
  const [candidates, setCandidates] = useState<Candidate[] | null>(null);
  const [measure, setMeasure] = useState("pagerank");

  function show(next: Analysis) {
    setData(next);
    setSlice(-1);
    setSource(next.shown[0] ?? 0);
    setTarget(next.shown[1] ?? 0);
    clear();
  }
  function clear() {
    setPath(null);
    setWalks(null);
    setCandidates(null);
    setMessage("");
  }
  async function run(task: () => Promise<void>) {
    setBusy(true);
    setError("");
    try {
      await task();
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setBusy(false);
    }
  }
  useEffect(() => {
    void run(async () => show(await loadDemo()));
  }, []);

  const view = useMemo(() => {
    if (!data) return null;
    const current = slice >= 0 ? data.temporal?.slices[slice] : undefined;
    const community = new Map<number, number>();
    if (current) current.communities.forEach((c) => c.members.forEach((v) => community.set(v, c.id)));
    else data.partitions[algorithm].membership.forEach((c, v) => community.set(v, c));
    const cuts = new Set(data.articulation);
    const onPath = new Set(path ?? []);
    const steps = new Set((path ?? []).slice(1).flatMap((v, i) => [`${path![i]}-${v}`, ...(data.directed ? [] : [`${v}-${path![i]}`])]));
    const nodes = data.shown
      .filter((v) => !current || community.has(v))
      .map((v) => ({ id: v, label: data.labels[v], color: color(community.get(v)), cut: !current && cuts.has(v), highlight: onPath.has(v) }));
    const edges = current
      ? current.edges.map(([s, t]) => ({ source: s, target: t, bridge: false, highlight: false }))
      : data.edges.map((e) => ({ ...e, highlight: steps.has(`${e.source}-${e.target}`) }));
    return { nodes, edges, current };
  }, [data, algorithm, slice, path]);

  const ranking = useMemo(() => {
    const values = data?.centrality[measure];
    return values ? values.map((x, v) => [v, x] as const).sort((a, b) => b[1] - a[1]).slice(0, 8) : [];
  }, [data, measure]);

  const offline = data?.id === "mock";
  const options = data?.shown.map((v) => (
    <option key={v} value={v}>{data.labels[v]}</option>
  ));

  return (
    <div className="app">
      <aside>
        <h1>SNA-Insight</h1>
        <label className="file">
          Tải mạng (CSV hoặc GraphML)
          <input
            type="file"
            accept=".csv,.tsv,.txt,.graphml,.xml"
            disabled={busy}
            onChange={(e) => {
              const file = e.target.files?.[0];
              e.target.value = "";
              if (file) void run(async () => show(await upload(file, directed)));
            }}
          />
        </label>
        <label><input type="checkbox" checked={directed} onChange={(e) => setDirected(e.target.checked)} /> Đồ thị có hướng</label>
        {busy && <p role="status">Đang xử lý…</p>}
        {error && <p className="error" role="alert">{error}</p>}

        {data && (
          <>
            <dl>
              <dt>Đỉnh</dt><dd>{data.n}</dd>
              <dt>Cạnh</dt><dd>{data.m}</dd>
              <dt>{data.directed ? "Thành phần liên thông mạnh" : "Thành phần liên thông"}</dt><dd>{data.components}</dd>
              <dt>Cầu (nét đứt)</dt><dd>{data.bridgeCount}</dd>
              <dt>Đỉnh khớp (hình thoi)</dt><dd>{data.articulation.length}</dd>
              <dt>Số cộng đồng</dt><dd>{new Set(data.partitions[algorithm].membership).size}</dd>
              <dt>Độ đo mô-đun Q</dt><dd>{data.partitions[algorithm].modularity.toFixed(4)}</dd>
            </dl>
            {data.shown.length < data.n && <p className="note">Chỉ vẽ {data.shown.length} đỉnh bậc cao nhất.</p>}
            <label>Thuật toán cộng đồng
              <select value={algorithm} onChange={(e) => setAlgorithm(e.target.value as "leiden" | "louvain")}>
                <option value="leiden">Leiden</option>
                <option value="louvain">Louvain</option>
              </select>
            </label>

            <h2>Đường đi và đường đi bộ</h2>
            {offline && <p className="note">Đang xem dữ liệu mẫu. Tải một tệp (ví dụ public/demo.csv) để dùng các công cụ này.</p>}
            <label>Từ<select value={source} onChange={(e) => { setSource(+e.target.value); clear(); }}>{options}</select></label>
            <label>Đến<select value={target} onChange={(e) => { setTarget(+e.target.value); clear(); }}>{options}</select></label>
            <button disabled={offline || busy} onClick={() => run(async () => {
              const found = (await findPath(data.id, source, target)).path;
              setSlice(-1);
              setPath(found);
              setMessage(found ? `${found.length - 1} cạnh: ${found.map((v) => data.labels[v]).join(" → ")}` : "Không có đường đi.");
            })}>Đường đi ngắn nhất</button>
            <label>Độ dài k<input type="number" min={0} max={50} value={k} onChange={(e) => { setK(+e.target.value); setWalks(null); }} /></label>
            <button disabled={offline || busy} onClick={() => run(async () => setWalks((await countWalks(data.id, source, k)).counts))}>Đếm đường đi độ dài k</button>
            {message && <p>{message}</p>}
            {walks && <p>(Aᵏ)[{data.labels[source]}, {data.labels[target]}] = <b>{walks[target]}</b></p>}
            <button disabled={offline || busy} onClick={() => run(async () => setCandidates((await predictLinks(data.id, source)).candidates))}>Dự đoán liên kết cho đỉnh "Từ"</button>
            {candidates && (candidates.length === 0 ? <p>Không có ứng viên.</p> : (
              <table>
                <thead><tr><th>Đỉnh</th><th>Chung</th><th>Jaccard</th><th>Adamic–Adar</th></tr></thead>
                <tbody>{candidates.map((c) => (
                  <tr key={c.node}><td>{data.labels[c.node]}</td><td>{c.common}</td><td>{c.jaccard.toFixed(2)}</td><td>{c.adamicAdar.toFixed(2)}</td></tr>
                ))}</tbody>
              </table>
            ))}

            <h2>Độ đo trung tâm</h2>
            <select value={measure} onChange={(e) => setMeasure(e.target.value)}>
              {Object.keys(data.centrality).map((name) => <option key={name}>{name}</option>)}
            </select>
            <ol>{ranking.map(([v, x]) => <li key={v}>{data.labels[v]}: {x.toFixed(4)}</li>)}</ol>
          </>
        )}
      </aside>
      <main>
        {data?.temporal && (
          <div className="time">
            <label>Lát thời gian
              <input type="range" min={-1} max={data.temporal.slices.length - 1} value={slice} onChange={(e) => { setSlice(+e.target.value); setPath(null); }} />
            </label>
            <b>{view?.current ? `${view.current.start}${view.current.end > view.current.start ? `–${view.current.end}` : ""} · Q = ${view.current.modularity.toFixed(3)}` : "Toàn bộ mạng"}</b>
            {view?.current && (
              <span>
                {data.temporal.events
                  .filter((e) => e.start === view.current!.start)
                  .map((e, i) => (
                    <span key={i} className="event">
                      {EVENT_NAMES[e.kind]} {e.sources.map((c) => <i key={c} style={{ background: color(c) }} />)}
                      {e.sources.length > 0 && e.targets.length > 0 && "→"}
                      {e.targets.map((c) => <i key={c} style={{ background: color(c) }} />)}
                    </span>
                  ))}
              </span>
            )}
          </div>
        )}
        {view && data && <GraphView nodes={view.nodes} edges={view.edges} directed={data.directed} layoutKey={`${data.id}:${slice}`} />}
      </main>
    </div>
  );
}
