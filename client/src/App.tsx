import { useCallback, useEffect, useState } from "react";

import { applyDiff, fetchGraph, sendMessage } from "./api/client";
import { ChatPanel } from "./components/ChatPanel";
import { DiffProposal } from "./components/DiffProposal";
import { EntityFocus } from "./components/EntityFocus";
import { HealingQueue } from "./components/HealingQueue";
import { TimelineScene } from "./components/TimelineScene";
import type { GraphDiff, KnowledgeGraph } from "./types/graph";

import "./App.css";

export default function App() {
  const [graph, setGraph] = useState<KnowledgeGraph | null>(null);
  const [pendingDiff, setPendingDiff] = useState<GraphDiff | null>(null);
  const [focusedEntityId, setFocusedEntityId] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [pending, setPending] = useState(false);
  const [applying, setApplying] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const refresh = useCallback(async () => {
    const nextGraph = await fetchGraph();
    setGraph(nextGraph);
  }, []);

  useEffect(() => {
    refresh()
      .catch((caught) => setError(String(caught)))
      .finally(() => setLoading(false));
  }, [refresh]);

  async function handleSend(message: string) {
    setPending(true);
    setError(null);
    try {
      const response = await sendMessage(message);
      setPendingDiff(response.diff);
      await refresh();
    } catch (caught) {
      setError(String(caught));
    } finally {
      setPending(false);
    }
  }

  async function handleApplyDiff() {
    if (!pendingDiff) {
      return;
    }
    setApplying(true);
    setError(null);
    try {
      const updated = await applyDiff(pendingDiff);
      setGraph(updated);
      setPendingDiff(null);
    } catch (caught) {
      setError(String(caught));
    } finally {
      setApplying(false);
    }
  }

  async function handleApproveDetection(mentionId: string) {
    setError(null);
    try {
      const updated = await applyDiff({
        summary: "Approve automatic detection",
        trust: "approved",
        operations: [{ op: "set_trust", target: "mention", target_id: mentionId, trust: "approved" }],
      });
      setGraph(updated);
    } catch (caught) {
      setError(String(caught));
    }
  }

  async function handleDismissGap(gapId: string) {
    setError(null);
    try {
      const updated = await applyDiff({
        summary: "Dismiss gap",
        operations: [{ op: "update_gap", gap_id: gapId, status: "dismissed" }],
      });
      setGraph(updated);
    } catch (caught) {
      setError(String(caught));
    }
  }

  if (loading || !graph) {
    return <div className="app-shell loading">Loading GraphCal...</div>;
  }

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <ChatPanel
          messages={graph.messages.filter(
            (message) => !message.channel_id || message.channel_id === "channel_web_chat",
          )}
          pending={pending}
          onSend={handleSend}
        />
        <DiffProposal
          diff={pendingDiff}
          applying={applying}
          onApply={handleApplyDiff}
          onDismiss={() => setPendingDiff(null)}
        />
        <HealingQueue
          graph={graph}
          onFocus={setFocusedEntityId}
          onDismiss={handleDismissGap}
          onApproveDetection={handleApproveDetection}
        />
        {error ? <div className="error-banner">{error}</div> : null}
      </aside>

      <main className="main-stage">
        <TimelineScene
          graph={graph}
          focusedEntityId={focusedEntityId}
          onSelectEntity={setFocusedEntityId}
        />
        <EntityFocus
          graph={graph}
          entityId={focusedEntityId}
          onClose={() => setFocusedEntityId(null)}
        />
      </main>
    </div>
  );
}
