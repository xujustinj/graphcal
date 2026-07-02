export type EntityType =
  | "self"
  | "person"
  | "place"
  | "event"
  | "organization"
  | "thing";

export interface Entity {
  id: string;
  entity_type: EntityType;
  name: string;
  time_start?: string | null;
  time_end?: string | null;
  notes?: string | null;
}

export interface Fact {
  id: string;
  subject_id: string;
  predicate: string;
  object_id: string;
  time?: string | null;
  time_start?: string | null;
  time_end?: string | null;
  source_message?: string | null;
}

export interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
  created_at: string;
}

export interface KnowledgeGraph {
  entities: Entity[];
  facts: Fact[];
  messages: ChatMessage[];
}

export interface AddEntityOp {
  op: "add_entity";
  entity: Entity;
}

export interface AddFactOp {
  op: "add_fact";
  fact: Fact;
}

export interface UpdateEntityOp {
  op: "update_entity";
  entity_id: string;
  name?: string | null;
  time_start?: string | null;
  time_end?: string | null;
  notes?: string | null;
}

export type DiffOperation = AddEntityOp | AddFactOp | UpdateEntityOp;

export interface GraphDiff {
  summary: string;
  operations: DiffOperation[];
}

export interface ChatResponse {
  message_id: string;
  diff: GraphDiff;
}
