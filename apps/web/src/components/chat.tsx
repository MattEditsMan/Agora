import { useEffect, useMemo, useRef, useState } from "react";

import type { ChannelView, MessageView, SpaceDetail, UserView } from "../lib/api";
import { api } from "../lib/api";
import { Avatar, dayOf, inputClass, timeOf } from "./ui";

export interface ChatProps {
  channel: ChannelView;
  space: SpaceDetail;
  me: UserView;
  messages: MessageView[];
  typing: string[];
  onTyping: () => void;
  onOpenThread: (message: MessageView) => void;
  loadOlder: () => void;
  canOlder: boolean;
}

export function Chat({ channel, space, me, messages, typing, onTyping, onOpenThread, loadOlder, canOlder }: ChatProps) {
  const [draft, setDraft] = useState("");
  const [sending, setSending] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const bottomRef = useRef<HTMLDivElement | null>(null);
  const lastTypingRef = useRef(0);

  const isMod = space.my_role !== "member";

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ block: "end" });
  }, [messages.length, channel.id]);

  const send = async (event: React.FormEvent) => {
    event.preventDefault();
    const body = draft.trim();
    if (!body || sending) return;
    setSending(true);
    setError(null);
    try {
      await api.send(channel.id, { body });
      setDraft("");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Invio fallito");
    } finally {
      setSending(false);
    }
  };

  const lastOfDay = useMemo(() => {
    const map = new Map<string, string>();
    for (const message of messages) {
      map.set(message.id, dayOf(message.created_at));
    }
    return map;
  }, [messages]);

  return (
    <div className="flex min-h-0 flex-1 flex-col">
      <header className="flex items-center gap-3 border-b border-piazza-200 bg-piazza-50/90 px-4 py-3 backdrop-blur">
        <span className="text-piazza-400">#</span>
        <div className="min-w-0">
          <h1 className="serif truncate text-lg leading-tight">{channel.name}</h1>
          {channel.topic && <p className="truncate text-xs text-notte-500">{channel.topic}</p>}
        </div>
        {channel.slowmode > 0 && (
          <span className="ml-auto rounded-full bg-piazza-100 px-3 py-1 text-xs text-piazza-700">
            rallentamento {channel.slowmode}s
          </span>
        )}
      </header>

      <div className="ago-scroll min-h-0 flex-1 overflow-y-auto px-4 py-4">
        {canOlder && (
          <div className="mb-4 text-center">
            <button type="button" onClick={loadOlder} className="text-sm text-terracotta-700 underline">
              Carica messaggi più vecchi
            </button>
          </div>
        )}
        {messages.length === 0 && (
          <p className="mt-16 text-center text-sm text-notte-500">
            Il Flusso è silenzioso. Rompi il ghiaccio: ogni messaggio può diventare un Filo.
          </p>
        )}
        <ul className="grid gap-1">
          {messages.map((message, index) => {
            const previous = index > 0 ? messages[index - 1] : undefined;
            const newDay = !previous || lastOfDay.get(previous.id) !== lastOfDay.get(message.id);
            const grouped =
              !newDay &&
              Boolean(previous) &&
              previous.author?.id === message.author?.id &&
              new Date(message.created_at).getTime() - new Date(previous.created_at).getTime() < 5 * 60_000;
            return (
              <li key={message.id}>
                {newDay && (
                  <div className="my-4 flex items-center gap-3 text-xs text-piazza-500">
                    <span className="h-px flex-1 bg-piazza-200" />
                    {lastOfDay.get(message.id)}
                    <span className="h-px flex-1 bg-piazza-200" />
                  </div>
                )}
                {message.deleted ? (
                  <p className="py-1 pl-13 text-sm italic text-piazza-400">messaggio ritirato</p>
                ) : (
                  <div className={`group flex gap-3 rounded-2xl px-2 py-1 hover:bg-piazza-100/60 ${grouped ? "" : "mt-2"}`}>
                    <div className="w-9 shrink-0">{!grouped && <Avatar user={message.author} />}</div>
                    <div className="min-w-0 flex-1">
                      {!grouped && (
                        <p className="text-sm">
                          <span className="font-semibold">{message.author?.display_name ?? "?"}</span>
                          <span className="ml-2 text-xs text-piazza-400">{timeOf(message.created_at)}</span>
                        </p>
                      )}
                      <p className="ago-bubble break-words rounded-2xl bg-white px-3 py-1.5 text-[15px] leading-relaxed">
                        {message.body}
                        {message.edited_at && <span className="ml-2 text-xs text-piazza-400">(modificato)</span>}
                      </p>
                      <div className="mt-0.5 flex items-center gap-3 text-xs text-piazza-500 opacity-0 transition group-hover:opacity-100">
                        <button type="button" onClick={() => onOpenThread(message)} className="hover:text-terracotta-700">
                          ↩ Filo{message.replies > 0 ? ` (${message.replies})` : ""}
                        </button>
                        <button
                          type="button"
                          onClick={async () => {
                            await api.bookmark(message.id);
                          }}
                          className="hover:text-terracotta-700"
                        >
                          ★ segnalibro
                        </button>
                        <button
                          type="button"
                          onClick={async () => {
                            const when = new Date(Date.now() + 60 * 60_000).toISOString();
                            await api.addReminder({
                              body: message.body.slice(0, 120),
                              due_at: when,
                              channel_id: message.channel_id,
                              message_id: message.id,
                            });
                          }}
                          className="hover:text-terracotta-700"
                        >
                          ⏰ tra 1 ora
                        </button>
                        {(message.author?.id === me.id || isMod) && (
                          <button
                            type="button"
                            onClick={async () => {
                              await api.deleteMessage(message.id);
                            }}
                            className="hover:text-terracotta-700"
                          >
                            ✕ ritira
                          </button>
                        )}
                      </div>
                    </div>
                  </div>
                )}
              </li>
            );
          })}
        </ul>
        <div ref={bottomRef} />
      </div>

      <footer className="border-t border-piazza-200 bg-piazza-50/90 px-4 py-3 backdrop-blur">
        {typing.length > 0 && (
          <p className="mb-1 text-xs text-piazza-600">
            {typing.join(", ")} {typing.length === 1 ? "sta scrivendo" : "stanno scrivendo"}…
          </p>
        )}
        {error && <p className="mb-1 text-xs text-terracotta-700">{error}</p>}
        <form onSubmit={send} className="flex items-end gap-2">
          <textarea
            value={draft}
            onChange={(event) => {
              setDraft(event.target.value);
              const now = Date.now();
              if (now - lastTypingRef.current > 2000) {
                lastTypingRef.current = now;
                onTyping();
              }
            }}
            onKeyDown={(event) => {
              if (event.key === "Enter" && !event.shiftKey) {
                event.preventDefault();
                void send(event);
              }
            }}
            rows={1}
            placeholder={`Scrivi in #${channel.name}`}
            className={`${inputClass} ago-scroll max-h-40 min-h-[46px] flex-1 resize-none`}
          />
          <button
            type="submit"
            disabled={sending || !draft.trim()}
            className="h-[46px] rounded-xl bg-terracotta-600 px-5 font-medium text-white transition hover:bg-terracotta-700 disabled:opacity-40"
          >
            Parla
          </button>
        </form>
      </footer>
    </div>
  );
}
