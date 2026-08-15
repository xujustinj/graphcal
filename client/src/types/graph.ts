export type EntityType =
  | "self"
  | "person"
  | "place"
  | "event"
  | "organization"
  | "thing"
  | "artifact"
  | "channel";

export type ClientKind = "natural_language" | "structured";
export type Trust = "explicit" | "approved" | "automatic";

export interface Provenance {
  channel_id: string;
  client_kind: ClientKind;
  source_ref?: string | null;
  ingested_at?: string | null;
}

export interface Channel {
  id: string;
  name: string;
  kind: string;
  client_kind: ClientKind;
  review_mode: "propose" | "auto_apply";
  config?: Record<string, unknown>;
}

export type Locator =
  | { kind: "artifact" }
  | { kind: "bbox"; x: number; y: number; width: number; height: number }
  | { kind: "polygon"; points: [number, number][] }
  | { kind: "mask"; uri?: string | null; artifact_id?: string | null; format?: string }
  | { kind: "text_span"; start: number; end: number; page?: number | null }
  | { kind: "time_range"; start_seconds: number; end_seconds?: number | null }
  | {
      kind: "spatiotemporal";
      start_seconds: number;
      end_seconds?: number | null;
      spatial:
        | { kind: "bbox"; x: number; y: number; width: number; height: number }
        | { kind: "polygon"; points: [number, number][] }
        | { kind: "mask"; uri?: string | null; artifact_id?: string | null; format?: string };
    };

export interface Entity {
  id: string;
  entity_type: EntityType;
  name: string;
  time_start?: string | null;
  time_end?: string | null;
  notes?: string | null;
  uri?: string | null;
  media_type?: string | null;
  content_hash?: string | null;
  trust?: Trust | null;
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
  attributes?: Record<string, unknown> | null;
  provenance?: Provenance | null;
  trust?: Trust | null;
}

export interface Mention {
  id: string;
  entity_id: string;
  artifact_id: string;
  locator: Locator;
  time?: string | null;
  confidence?: number | null;
  provenance?: Provenance | null;
  trust?: Trust | null;
}

export type GapKind =
  | "missing_spatial_mention"
  | "unverified_fact"
  | "duplicate_entity"
  | "dangling_uri"
  | "open_interval";

export type GapStatus = "open" | "proposed" | "snoozed" | "resolved" | "dismissed";

export interface Gap {
  id: string;
  kind: GapKind;
  subject_id: string;
  status: GapStatus;
  detail?: string | null;
  attempts?: number;
  snooze_until?: string | null;
  resolved_by?: string | null;
  provenance?: Provenance | null;
}

export interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
  created_at: string;
  channel_id?: string;
}

export interface KnowledgeGraph {
  entities: Entity[];
  facts: Fact[];
  mentions: Mention[];
  gaps: Gap[];
  channels: Channel[];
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

export interface AddMentionOp {
  op: "add_mention";
  mention: Mention;
}

export interface AddChannelOp {
  op: "add_channel";
  channel: Channel;
}

export interface UpdateGapOp {
  op: "update_gap";
  gap_id: string;
  status?: string | null;
  detail?: string | null;
  snooze_until?: string | null;
  attempts?: number | null;
}

export interface UpdateEntityOp {
  op: "update_entity";
  entity_id: string;
  name?: string | null;
  time_start?: string | null;
  time_end?: string | null;
  notes?: string | null;
  uri?: string | null;
  media_type?: string | null;
  content_hash?: string | null;
}

export interface SetTrustOp {
  op: "set_trust";
  target: "entity" | "fact" | "mention";
  target_id: string;
  trust: Trust;
}

export type DiffOperation =
  | AddEntityOp
  | AddFactOp
  | AddMentionOp
  | AddChannelOp
  | UpdateEntityOp
  | UpdateGapOp
  | SetTrustOp;

export interface GraphDiff {
  summary: string;
  operations: DiffOperation[];
  provenance?: Provenance | null;
  trust?: Trust | null;
}

export interface ChatResponse {
  message_id: string;
  diff: GraphDiff;
}
