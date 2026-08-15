import { Gap, KnowledgeGraph } from "../types/graph";
import { entityLabel } from "../lib/time";

interface HealingQueueProps {
  graph: KnowledgeGraph;
  onFocus: (entityId: string) => void;
  onDismiss: (gapId: string) => Promise<void>;
}

const KIND_LABEL: Record<Gap["kind"], string> = {
  missing_spatial_mention: "Needs a region (bbox / mask)",
  unverified_fact: "Unverified fact",
  duplicate_entity: "Possible duplicate",
  dangling_uri: "Missing file bytes",
  open_interval: "Open time interval",
};

export function HealingQueue({ graph, onFocus, onDismiss }: HealingQueueProps) {
  const gaps = (graph.gaps ?? []).filter(
    (gap) => gap.status === "open" || gap.status === "proposed",
  );

  if (gaps.length === 0) {
    return null;
  }

  return (
    <section className="diff-panel">
      <header>
        <h2>Open gaps</h2>
        <p>{gaps.length} incomplete {gaps.length === 1 ? "item" : "items"} — rot stays visible until healed or dismissed.</p>
      </header>
      <ul className="entity-facts">
        {gaps.map((gap) => {
          const subject = graph.entities.find((entity) => entity.id === gap.subject_id);
          const name = subject ? entityLabel(subject, graph) : gap.subject_id;
          return (
            <li key={gap.id}>
              <button type="button" className="gap-link" onClick={() => onFocus(gap.subject_id)}>
                {name}
              </button>
              <span className="entity-empty"> {KIND_LABEL[gap.kind]}</span>{" "}
              <button type="button" className="gap-dismiss" onClick={() => onDismiss(gap.id)}>
                Dismiss
              </button>
            </li>
          );
        })}
      </ul>
    </section>
  );
}
