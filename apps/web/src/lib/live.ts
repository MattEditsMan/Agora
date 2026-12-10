/**
 * The live socket: subscriptions, presence, typing and the WebRTC voice tables.
 *
 * Voice is a mesh: everyone in a Tavola sends an offer to everyone who joins after them, and the
 * server relays SDP and ICE between members. STUN is enough for most networks; a TURN server can
 * be added later in `ICE_SERVERS`.
 */

import { useCallback, useEffect, useRef, useState } from "react";

export type LiveEvent = Record<string, unknown> & { type: string };

export interface VoicePeer {
  userId: string;
  display_name: string;
  accent: string;
  stream: MediaStream | null;
}

export function wsUrl(): string {
  const proto = window.location.protocol === "https:" ? "wss" : "ws";
  return `${proto}://${window.location.host}/api/ws`;
}

export function useLive(meId: string | null) {
  const [connected, setConnected] = useState(false);
  const [listeners] = useState(() => new Set<(event: LiveEvent) => void>());
  const socketRef = useRef<WebSocket | null>(null);
  const retryRef = useRef(0);

  const subscribe = useCallback(
    (fn: (event: LiveEvent) => void) => {
      listeners.add(fn);
      return () => {
        listeners.delete(fn);
      };
    },
    [listeners]
  );

  const send = useCallback((payload: Record<string, unknown>) => {
    const socket = socketRef.current;
    if (socket && socket.readyState === WebSocket.OPEN) {
      socket.send(JSON.stringify(payload));
    }
  }, []);

  useEffect(() => {
    if (!meId) return;
    let closed = false;
    let socket: WebSocket | null = null;

    const connect = () => {
      if (closed) return;
      socket = new WebSocket(wsUrl());
      socketRef.current = socket;
      socket.onopen = () => {
        retryRef.current = 0;
        setConnected(true);
      };
      socket.onmessage = (raw) => {
        try {
          const event = JSON.parse(raw.data as string) as LiveEvent;
          for (const fn of listeners) fn(event);
        } catch {
          // ignore malformed frames
        }
      };
      socket.onclose = () => {
        setConnected(false);
        if (!closed) {
          retryRef.current = Math.min(retryRef.current + 1, 6);
          window.setTimeout(connect, 500 * 2 ** retryRef.current);
        }
      };
    };

    connect();
    return () => {
      closed = true;
      socket?.close();
    };
  }, [meId, listeners]);

  return { connected, send, subscribe };
}

export const ICE_SERVERS: RTCIceServer[] = [
  { urls: "stun:stun.l.google.com:19302" },
  { urls: "stun:global.stun.twilio.com:3478" },
];
