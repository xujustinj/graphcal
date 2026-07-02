import { GraphDiff } from "../types/graph";

interface DiffProposalProps {
  diff: GraphDiff | null;
  applying: boolean;
  onApply: () => Promise<void>;
  onDismiss: () => void;
}

function renderOperation(operation: GraphDiff["operations"][number], index: number) {
  if (operation.op === "add_entity") {
    return (
      <li key={index}>
        Add {operation.entity.entity_type} <strong>{operation.entity.name}</strong>
        {operation.entity.time_start ? ` from ${operation.entity.time_start}` : ""}
        {operation.entity.time_end ? ` to ${operation.entity.time_end}` : ""}
      </li>
    );
  }
  if (operation.op === "add_fact") {
    return (
      <li key={index}>
        Add fact <strong>{operation.fact.predicate}</strong> ({operation.fact.subject_id} →{" "}
        {operation.fact.object_id})
        {operation.fact.time ? ` at ${operation.fact.time}` : ""}
      </li>
    );
  }
  return (
    <li key={index}>
      Update entity <strong>{operation.entity_id}</strong>
    </li>
  );
}

export function DiffProposal({ diff, applying, onApply, onDismiss }: DiffProposalProps) {
  if (!diff) {
    return null;
  }

  return (
    <section className="diff-panel">
      <header>
        <h2>Proposed graph diff</h2>
        <p>{diff.summary}</p>
      </header>

      {diff.operations.length > 0 ? (
        <ul>{diff.operations.map(renderOperation)}</ul>
      ) : (
        <p className="diff-empty">No graph changes proposed.</p>
      )}

      <div className="diff-actions">
        <button type="button" onClick={onDismiss} disabled={applying}>
          Dismiss
        </button>
        <button
          type="button"
          className="primary"
          onClick={onApply}
          disabled={applying || diff.operations.length === 0}
        >
          {applying ? "Applying..." : "Apply to graph"}
        </button>
      </div>
    </section>
  );
}
