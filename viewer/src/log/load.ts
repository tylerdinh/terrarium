import Ajv2020 from "ajv/dist/2020";
import schema from "./schema.json";
import type { RunHeader, TerrariumLogRecord } from "./types";

export type LogEvent = Exclude<TerrariumLogRecord, RunHeader>;

export interface ParsedLog {
  header: RunHeader;
  events: LogEvent[];
}

export class LogError extends Error {}

const validate = new Ajv2020({ strict: false, allErrors: false }).compile<TerrariumLogRecord>(schema);

/**
 * Parses and validates one JSONL line of a run log.
 *
 * @param line The raw line.
 * @param lineNumber Its 1-based position, used in error messages.
 * @returns The validated record.
 */
export function parseRecord(line: string, lineNumber: number): TerrariumLogRecord {
  let value: unknown;
  try {
    value = JSON.parse(line);
  } catch {
    throw new LogError(`Line ${lineNumber} is not valid JSON.`);
  }
  if (!validate(value)) {
    const first = validate.errors?.[0];
    const where = first?.instancePath ? ` at ${first.instancePath}` : "";
    throw new LogError(`Line ${lineNumber} does not match the log schema${where}: ${first?.message ?? "unknown error"}.`);
  }
  return value;
}

/**
 * Parses a whole run log, which must start with a run header.
 *
 * @param text The JSONL text of the log.
 * @returns The header and the events in order.
 */
export function parseLog(text: string): ParsedLog {
  const lines = text.split("\n");
  let header: RunHeader | null = null;
  const events: LogEvent[] = [];
  lines.forEach((line, index) => {
    if (!line.trim()) return;
    const record = parseRecord(line, index + 1);
    if (record.type === "run_header") {
      if (header) throw new LogError(`Line ${index + 1} is a second run header.`);
      header = record;
    } else {
      if (!header) throw new LogError("The log does not start with a run header.");
      events.push(record);
    }
  });
  if (!header) throw new LogError("The file has no run header.");
  return { header, events };
}

/**
 * Fetches and parses a run log from a URL.
 *
 * @param url Where the JSONL log is served.
 * @returns The parsed log.
 */
export async function fetchLog(url: string): Promise<ParsedLog> {
  const response = await fetch(url);
  if (!response.ok) throw new LogError(`Could not load ${url} (${response.status}).`);
  return parseLog(await response.text());
}
