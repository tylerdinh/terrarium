import { useEffect, useRef, useState } from "react";
import { parseRecord, type LogEvent, type ParsedLog } from "./load";
import type { RunHeader } from "./types";

export type LiveStatus = "connecting" | "live" | "reconnecting" | "closed";

export interface LiveLog {
  log: ParsedLog | null;
  status: LiveStatus;
  error: string | null;
}

const FLUSH_MS = 250;

/**
 * Follows a running simulation over WebSocket. Records are batched into state a few
 * times a second, and after a disconnect it reconnects asking only for events it
 * doesn't have yet, so nothing is lost or duplicated.
 *
 * @param url The stream's address, such as ws://127.0.0.1:8765/election-seed0, or null to stay idle.
 * @returns The log so far, the connection status, and the last error.
 */
export function useLiveLog(url: string | null): LiveLog {
  const [log, setLog] = useState<ParsedLog | null>(null);
  const [status, setStatus] = useState<LiveStatus>("connecting");
  const [error, setError] = useState<string | null>(null);
  const header = useRef<RunHeader | null>(null);
  const events = useRef<LogEvent[]>([]);
  const nextSeq = useRef(0);

  useEffect(() => {
    if (!url) return;
    let socket: WebSocket | null = null;
    let retry = 0;
    let stopped = false;
    let dirty = false;
    const flush = window.setInterval(() => {
      if (!dirty || !header.current) return;
      dirty = false;
      setLog({ header: header.current, events: events.current.slice() });
    }, FLUSH_MS);

    const connect = () => {
      const target = new URL(url);
      target.searchParams.set("from_seq", String(nextSeq.current));
      socket = new WebSocket(target);
      socket.onopen = () => {
        retry = 0;
        setStatus("live");
        setError(null);
      };
      socket.onmessage = (message) => {
        try {
          String(message.data)
            .split("\n")
            .forEach((line, index) => {
              if (!line.trim()) return;
              const record = parseRecord(line, index + 1);
              if (record.type === "run_header") {
                header.current ??= record;
              } else if (record.seq >= nextSeq.current) {
                events.current.push(record);
                nextSeq.current = record.seq + 1;
              }
            });
          dirty = true;
        } catch (reason) {
          setError(reason instanceof Error ? reason.message : "Received an unreadable record.");
        }
      };
      socket.onclose = (event) => {
        if (stopped) return;
        if (event.code === 1008) {
          setStatus("closed");
          setError(event.reason || "The server doesn't know this run.");
          return;
        }
        setStatus("reconnecting");
        retry = Math.min(retry + 1, 5);
        window.setTimeout(connect, 500 * retry);
      };
    };

    connect();
    return () => {
      stopped = true;
      window.clearInterval(flush);
      socket?.close();
    };
  }, [url]);

  return { log, status, error };
}
