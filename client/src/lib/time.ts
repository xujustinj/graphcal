import { Entity, Fact, KnowledgeGraph } from "../types/graph";

const DAY_MS = 86_400_000;

export function parseTime(value?: string | null): number | null {
  if (!value) {
    return null;
  }
  const parsed = Date.parse(value.length === 4 ? `${value}-06-15` : value);
  return Number.isNaN(parsed) ? null : parsed;
}

export function daysFromNow(value?: string | null): number {
  const parsed = parseTime(value);
  if (parsed === null) {
    return 0;
  }
  return (parsed - Date.now()) / DAY_MS;
}

export function entityOrbitPosition(entityId: string, radius: number): [number, number] {
  let hash = 0;
  for (let index = 0; index < entityId.length; index += 1) {
    hash = (hash * 31 + entityId.charCodeAt(index)) >>> 0;
  }
  const angle = (hash % 360) * (Math.PI / 180);
  return [Math.cos(angle) * radius, Math.sin(angle) * radius];
}

export function entityTimeSpan(entity: Entity, facts: Fact[]): [number, number] {
  const times = [
    parseTime(entity.time_start),
    parseTime(entity.time_end),
    ...facts.flatMap((fact) => [
      parseTime(fact.time),
      parseTime(fact.time_start),
      parseTime(fact.time_end),
    ]),
  ].filter((value): value is number => value !== null);

  if (times.length === 0) {
    return [-30, 0];
  }

  const start = Math.min(...times);
  const end = Math.max(...times, Date.now());
  return [daysFromNow(new Date(start).toISOString()), daysFromNow(new Date(end).toISOString())];
}

export function entityLabel(entity: Entity, graph: KnowledgeGraph): string {
  if (entity.entity_type === "self") {
    return "You";
  }
  return entity.name;
}

export function factLabel(fact: Fact, graph: KnowledgeGraph): string {
  const subject = graph.entities.find((entity) => entity.id === fact.subject_id);
  const object = graph.entities.find((entity) => entity.id === fact.object_id);
  const subjectName = subject ? entityLabel(subject, graph) : fact.subject_id;
  const objectName = object ? entityLabel(object, graph) : fact.object_id;
  const time =
    fact.time ?? fact.time_start ?? fact.time_end
      ? ` (${fact.time ?? fact.time_start ?? fact.time_end})`
      : "";
  const rating =
    fact.attributes && typeof fact.attributes.rating === "number"
      ? ` [${fact.attributes.rating}]`
      : "";
  const trust = fact.trust === "automatic" ? " [auto]" : "";
  return `${subjectName} ${fact.predicate.replaceAll("_", " ")} ${objectName}${time}${rating}${trust}`;
}

export function mentionLabel(mention: KnowledgeGraph["mentions"][number], graph: KnowledgeGraph): string {
  const artifact = graph.entities.find((entity) => entity.id === mention.artifact_id);
  const entity = graph.entities.find((item) => item.id === mention.entity_id);
  const artifactName = artifact ? entityLabel(artifact, graph) : mention.artifact_id;
  const entityName = entity ? entityLabel(entity, graph) : mention.entity_id;
  return `${entityName} · ${mention.locator.kind} in ${artifactName}${mention.trust === "automatic" ? " [auto]" : ""}`;
}

export const ENTITY_COLORS: Record<string, string> = {
  self: "#f97316",
  person: "#38bdf8",
  place: "#34d399",
  event: "#f472b6",
  organization: "#a78bfa",
  thing: "#fbbf24",
  artifact: "#94a3b8",
  channel: "#64748b",
};
