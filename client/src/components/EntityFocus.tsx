import { KnowledgeGraph } from "../types/graph";
import { graphfsViewPaths } from "../lib/graphfs";
import { entityLabel, factLabel, mentionLabel } from "../lib/time";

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
  const mentions = (graph.mentions ?? []).filter((mention) => mention.entity_id === entityId);
  const mentionsInArtifact = (graph.mentions ?? []).filter(
    (mention) => mention.artifact_id === entityId,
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

      {entity.uri ? <p className="entity-range">{entity.uri}</p> : null}

      {entity.entity_type === "artifact" ? (
        <>
          <h3>GraphFS views</h3>
          <ul className="entity-facts">
            {graphfsViewPaths(graph, entity).map((path) => (
              <li key={path}>
                <code>{path}</code>
              </li>
            ))}
          </ul>
        </>
      ) : null}

      {(entity.time_start || entity.time_end) && (
        <p className="entity-range">
          Timeline: {entity.time_start ?? "?"} → {entity.time_end ?? "present"}
        </p>
      )}

      {entity.notes ? <p className="entity-notes">{entity.notes}</p> : null}

      {(graph.gaps ?? []).some(
        (gap) => gap.subject_id === entityId && (gap.status === "open" || gap.status === "proposed"),
      ) ? (
        <>
          <h3>Gaps</h3>
          <ul className="entity-facts">
            {(graph.gaps ?? [])
              .filter(
                (gap) =>
                  gap.subject_id === entityId &&
                  (gap.status === "open" || gap.status === "proposed"),
              )
              .map((gap) => (
                <li key={gap.id}>{gap.detail ?? gap.kind}</li>
              ))}
          </ul>
        </>
      ) : null}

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

      <h3>Mentions</h3>
      {mentions.length === 0 ? (
        <p className="entity-empty">No mentions yet.</p>
      ) : (
        <ul className="entity-facts">
          {mentions.map((mention) => (
            <li key={mention.id}>{mentionLabel(mention, graph)}</li>
          ))}
        </ul>
      )}

      {entity.entity_type === "artifact" ? (
        <>
          <h3>Appearing here</h3>
          {mentionsInArtifact.length === 0 ? (
            <p className="entity-empty">No entities located in this artifact.</p>
          ) : (
            <ul className="entity-facts">
              {mentionsInArtifact.map((mention) => (
                <li key={mention.id}>{mentionLabel(mention, graph)}</li>
              ))}
            </ul>
          )}
        </>
      ) : null}
    </section>
  );
}
