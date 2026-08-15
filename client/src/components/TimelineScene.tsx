import { useMemo } from "react";
import { Canvas } from "@react-three/fiber";
import { Line, OrbitControls, Text } from "@react-three/drei";
import * as THREE from "three";

import { Entity, KnowledgeGraph } from "../types/graph";
import {
  ENTITY_COLORS,
  daysFromNow,
  entityOrbitPosition,
  entityTimeSpan,
} from "../lib/time";

interface TimelineSceneProps {
  graph: KnowledgeGraph;
  focusedEntityId: string | null;
  onSelectEntity: (entityId: string) => void;
}

const TIME_SCALE = 0.08;
const ORBIT_RADIUS = 4;

function EntityLine({
  entity,
  graph,
  focusedEntityId,
  onSelectEntity,
}: {
  entity: Entity;
  graph: KnowledgeGraph;
  focusedEntityId: string | null;
  onSelectEntity: (entityId: string) => void;
}) {
  const facts = graph.facts.filter(
    (fact) => fact.subject_id === entity.id || fact.object_id === entity.id,
  );
  const [startDays, endDays] = entityTimeSpan(entity, facts);
  const isSelf = entity.entity_type === "self";
  const [x, z] = isSelf ? [0, 0] : entityOrbitPosition(entity.id, ORBIT_RADIUS);
  const yStart = startDays * TIME_SCALE;
  const yEnd = endDays * TIME_SCALE;
  const color = ENTITY_COLORS[entity.entity_type] ?? "#e2e8f0";
  const hasOpenGap = (graph.gaps ?? []).some(
    (gap) =>
      gap.subject_id === entity.id && (gap.status === "open" || gap.status === "proposed"),
  );
  const dimmed =
    (focusedEntityId !== null && focusedEntityId !== entity.id && !isSelf) || hasOpenGap;
  const opacity = dimmed ? 0.25 : 1;

  const points = useMemo(
    () => [new THREE.Vector3(x, yStart, z), new THREE.Vector3(x, yEnd, z)],
    [x, yStart, yEnd, z],
  );

  return (
    <group>
      <Line
        points={points}
        color={color}
        lineWidth={isSelf ? 4 : 2}
        transparent
        opacity={opacity}
        onClick={(event) => {
          event.stopPropagation();
          onSelectEntity(entity.id);
        }}
      />
      <mesh
        position={[x, (yStart + yEnd) / 2, z]}
        onClick={(event) => {
          event.stopPropagation();
          onSelectEntity(entity.id);
        }}
      >
        <sphereGeometry args={[isSelf ? 0.18 : 0.12, 16, 16]} />
        <meshStandardMaterial color={color} transparent opacity={opacity} emissive={color} emissiveIntensity={isSelf ? 0.35 : 0.15} />
      </mesh>
      <Text
        position={[x + 0.2, yEnd + 0.35, z]}
        fontSize={0.22}
        color={color}
        anchorX="left"
        anchorY="middle"
        fillOpacity={opacity}
      >
        {isSelf ? "You" : entity.name}
      </Text>
    </group>
  );
}

function FactLinks({
  graph,
  focusedEntityId,
}: {
  graph: KnowledgeGraph;
  focusedEntityId: string | null;
}) {
  if (!focusedEntityId) {
    return null;
  }

  const focused = graph.entities.find((entity) => entity.id === focusedEntityId);
  if (!focused) {
    return null;
  }

  const relatedFacts = graph.facts.filter(
    (fact) => fact.subject_id === focusedEntityId || fact.object_id === focusedEntityId,
  );

  return (
    <>
      {relatedFacts.map((fact) => {
        const otherId = fact.subject_id === focusedEntityId ? fact.object_id : fact.subject_id;
        const other = graph.entities.find((entity) => entity.id === otherId);
        if (!other) {
          return null;
        }

        const [fx, fz] =
          focused.entity_type === "self" ? [0, 0] : entityOrbitPosition(focused.id, ORBIT_RADIUS);
        const [ox, oz] =
          other.entity_type === "self" ? [0, 0] : entityOrbitPosition(other.id, ORBIT_RADIUS);
        const factTime = daysFromNow(fact.time ?? fact.time_start ?? fact.time_end) * TIME_SCALE;

        return (
          <Line
            key={fact.id}
            points={[
              new THREE.Vector3(fx, factTime, fz),
              new THREE.Vector3(ox, factTime, oz),
            ]}
            color="#94a3b8"
            lineWidth={1}
            dashed
            dashSize={0.2}
            gapSize={0.12}
          />
        );
      })}
    </>
  );
}

function NowMarker() {
  return (
    <mesh rotation={[Math.PI / 2, 0, 0]} position={[0, 0, 0]}>
      <ringGeometry args={[ORBIT_RADIUS + 0.5, ORBIT_RADIUS + 0.55, 64]} />
      <meshBasicMaterial color="#64748b" transparent opacity={0.35} side={THREE.DoubleSide} />
    </mesh>
  );
}

export function TimelineScene({ graph, focusedEntityId, onSelectEntity }: TimelineSceneProps) {
  return (
    <div className="timeline-scene">
      <Canvas camera={{ position: [7, 4, 7], fov: 50 }}>
        <color attach="background" args={["#020617"]} />
        <ambientLight intensity={0.55} />
        <directionalLight position={[4, 8, 2]} intensity={1.1} />
        <gridHelper args={[20, 20, "#1e293b", "#0f172a"]} position={[0, -2.4, 0]} />
        <NowMarker />
        {graph.entities
          .filter((entity) => entity.entity_type !== "channel")
          .map((entity) => (
          <EntityLine
            key={entity.id}
            entity={entity}
            graph={graph}
            focusedEntityId={focusedEntityId}
            onSelectEntity={onSelectEntity}
          />
        ))}
        <FactLinks graph={graph} focusedEntityId={focusedEntityId} />
        <OrbitControls makeDefault maxPolarAngle={Math.PI * 0.49} minDistance={3} maxDistance={24} />
      </Canvas>
      <div className="timeline-legend">
        <span>Vertical axis = time</span>
        <span>You are at the center</span>
        <span>Future ↑ · Past ↓</span>
      </div>
    </div>
  );
}
