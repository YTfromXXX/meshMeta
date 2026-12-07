import { sha256 } from "../merkle/merkleTree.js";
import type { Receipt } from "../types/meshmeta.js";

export interface AppendReceiptOptions {
  action: string;
  subject: string;
  timestamp?: string;
  transaction?: Record<string, unknown>;
}

/** A simple in-memory, hash-linked receipt log; it does not persist or sign records. */
export class ReceiptLedger {
  private readonly entries: Receipt[] = [];

  append(options: AppendReceiptOptions): Receipt {
    const previousHash = this.entries.at(-1)?.hash ?? null;
    const timestamp = options.timestamp ?? new Date().toISOString();
    const id = `receipt-${this.entries.length + 1}`;
    const body = {
      id,
      action: options.action,
      subject: options.subject,
      timestamp,
      previousHash,
      ...(options.transaction ? { transaction: options.transaction } : {})
    };
    const receipt: Receipt = { ...body, hash: sha256(JSON.stringify(body)) };
    this.entries.push(receipt);
    return receipt;
  }

  list(): readonly Receipt[] {
    return this.entries.slice();
  }
}
