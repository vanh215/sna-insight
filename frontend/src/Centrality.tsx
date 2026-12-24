import { useMemo, useState } from "react";
import { histogram, ranks, spearman } from "./stats";

const BINS = 20;
const MEASURES: Record<string, { name: string; short: string; meaning: string }> = {
  degree: { name: "Bậc", short: "Bậc", meaning: "Tỷ lệ số đỉnh kề: deg(v) / (n − 1)." },
  pagerank: { name: "PageRank", short: "PR", meaning: "Xác suất dừng của bước đi ngẫu nhiên có dịch chuyển (α = 0,85)." },
  closeness: { name: "Độ gần", short: "Gần", meaning: "Nghịch đảo khoảng cách trung bình tới các đỉnh khác." },
  betweenness: { name: "Độ trung gian", short: "Trung gian", meaning: "Tỷ lệ đường đi ngắn nhất đi qua đỉnh (thuật toán Brandes)." },
};
const info = (key: string) => MEASURES[key] ?? { name: key, short: key, meaning: "" };

export function Centrality({ values, labels }: { values: Record<string, number[]>; labels: string[] }) {
  const names = Object.keys(values);
  const [chosen, setChosen] = useState("pagerank");
  const measure = chosen in values ? chosen : names[0];

  const ranking = useMemo(() => Object.fromEntries(names.map((name) => [name, ranks(values[name])])), [values]);
  const top = useMemo(
    () => (values[measure] ?? []).map((x, v) => [v, x] as const).sort((a, b) => b[1] - a[1]).slice(0, 8),
    [values, measure],
  );
  const bars = useMemo(() => histogram(values[measure] ?? [], BINS), [values, measure]);
  const correlation = useMemo(
    () => names.map((name) => spearman(values[measure], values[name])),
    [values, measure],
  );
  const tallest = Math.max(1, ...bars.counts);

  return (
    <section>
      <h2>Độ đo trung tâm</h2>
      <select value={measure} onChange={(e) => setChosen(e.target.value)}>
        {names.map((name) => <option key={name} value={name}>{info(name).name}</option>)}
      </select>
      <p className="note">{info(measure).meaning}</p>
      {names.length < 4 && <p className="note">Đồ thị lớn hoặc có hướng: một số chỉ số không được tính.</p>}
      <ol>{top.map(([v, x]) => <li key={v}>{labels[v]}: {x.toFixed(4)}</li>)}</ol>

      <h2>Phân bố</h2>
      <svg className="histogram" viewBox={`0 0 ${BINS * 10} 70`} preserveAspectRatio="none" role="img"
        aria-label={`Phân bố ${info(measure).name}`}>
        {bars.counts.map((count, i) => {
          const height = count === 0 ? 0 : Math.max(1, (count / tallest) * 68);
          const from = bars.min + ((bars.max - bars.min) * i) / BINS;
          return (
            <rect key={i} x={i * 10 + 0.5} width={9} y={70 - height} height={height}>
              <title>{`Từ ${from.toFixed(4)}: ${count} đỉnh`}</title>
            </rect>
          );
        })}
      </svg>
      <div className="axis"><span>{bars.min.toFixed(4)}</span><span>cao nhất {tallest} đỉnh</span><span>{bars.max.toFixed(4)}</span></div>

      <h2>So sánh thứ hạng</h2>
      <table className="ranks">
        <thead><tr><th>Đỉnh</th>{names.map((name) => <th key={name}>{info(name).short}</th>)}</tr></thead>
        <tbody>
          {top.map(([v]) => (
            <tr key={v}><td>{labels[v]}</td>{names.map((name) => <td key={name}>{ranking[name][v]}</td>)}</tr>
          ))}
        </tbody>
        <tfoot>
          <tr><th>ρ</th>{correlation.map((rho, i) => <td key={names[i]}>{rho === null ? "—" : rho.toFixed(2)}</td>)}</tr>
        </tfoot>
      </table>
      <p className="note">Số trong bảng là thứ hạng (1 là cao nhất). ρ là tương quan hạng Spearman với {info(measure).name}.</p>
    </section>
  );
}
