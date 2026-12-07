import { readFile } from "node:fs/promises";
import { fileURLToPath } from "node:url";
import { legoBlocksToLeaves, type LegoBlock } from "../src/adapters/legoAdapter.js";
import { parseAsciiPlyVertices, plyVerticesToLeaves } from "../src/adapters/plyAdapter.js";
import { MerkleTree } from "../src/merkle/merkleTree.js";
import { ReceiptLedger } from "../src/ledger/receiptLedger.js";

const here = fileURLToPath(new URL(".", import.meta.url));
const legoData = JSON.parse(await readFile(new URL("./sample-data/lego-wig-proto.json", import.meta.url), "utf8")) as { blocks: LegoBlock[] };
const plyText = await readFile(new URL("./sample-data/sample-hair.ply", import.meta.url), "utf8");

const legoLeaves = legoBlocksToLeaves(legoData.blocks, "lego-prototype-simulation");
const plyLeaves = plyVerticesToLeaves(parseAsciiPlyVertices(plyText), "sample-hair-ply-import");
const ledger = new ReceiptLedger();
const legoRoot = new MerkleTree(legoLeaves).root;
const plyRoot = new MerkleTree(plyLeaves).root;
ledger.append({ action: "asset-observed", subject: "lego-wig-proto", transaction: { leafCount: legoLeaves.length, merkleRoot: legoRoot } });
const migrationReceipt = ledger.append({ action: "asset-imported", subject: "sample-hair", transaction: { leafCount: plyLeaves.length, merkleRoot: plyRoot } });

console.log(JSON.stringify({ lego: { leafCount: legoLeaves.length, merkleRoot: legoRoot }, ply: { leafCount: plyLeaves.length, merkleRoot: plyRoot }, latestReceipt: migrationReceipt }, null, 2));
void here;
