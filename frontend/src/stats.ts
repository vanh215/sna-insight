// Thống kê cho phần phân bố và so sánh thứ hạng (yêu cầu F2).

export type Histogram = { min: number; max: number; counts: number[] };

export function histogram(values: number[], bins: number): Histogram {
  const counts = new Array<number>(bins).fill(0);
  if (values.length === 0) return { min: 0, max: 0, counts };
  const min = values.reduce((a, b) => Math.min(a, b));
  const max = values.reduce((a, b) => Math.max(a, b));
  const width = (max - min) / bins;
  for (const v of values) {
    counts[width === 0 ? 0 : Math.min(bins - 1, Math.floor((v - min) / width))] += 1;
  }
  return { min, max, counts };
}

// Thứ hạng từ 1 (giá trị lớn nhất); hai giá trị bằng nhau nhận cùng thứ hạng tốt nhất.
export function ranks(values: number[]): number[] {
  const order = values.map((_, i) => i).sort((a, b) => values[b] - values[a]);
  const result = new Array<number>(values.length);
  order.forEach((v, i) => {
    result[v] = i > 0 && values[v] === values[order[i - 1]] ? result[order[i - 1]] : i + 1;
  });
  return result;
}

// Thứ hạng trung bình cho các giá trị bằng nhau, dùng cho hệ số Spearman.
function averageRanks(values: number[]): number[] {
  const order = values.map((_, i) => i).sort((a, b) => values[a] - values[b]);
  const result = new Array<number>(values.length);
  for (let i = 0; i < order.length; ) {
    let j = i;
    while (j < order.length && values[order[j]] === values[order[i]]) j += 1;
    for (let k = i; k < j; k += 1) result[order[k]] = (i + j + 1) / 2;
    i = j;
  }
  return result;
}

// Tương quan Pearson giữa hai dãy thứ hạng; null khi một dãy không đổi.
export function spearman(a: number[], b: number[]): number | null {
  const x = averageRanks(a);
  const y = averageRanks(b);
  const mean = (a.length + 1) / 2;
  let xy = 0;
  let xx = 0;
  let yy = 0;
  for (let i = 0; i < a.length; i += 1) {
    xy += (x[i] - mean) * (y[i] - mean);
    xx += (x[i] - mean) ** 2;
    yy += (y[i] - mean) ** 2;
  }
  return xx === 0 || yy === 0 ? null : xy / Math.sqrt(xx * yy);
}
