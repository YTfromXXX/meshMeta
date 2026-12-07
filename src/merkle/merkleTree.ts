import { createHash } from "node:crypto";
import type { MerkleProof, MerkleProofStep, MeshMetaLeaf } from "../types/meshmeta.js";

function stableJson(value: unknown): string {
  if (value === null || typeof value !== "object") return JSON.stringify(value) ?? "null";
  if (Array.isArray(value)) return `[${value.map(stableJson).join(",")}]`;
  const object = value as Record<string, unknown>;
  return `{${Object.keys(object).sort().map((key) => `${JSON.stringify(key)}:${stableJson(object[key])}`).join(",")}}`;
}

export function sha256(value: string): string {
  return createHash("sha256").update(value).digest("hex");
}

export function hashLeaf(leaf: MeshMetaLeaf): string {
  return sha256(`leaf:${stableJson(leaf)}`);
}

function hashPair(left: string, right: string): string {
  return sha256(`node:${left}${right}`);
}

export class MerkleTree {
  private readonly levels: string[][];

  constructor(leaves: MeshMetaLeaf[]) {
    const bottom = leaves.map(hashLeaf);
    this.levels = [bottom.length ? bottom : [sha256("meshmeta:empty")]];
    while (this.levels[this.levels.length - 1]!.length > 1) {
      const current = this.levels[this.levels.length - 1]!;
      const next: string[] = [];
      for (let i = 0; i < current.length; i += 2) {
        next.push(hashPair(current[i]!, current[i + 1] ?? current[i]!));
      }
      this.levels.push(next);
    }
  }

  get root(): string {
    return this.levels[this.levels.length - 1]![0]!;
  }

  get leafCount(): number {
    return this.levels[0]!.length;
  }

  proof(leafIndex: number): MerkleProof {
    if (!Number.isInteger(leafIndex) || leafIndex < 0 || leafIndex >= this.leafCount) {
      throw new RangeError(`Leaf index ${leafIndex} is out of range`);
    }
    const siblings: MerkleProofStep[] = [];
    let index = leafIndex;
    for (let level = 0; level < this.levels.length - 1; level += 1) {
      const nodes = this.levels[level]!;
      const siblingIndex = index ^ 1;
      siblings.push({
        hash: nodes[siblingIndex] ?? nodes[index]!,
        position: index % 2 === 0 ? "right" : "left"
      });
      index = Math.floor(index / 2);
    }
    return { leafIndex, siblings };
  }

  static verify(leaf: MeshMetaLeaf, proof: MerkleProof, expectedRoot: string): boolean {
    if (!Number.isInteger(proof.leafIndex) || proof.leafIndex < 0) return false;
    let hash = hashLeaf(leaf);
    for (const sibling of proof.siblings) {
      hash = sibling.position === "left" ? hashPair(sibling.hash, hash) : hashPair(hash, sibling.hash);
    }
    return hash === expectedRoot;
  }
}
