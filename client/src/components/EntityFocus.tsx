import { KnowledgeGraph } from "../types/graph";
import { entityLabel, factLabel } from "../lib/time";

interface EntityFocusProps {
  graph: KnowledgeGraph;
  entityId: string | null;
  onClose: () => void;
}

export function EntityFocus({ graph, entityId, onClose }: EntityFocusProps) {
  if (!entityId) {
    return (
      <section className="entity-panel">
        <h2>Focus</h2>
        <p>Select an entity in the timeline to inspect everything known about it.</p>
      </section>
    );
  }

  const entity = graph.entities.find((item) => item.id === entityId);
  if (!entity) {
    return null;
  }

  const facts = graph.facts.filter(
    (fact) => fact.subject_id === entityId || fact.object_id === entityId,
  );

  return (
    <section className="entity-panel">
      <header className="entity-panel-header">
        <div>
          <p className="entity-type">{entity.entity_type}</p>
          <h2>{entityLabel(entity, graph)}</h2>
        </div>
        <button type="button" onClick={onClose}>
          Close
        </button>
      </header>

      {(entity.time_start || entity.time_end) && (
        <p className="entity-range">
          Timeline: {entity.time_start ?? "?"} → {entity.time_end ?? "present"}
        </p>
      )}

      {entity.notes ? <p className="entity-notes">{entity.notes}</p> : null}

      <h3>Facts</h3>
      {facts.length === 0 ? (
        <p className="entity-empty">No facts yet.</p>
      ) : (
        <ul className="entity-facts">
          {facts.map((fact) => (
            <li key={fact.id}>{factLabel(fact, graph)}</li>
          ))}
        </ul>
      )}
    </section>
  );
}
