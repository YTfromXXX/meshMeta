export type AssetKind = "lego" | "ply" | "spatial" | "other";
export type LeafKind = "lego-block" | "ply-vertex" | "ply-chunk" | "observation";

export interface MeshMetaLeaf<TPayload = unknown> {
  id: string;
  kind: LeafKind;
  payload: TPayload;
  perspective?: string;
}

export interface MeshMetaAsset {
  id: string;
  kind: AssetKind;
  mediaType?: string;
  source?: string;
  metadata?: Record<string, unknown>;
}

export interface GenesisLog {
  createdAt: string;
  coCreators: string[];
  perspective?: string;
  observations?: string[];
}

export interface MerkleProofStep {
  hash: string;
  position: "left" | "right";
}

export interface MerkleProof {
  leafIndex: number;
  siblings: MerkleProofStep[];
}

export interface Receipt {
  id: string;
  action: string;
  subject: string;
  timestamp: string;
  previousHash: string | null;
  transaction?: Record<string, unknown>;
  hash: string;
}

export interface MeshMetaManifest {
  format: "meshmeta";
  version: string;
  asset: MeshMetaAsset;
  genesis?: GenesisLog;
  leaves: MeshMetaLeaf[];
  merkleRoot: string;
  receipts?: Receipt[];
}
