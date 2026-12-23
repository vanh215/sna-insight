import cytoscape from "cytoscape";
import { useEffect, useRef } from "react";

export type ViewNode = { id: number; label: string; color: string; cut: boolean; highlight: boolean };
export type ViewEdge = { source: number; target: number; bridge: boolean; highlight: boolean };

type Props = { nodes: ViewNode[]; edges: ViewEdge[]; directed: boolean; layoutKey: string };

export function GraphView({ nodes, edges, directed, layoutKey }: Props) {
  const box = useRef<HTMLDivElement>(null);
  const cy = useRef<cytoscape.Core | null>(null);
  const laidOut = useRef("");

  useEffect(() => {
    cy.current = cytoscape({
      container: box.current,
      style: [
        { selector: "node", style: { "background-color": "data(color)", width: 16, height: 16, label: "data(label)", "font-size": 8, "min-zoomed-font-size": 7 } },
        { selector: "node.cut", style: { shape: "diamond", "border-width": 3, "border-color": "#111" } },
        { selector: "node.hl", style: { width: 26, height: 26, "border-width": 4, "border-color": "#e11d48" } },
        { selector: "edge", style: { width: 1, "line-color": "#c4c9d4" } },
        { selector: "edge.arrow", style: { "curve-style": "bezier", "target-arrow-shape": "triangle", "target-arrow-color": "#c4c9d4" } },
        { selector: "edge.bridge", style: { width: 3, "line-color": "#111", "line-style": "dashed" } },
        { selector: "edge.hl", style: { width: 5, "line-color": "#e11d48" } },
      ],
    });
    return () => {
      cy.current?.destroy();
      cy.current = null;
      laidOut.current = "";
    };
  }, []);

  useEffect(() => {
    const graph = cy.current!;
    graph.batch(() => {
      graph.elements().remove();
      graph.add(
        nodes.map((n) => ({
          group: "nodes" as const,
          data: { id: `n${n.id}`, label: n.label, color: n.color },
          classes: [n.cut && "cut", n.highlight && "hl"].filter(Boolean).join(" "),
        })),
      );
      graph.add(
        edges.map((e, i) => ({
          group: "edges" as const,
          data: { id: `e${i}`, source: `n${e.source}`, target: `n${e.target}` },
          classes: [directed && "arrow", e.bridge && "bridge", e.highlight && "hl"].filter(Boolean).join(" "),
        })),
      );
    });
  }, [nodes, edges, directed]);

  // Chỉ xếp lại khi đổi đồ thị hoặc lát thời gian; đổi màu thì giữ nguyên vị trí.
  const positions = useRef(new Map<string, cytoscape.Position>());
  useEffect(() => {
    const graph = cy.current!;
    if (laidOut.current !== layoutKey) {
      laidOut.current = layoutKey;
      graph.layout({ name: "cose", animate: false, randomize: true, padding: 20 }).run();
      positions.current = new Map(graph.nodes().map((n) => [n.id(), { ...n.position() }]));
    } else {
      graph.nodes().forEach((n) => {
        const p = positions.current.get(n.id());
        if (p) n.position({ ...p });
      });
      graph.fit(undefined, 20);
    }
  }, [nodes, edges, layoutKey]);

  return <div ref={box} className="graph" />;
}
