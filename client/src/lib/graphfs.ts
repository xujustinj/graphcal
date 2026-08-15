import { Entity, KnowledgeGraph } from "../types/graph";

export function graphfsViewPaths(graph: KnowledgeGraph, artifact: Entity): string[] {
  if (artifact.entity_type !== "artifact") {
    return [];
  }

  const hash = artifact.content_hash ?? parseGraphfsUri(artifact.uri);
  const slug = artifact.id;
  const paths = [`/blobs/${hash ?? artifact.id}`];

  const channelIds = new Set<string>();
  for (const mention of graph.mentions ?? []) {
    if (mention.artifact_id === artifact.id && mention.provenance?.channel_id) {
      channelIds.add(mention.provenance.channel_id);
    }
  }
  for (const fact of graph.facts) {
    if (
      (fact.subject_id === artifact.id || fact.object_id === artifact.id) &&
      fact.provenance?.channel_id
    ) {
      channelIds.add(fact.provenance.channel_id);
    }
  }
  for (const channelId of [...channelIds].sort()) {
    paths.push(`/channels/${channelId}/${slug}`);
  }

  const seenEntities = new Set<string>();
  for (const mention of graph.mentions ?? []) {
    if (mention.artifact_id !== artifact.id || seenEntities.has(mention.entity_id)) {
      continue;
    }
    seenEntities.add(mention.entity_id);
    paths.push(`/entities/${mention.entity_id}/${slug}`);
  }

  const date = (artifact.time_start ?? artifact.time_end ?? "").slice(0, 10);
  if (/^\d{4}-\d{2}-\d{2}$/.test(date)) {
    const [year, month, day] = date.split("-");
    paths.push(`/time/${year}/${month}/${day}/${slug}`);
  }

  return paths;
}

function parseGraphfsUri(uri?: string | null): string | undefined {
  if (!uri?.startsWith("graphfs://")) {
    return undefined;
  }
  return uri.slice("graphfs://".length).replace(/^\/+/, "") || undefined;
}
