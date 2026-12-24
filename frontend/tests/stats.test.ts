import assert from "node:assert/strict";
import { test } from "node:test";
import { histogram, ranks, spearman } from "../src/stats.ts";

test("histogram counts every value, the maximum in the last bin", () => {
  assert.deepEqual(histogram([0, 0.1, 0.5, 1], 2), { min: 0, max: 1, counts: [2, 2] });
});

test("histogram of equal values puts them all in one bin", () => {
  assert.deepEqual(histogram([3, 3, 3], 4), { min: 3, max: 3, counts: [3, 0, 0, 0] });
  assert.deepEqual(histogram([], 3), { min: 0, max: 0, counts: [0, 0, 0] });
});

test("ranks start at 1 and ties share the best rank", () => {
  assert.deepEqual(ranks([0.2, 0.9, 0.2, 0.5]), [3, 1, 3, 2]);
});

test("spearman is 1 for the same order, -1 for the reverse", () => {
  assert.equal(spearman([1, 2, 3, 4], [10, 20, 30, 40]), 1);
  assert.equal(spearman([1, 2, 3, 4], [4, 3, 2, 1]), -1);
});

test("spearman uses average ranks for ties and is undefined for a constant list", () => {
  // Average ranks are [1.5, 1.5, 3] and [1, 2, 3]; their Pearson correlation is sqrt(3) / 2.
  assert.ok(Math.abs((spearman([5, 5, 7], [1, 2, 3]) as number) - Math.sqrt(3) / 2) < 1e-12);
  assert.equal(spearman([1, 1, 1], [1, 2, 3]), null);
});
