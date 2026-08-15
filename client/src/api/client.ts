import type { ChatResponse, GraphDiff, KnowledgeGraph } from "../types/graph";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(path, {
    headers: { "Content-Type": "application/json" },
    ...init,
  });
  if (!response.ok) {
    const detail = await response.text();
    throw new Error(detail || response.statusText);
  }
  return response.json() as Promise<T>;
}

export function fetchGraph(): Promise<KnowledgeGraph> {
  return request<KnowledgeGraph>("/api/graph");
}

export function sendMessage(message: string): Promise<ChatResponse> {
  return request<ChatResponse>("/api/chat", {
    method: "POST",
    body: JSON.stringify({ message }),
  });
}

export function applyDiff(diff: GraphDiff): Promise<KnowledgeGraph> {
  return request<{ graph: KnowledgeGraph }>("/api/graph/apply", {
    method: "POST",
    body: JSON.stringify({ diff: { ...diff, trust: diff.trust ?? "approved" } }),
  }).then((payload) => payload.graph);
}
