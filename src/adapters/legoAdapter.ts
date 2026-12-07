import type { MeshMetaLeaf } from "../types/meshmeta.js";

export interface LegoBlock {
  id: string;
  type: string;
  position?: { x: number; y: number; z: number };
  color?: string;
  [key: string]: unknown;
}

export function legoBlocksToLeaves(blocks: LegoBlock[], perspective = "simulation"): MeshMetaLeaf<LegoBlock>[] {
  return blocks.map((block, index) => {
    if (!block.id || !block.type) throw new Error(`LEGO block at index ${index} needs an id and type`);
    return { id: block.id, kind: "lego-block", payload: { ...block }, perspective };
  });
}
