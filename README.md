# meshMeta

A small TypeScript scaffold for recording provenance and verifying observations across lightweight LEGO simulations and 3D Gaussian-splatting (`.ply`) assets. It provides a shared `.meshmeta` shape, deterministic Merkle utilities, receipt records, and format adapters.

## Quick start

```sh
npm install
npm run build
npm run demo
```

The demo reads the bundled LEGO JSON and ASCII PLY sample, converts both into leaves, and prints their Merkle roots and generated receipt information. Hashes are SHA-256 over stable JSON representations; they demonstrate integrity checks, not identity, timestamp, or third-party attestation.

## Project layout

- `schemas/meshmeta.schema.json` — common JSON Schema for manifests.
- `src/types/meshmeta.ts` — manifest, leaf, proof, and receipt types.
- `src/merkle/merkleTree.ts` — Merkle construction, proof creation, and verification.
- `src/ledger/receiptLedger.ts` — append-only in-memory receipt ledger.
- `src/adapters/` — LEGO and ASCII PLY input adapters.
- `examples/` — an end-to-end demo and sample inputs.

The ledger is intentionally in-memory: persistence, signing, canonicalization policy, and trust/key management are integration responsibilities.
