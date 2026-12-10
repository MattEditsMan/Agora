import { useEffect, useRef, useState } from "react";

import type { ChannelView, MessageView } from "../lib/api";
import { api } from "../lib/api";
import { Avatar, inputClass, Modal, timeOf } from "./ui";

export function ThreadPanel({
  root,
  channelName,
  onClose,
}: {
  root: MessageView;
  channelName: string;
  onClose: () => void;
}) {
  const [messages, setMessages] = useState<MessageView[] | null>(null);
  const [draft, setDraft] = useState("");
  const [sending, setSending] = useState(false);
  const bottomRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    let alive = true;
    setMessages(null);
    api
      .thread(root.id)
      .then((rows) => {
        if (alive) setMessages(rows);
      })
      .catch(() => undefined);
    return () => {
      alive = false;
    };
  }, [root.id]);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ block: "end" });
  }, [messages?.length]);

  const send = async (event: React.FormEvent) => {
    event.preventDefault();
    const body = draft.trim();
    if (!body || sending) return;
    setSending(true);
    try {
      const reply = await api.send(root.channel_id, { body, thread_root_id: root.id });
      setMessages((current) => [...(current ?? []), reply]);
      setDraft("");
    } finally {
      setSending(false);
    }
  };

  return (
    <Modal title={`Filo in #${channelName}`} onClose={onClose}>
      <div className="ago-scroll mb-4 max-h-80 overflow-y-auto pr-1">
        {messages === null ? (
          <p className="text-sm text-piazza-500">Apro il Filo…</p>
        ) : (
          <ul className="grid gap-3">
            {messages.map((message) => (
              <li key={message.id} className="flex gap-2">
                <Avatar user={message.author} size="sm" />
                <div className="min-w-0">
                  <p className="text-xs text-piazza-500">
                    <span className="font-semibold text-notte-700">{message.author?.display_name ?? "?"}</span>
                    {" · "}
                    {timeOf(message.created_at)}
                  </p>
                  <p className="ago-bubble break-words rounded-2xl bg-piazza-100 px-3 py-1.5 text-sm">{message.body}</p>
                </div>
              </li>
            ))}
          </ul>
        )}
        <div ref={bottomRef} />
      </div>
      <form onSubmit={send} className="flex gap-2">
        <input
          value={draft}
          onChange={(event) => setDraft(event.target.value)}
          placeholder="Rispondi nel Filo"
          className={`${inputClass} min-w-0 flex-1`}
        />
        <button
          type="submit"
          disabled={sending || !draft.trim()}
          className="rounded-xl bg-terracotta-600 px-4 text-white disabled:opacity-40"
        >
          Invia
        </button>
      </form>
    </Modal>
  );
}

export interface Seat {
  userId: string;
  displayName: string;
  stream: MediaStream | null;
  muted?: boolean;
  local?: boolean;
}

export function VoiceTableCard({
  channel,
  inTable,
  onJoin,
  muted,
  sharing,
  onToggleMute,
  onToggleShare,
  onLeave,
  seats,
}: {
  channel: ChannelView;
  inTable: boolean;
  onJoin: () => void;
  muted: boolean;
  sharing: boolean;
  onToggleMute: () => void;
  onToggleShare: () => void;
  onLeave: () => void;
  seats: Seat[];
}) {
  return (
    <div className="rounded-3xl border border-piazza-200 bg-white p-5">
      <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="serif text-lg">🪑 {channel.name}</h2>
          <p className="text-xs text-notte-500">{channel.topic || "Una Tavola: entri, parli, esci"}</p>
        </div>
        {inTable ? (
          <div className="flex flex-wrap gap-2">
            <button
              type="button"
              onClick={onToggleMute}
              className={`rounded-full px-3 py-1.5 text-sm ${muted ? "bg-terracotta-600 text-white" : "bg-piazza-100"}`}
            >
              {muted ? "microfono off" : "microfono on"}
            </button>
            <button
              type="button"
              onClick={onToggleShare}
              className={`rounded-full px-3 py-1.5 text-sm ${sharing ? "bg-notte-800 text-piazza-50" : "bg-piazza-100"}`}
            >
              {sharing ? "smetti condivisione" : "condividi schermo"}
            </button>
            <button
              type="button"
              onClick={onLeave}
              className="rounded-full bg-terracotta-50 px-3 py-1.5 text-sm text-terracotta-700"
            >
              alzati
            </button>
          </div>
        ) : (
          <button
            type="button"
            onClick={onJoin}
            className="rounded-full bg-terracotta-600 px-4 py-1.5 text-sm font-medium text-white hover:bg-terracotta-700"
          >
            siediti
          </button>
        )}
      </div>
      <div className="flex flex-wrap gap-4">
        {seats.length === 0 && <p className="text-sm text-piazza-500">La Tavola è vuota. Il primo prende il posto migliore.</p>}
        {seats.map((seat) => (
          <PeerSeat key={seat.userId} seat={seat} />
        ))}
      </div>
    </div>
  );
}

function PeerSeat({ seat }: { seat: Seat }) {
  const audioRef = useRef<HTMLAudioElement | null>(null);

  useEffect(() => {
    const element = audioRef.current;
    if (!element) return;
    if (seat.stream && !seat.local) {
      element.srcObject = seat.stream;
      void element.play().catch(() => undefined);
    } else {
      element.srcObject = null;
    }
  }, [seat.stream, seat.local]);

  return (
    <div className="flex w-20 flex-col items-center gap-1">
      <span className={seat.stream && !seat.local ? "ago-speaks rounded-full" : "rounded-full"}>
        <Avatar user={{ id: seat.userId, display_name: seat.displayName }} size="lg" />
      </span>
      <span className="max-w-20 truncate text-xs text-notte-500">
        {seat.displayName}
        {seat.muted ? " 🔇" : ""}
      </span>
      <audio ref={audioRef} autoPlay />
    </div>
  );
}
