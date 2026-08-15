import { Gap, KnowledgeGraph } from "../types/graph";
import { entityLabel } from "../lib/time";

interface HealingQueueProps {
  graph: KnowledgeGraph;
  onFocus: (entityId: string) => void;
  onDismiss: (gapId: string) => Promise<void>;
  onApproveDetection: (mentionId: string) => Promise<void>;
}

const KIND_LABEL: Record<Gap["kind"], string> = {
  missing_spatial_mention: "Needs a region (bbox / mask)",
  unverified_fact: "Unverified fact",
  duplicate_entity: "Possible duplicate",
  dangling_uri: "Missing file bytes",
  open_interval: "Open time interval",
};

export function HealingQueue({
  graph,
  onFocus,
  onDismiss,
  onApproveDetection,
}: HealingQueueProps) {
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
        <p>
          {gaps.length} incomplete {gaps.length === 1 ? "item" : "items"} — automatic labels do not
          count as healed until you approve them.
        </p>
      </header>
      <ul className="entity-facts">
        {gaps.map((gap) => {
          const subject = graph.entities.find((entity) => entity.id === gap.subject_id);
          const name = subject ? entityLabel(subject, graph) : gap.subject_id;
          const label =
            gap.status === "proposed"
              ? (gap.detail ?? "Automatic label needs approval")
              : KIND_LABEL[gap.kind];
          return (
            <li key={gap.id}>
              <button type="button" className="gap-link" onClick={() => onFocus(gap.subject_id)}>
                {name}
              </button>
              <span className="entity-empty"> {label}</span>{" "}
              {gap.status === "proposed" && gap.resolved_by ? (
                <button
                  type="button"
                  className="gap-link"
                  onClick={() => onApproveDetection(gap.resolved_by!)}
                >
                  Approve
                </button>
              ) : null}{" "}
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
