import { useQuery, useQueryClient } from "@tanstack/react-query";
import { createFileRoute, redirect, useNavigate } from "@tanstack/react-router";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";

import { useAppName } from "../app-name";
import { Chat } from "../components/chat";
import { BookmarksPanel, MembersPanel, RemindersPanel } from "../components/panels";
import { ThreadPanel, VoiceTableCard, type Seat } from "../components/voice";
import { Avatar, colorOf, Field, inputClass, Modal } from "../components/ui";
import { api, ApiError, type ChannelView, type MessageView, type SpaceDetail } from "../lib/api";
import { useLive, type LiveEvent } from "../lib/live";
import { VoiceTable } from "../lib/voice";

export const Route = createFileRoute("/app")({
  beforeLoad: async () => {
    const signedIn = await fetch("/api/auth/me", { credentials: "include" })
      .then((res) => res.ok)
      .catch(() => false);
    if (!signedIn) {
      throw redirect({ href: "/" });
    }
  },
  component: AgoraApp,
});

type PanelKind = "members" | "bookmarks" | "reminders" | "new-space" | "new-channel" | null;

function AgoraApp() {
  const appName = useAppName();
  const meQuery = useQuery({
    queryKey: ["me"],
    queryFn: () => api.me(),
    retry: 1,
  });

  if (meQuery.error instanceof ApiError && meQuery.error.status === 401) {
    return <SignedOut />;
  }

  if (!meQuery.data) {
    return (
      <main className="flex min-h-full items-center justify-center">
        <p className="text-sm text-piazza-500">Apro la piazza…</p>
      </main>
    );
  }

  return <AppShell appName={appName} meId={meQuery.data.id} meName={meQuery.data.display_name} />;
}

function SignedOut() {
  const navigate = useNavigate();
  useEffect(() => {
    void navigate({ to: "/" });
  }, [navigate]);
  return (
    <main className="flex min-h-full items-center justify-center">
      <p className="text-sm text-piazza-500">Ti riporto all'ingresso…</p>
    </main>
  );
}

function AppShell({ appName, meId, meName }: { appName: string; meId: string; meName: string }) {
  const queryClient = useQueryClient();
  const { connected, send, subscribe } = useLive(meId);

  const [spaceId, setSpaceId] = useState<string | null>(null);
  const [channelId, setChannelId] = useState<string | null>(null);
  const [voiceChannelId, setVoiceChannelId] = useState<string | null>(null);
  const [panel, setPanel] = useState<PanelKind>(null);
  const [threadRoot, setThreadRoot] = useState<MessageView | null>(null);
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [banner, setBanner] = useState<string | null>(null);

  const spacesQuery = useQuery({ queryKey: ["spaces"], queryFn: () => api.spaces() });
  const spaceQuery = useQuery({
    queryKey: ["space", spaceId],
    queryFn: () => api.space(spaceId as string),
    enabled: spaceId !== null,
  });

  const space: SpaceDetail | null = spaceQuery.data ?? null;
  const channels = space?.channels ?? [];
  const textChannels = channels.filter((candidate) => candidate.kind === "text");
  const voiceChannels = channels.filter((candidate) => candidate.kind === "voice");
  const channel: ChannelView | null = channels.find((candidate) => candidate.id === channelId) ?? null;

  const voice = useMemo(() => new VoiceTable(meId), [meId]);
  const [, forceVoiceRender] = useState(0);
  useEffect(() => voice.subscribe(() => forceVoiceRender((tick) => tick + 1)), [voice]);
  useEffect(() => {
    voice.send = send;
    return () => voice.hangUp(false);
  }, [voice, send]);

  const [messages, setMessages] = useState<MessageView[]>([]);
  const [oldestAt, setOldestAt] = useState<string | null>(null);
  const [typing, setTyping] = useState<string[]>([]);
  const typingTimer = useRef<number | null>(null);
  const currentChannelRef = useRef<string | null>(null);

  const openChannel = useCallback(
    async (nextId: string | null) => {
      if (currentChannelRef.current) {
        send({ type: "leave_channel", channel_id: currentChannelRef.current });
      }
      currentChannelRef.current = nextId;
      setChannelId(nextId);
      setMessages([]);
      setOldestAt(null);
      if (nextId) {
        send({ type: "join_channel", channel_id: nextId });
        try {
          const page = await api.messages(nextId);
          setMessages(page);
          setOldestAt(page[0]?.created_at ?? null);
        } catch {
          setMessages([]);
        }
      }
    },
    [send]
  );

  useEffect(() => {
    const first = spacesQuery.data?.[0];
    if (spaceId === null && first) {
      setSpaceId(first.id);
    }
  }, [spacesQuery.data, spaceId]);

  useEffect(() => {
    if (space && channelId) {
      const still = space.channels.find((candidate) => candidate.id === channelId);
      if (!still) void openChannel(null);
    }
  }, [space, channelId, openChannel]);

  useEffect(() => {
    if (space) send({ type: "presence", space_id: space.id });
  }, [space, send]);

  const upsertMessage = useCallback((incoming: MessageView) => {
    if (incoming.thread_root_id) {
      setMessages((current) =>
        current.map((message) =>
          message.id === (incoming.thread_root_id as string) ? { ...message, replies: message.replies + 1 } : message
        )
      );
      return;
    }
    setMessages((current) => {
      if (current.some((message) => message.id === incoming.id)) return current;
      return [...current, incoming];
    });
  }, []);

  useEffect(() => {
    const unsubscribe = subscribe((event: LiveEvent) => {
      switch (event.type) {
        case "message":
          upsertMessage(event.message as MessageView);
          break;
        case "thread_updated":
          upsertMessage(event.message as MessageView);
          break;
        case "message_updated":
          setMessages((current) =>
            current.map((message) =>
              message.id === (event.message as MessageView).id ? (event.message as MessageView) : message
            )
          );
          break;
        case "message_deleted":
          setMessages((current) =>
            current.map((message) =>
              message.id === event.message_id ? { ...message, deleted: true, body: "" } : message
            )
          );
          break;
        case "typing": {
          if (event.user_id === meId) break;
          const who = String(event.display_name ?? "");
          if (!who) break;
          setTyping((current) => (current.includes(who) ? current : [...current, who]));
          if (typingTimer.current) window.clearTimeout(typingTimer.current);
          typingTimer.current = window.setTimeout(() => setTyping([]), 2500);
          break;
        }
        case "voice": {
          if (event.action === "roster") {
            voice.onRoster((event.participants ?? []) as { user_id: string; display_name: string }[]);
          } else if (event.action === "signal") {
            void voice.handleSignal(String(event.from), (event.data ?? {}) as never);
          }
          break;
        }
        case "reminder": {
          const reminder = event.reminder as { body: string };
          setBanner(`⏰ Promemoria: ${reminder.body}`);
          break;
        }
        case "expelled": {
          setBanner("Sei stato espulso da questa Orbita");
          setSpaceId(null);
          setVoiceChannelId(null);
          voice.hangUp(false);
          void queryClient.invalidateQueries({ queryKey: ["spaces"] });
          break;
        }
        case "member_updated":
        case "space_updated":
          if (spaceId) void queryClient.invalidateQueries({ queryKey: ["space", spaceId] });
          break;
        case "space_deleted":
          setSpaceId(null);
          void queryClient.invalidateQueries({ queryKey: ["spaces"] });
          break;
        default:
          break;
      }
    });
    return unsubscribe;
  }, [subscribe, upsertMessage, meId, voice, queryClient, spaceId]);

  const logout = async () => {
    await api.logout();
    window.location.href = "/";
  };

  const voiceChannel = voiceChannels.find((candidate) => candidate.id === voiceChannelId) ?? null;
  const seats: Seat[] = voiceChannel
    ? [
        {
          userId: "local",
          displayName: `${meName} (tu)`,
          stream: null,
          local: true,
          muted: voice.muted,
        },
        ...voice
          .snapshot()
          .filter((peer) => peer.userId !== meId)
          .map((peer) => ({ userId: peer.userId, displayName: peer.displayName, stream: peer.stream })),
      ]
    : [];
  const voiceActive = voice.inTable && voice.currentChannelId === voiceChannel?.id;

  return (
    <div className="flex h-full min-h-0">
      <aside
        className={`${sidebarOpen ? "flex" : "hidden"} absolute inset-y-0 left-0 z-40 w-64 flex-col border-r border-piazza-200 bg-piazza-100 md:static md:flex`}
      >
        <div className="flex items-center justify-between px-4 py-4">
          <span className="serif text-xl">
            {appName}
            <span className="text-terracotta-600">.</span>
          </span>
          <span
            className={`h-2 w-2 rounded-full ${connected ? "bg-emerald-600" : "bg-terracotta-500"}`}
            title={connected ? "connesso" : "ricalcolo…"}
          />
        </div>

        <div className="ago-scroll min-h-0 flex-1 overflow-y-auto px-2">
          <div className="mb-2 flex items-center justify-between px-2">
            <span className="text-xs font-semibold uppercase tracking-wider text-piazza-600">Orbite</span>
            <button type="button" onClick={() => setPanel("new-space")} className="text-terracotta-700" title="Nuova Orbita">
              ＋
            </button>
          </div>
          <ul className="mb-4 grid gap-1">
            {(spacesQuery.data ?? []).map((candidate) => (
              <li key={candidate.id}>
                <button
                  type="button"
                  onClick={() => {
                    setSpaceId(candidate.id);
                    void openChannel(null);
                    setVoiceChannelId(null);
                    setSidebarOpen(false);
                  }}
                  className={`flex w-full items-center gap-2 rounded-xl px-2 py-1.5 text-left text-sm ${
                    spaceId === candidate.id ? "bg-white shadow-sm" : "hover:bg-piazza-200/60"
                  }`}
                >
                  <span
                    className={`inline-flex h-7 w-7 items-center justify-center rounded-full text-xs font-bold text-white ${colorOf(candidate.id)}`}
                  >
                    {candidate.name.charAt(0).toLocaleUpperCase("it-IT")}
                  </span>
                  <span className="truncate">{candidate.name}</span>
                </button>
              </li>
            ))}
          </ul>

          {space && (
            <>
              <div className="mb-2 flex items-center justify-between px-2">
                <span className="text-xs font-semibold uppercase tracking-wider text-piazza-600">Flussi</span>
                {space.my_role !== "member" && (
                  <button type="button" onClick={() => setPanel("new-channel")} className="text-terracotta-700" title="Nuovo Flusso">
                    ＋
                  </button>
                )}
              </div>
              <ul className="grid gap-0.5">
                {textChannels.map((candidate) => (
                  <li key={candidate.id}>
                    <button
                      type="button"
                      onClick={() => {
                        void openChannel(candidate.id);
                        setSidebarOpen(false);
                      }}
                      className={`w-full truncate rounded-xl px-2 py-1.5 text-left text-sm ${
                        channelId === candidate.id ? "bg-terracotta-600 text-white" : "hover:bg-piazza-200/60"
                      }`}
                    >
                      # {candidate.name}
                    </button>
                  </li>
                ))}
              </ul>
              <p className="mb-2 mt-4 px-2 text-xs font-semibold uppercase tracking-wider text-piazza-600">Tavole</p>
              <ul className="grid gap-0.5">
                {voiceChannels.map((candidate) => (
                  <li key={candidate.id}>
                    <button
                      type="button"
                      onClick={() => {
                        setVoiceChannelId(candidate.id);
                        setSidebarOpen(false);
                      }}
                      className={`w-full truncate rounded-xl px-2 py-1.5 text-left text-sm ${
                        voiceChannelId === candidate.id ? "bg-white shadow-sm" : "hover:bg-piazza-200/60"
                      }`}
                    >
                      🪑 {candidate.name}
                    </button>
                  </li>
                ))}
              </ul>
            </>
          )}
        </div>

        <div className="flex items-center gap-2 border-t border-piazza-200 px-3 py-3">
          <Avatar user={{ id: meId, display_name: meName }} size="sm" />
          <span className="min-w-0 flex-1 truncate text-sm">{meName}</span>
          <button type="button" onClick={() => setPanel("reminders")} className="rounded-lg p-1.5 hover:bg-piazza-200" title="Promemoria">
            ⏰
          </button>
          <button type="button" onClick={() => setPanel("bookmarks")} className="rounded-lg p-1.5 hover:bg-piazza-200" title="Segnalibri">
            ★
          </button>
          <button type="button" onClick={logout} className="rounded-lg p-1.5 hover:bg-piazza-200" title="Esci">
            ⎋
          </button>
        </div>
      </aside>

      <div className="flex min-h-0 min-w-0 flex-1 flex-col">
        {banner && (
          <button type="button" onClick={() => setBanner(null)} className="bg-notte-800 px-4 py-2 text-left text-sm text-piazza-50">
            {banner} — tocca per chiudere
          </button>
        )}

        {voiceChannel ? (
          <div className="ago-scroll min-h-0 flex-1 overflow-y-auto p-4 md:p-8">
            <button type="button" onClick={() => setVoiceChannelId(null)} className="mb-4 text-sm text-terracotta-700 underline">
              ← torna ai Flussi
            </button>
            <VoiceTableCard
              channel={voiceChannel}
              inTable={voiceActive}
              muted={voice.muted}
              sharing={voice.sharing}
              onJoin={() => void voice.join(voiceChannel.id, meName)}
              onToggleMute={() => voice.toggleMute()}
              onToggleShare={() => void voice.toggleShare()}
              onLeave={() => {
                voice.hangUp();
                setVoiceChannelId(null);
              }}
              seats={seats}
            />
            {voice.error && <p className="mt-3 text-sm text-terracotta-700">{voice.error}</p>}
          </div>
        ) : channel && space ? (
          <Chat
            channel={channel}
            space={space}
            me={{ id: meId, username: "", display_name: meName, accent: "" }}
            messages={messages}
            typing={typing}
            onTyping={() => send({ type: "typing", channel_id: channel.id })}
            onOpenThread={(message) => setThreadRoot(message)}
            loadOlder={async () => {
              if (!oldestAt) return;
              const older = await api.messages(channel.id, oldestAt);
              setMessages((current) => {
                const known = new Set(current.map((message) => message.id));
                return [...older.filter((message) => !known.has(message.id)), ...current];
              });
              setOldestAt(older[0]?.created_at ?? null);
            }}
            canOlder={messages.length >= 50}
          />
        ) : (
          <EmptySquare spaceName={space?.name} onOpenMembers={() => setPanel("members")} />
        )}

        <nav className="flex border-t border-piazza-200 bg-piazza-100 md:hidden">
          <button type="button" onClick={() => setSidebarOpen(true)} className="flex-1 py-3 text-sm">
            Orbite
          </button>
          <button type="button" onClick={() => setPanel("bookmarks")} className="flex-1 py-3 text-sm">
            Segnalibri
          </button>
          <button type="button" onClick={() => setPanel("reminders")} className="flex-1 py-3 text-sm">
            Promemoria
          </button>
          {space && (
            <button type="button" onClick={() => setPanel("members")} className="flex-1 py-3 text-sm">
              Gente
            </button>
          )}
        </nav>
      </div>

      {threadRoot && channel && (
        <ThreadPanel
          root={threadRoot}
          channelName={channel.name}
          onClose={() => {
            setThreadRoot(null);
            void api.thread(threadRoot.id).catch(() => undefined);
          }}
        />
      )}
      {panel === "members" && space && <MembersPanel space={space} onClose={() => setPanel(null)} />}
      {panel === "bookmarks" && <BookmarksPanel onClose={() => setPanel(null)} />}
      {panel === "reminders" && (
        <RemindersPanel
          onClose={() => setPanel(null)}
          onGoto={(target) => {
            setVoiceChannelId(null);
            void openChannel(target);
          }}
        />
      )}
      {panel === "new-space" && (
        <NewSpaceModal
          onClose={() => setPanel(null)}
          onCreated={async (created) => {
            await queryClient.invalidateQueries({ queryKey: ["spaces"] });
            setSpaceId(created.id);
            setPanel(null);
          }}
        />
      )}
      {panel === "new-channel" && space && (
        <NewChannelModal
          spaceId={space.id}
          onClose={() => setPanel(null)}
          onCreated={async (created) => {
            await queryClient.invalidateQueries({ queryKey: ["space", space.id] });
            if (created.kind === "text") {
              await openChannel(created.id);
            } else {
              setVoiceChannelId(created.id);
            }
            setPanel(null);
          }}
        />
      )}
    </div>
  );
}

function EmptySquare({ spaceName, onOpenMembers }: { spaceName?: string; onOpenMembers: () => void }) {
  return (
    <div className="flex min-h-0 flex-1 flex-col items-center justify-center gap-3 p-8 text-center">
      <p className="serif text-2xl">{spaceName ? `Benvenuto in ${spaceName}` : "Nessuna Orbita, per ora"}</p>
      <p className="max-w-sm text-sm text-notte-500">
        {spaceName
          ? "Scegli un Flusso a sinistra, o siediti a una Tavola per parlare a voce."
          : "Crea la tua Orbita dal pulsante ＋, o entra con un codice invito dalla home."}
      </p>
      {spaceName && (
        <button type="button" onClick={onOpenMembers} className="rounded-full bg-piazza-100 px-4 py-1.5 text-sm">
          chi c'è in piazza
        </button>
      )}
    </div>
  );
}

function NewSpaceModal({ onClose, onCreated }: { onClose: () => void; onCreated: (space: { id: string }) => void }) {
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  return (
    <Modal title="Fonda una nuova Orbita" onClose={onClose}>
      <form
        onSubmit={async (event) => {
          event.preventDefault();
          setBusy(true);
          setError(null);
          try {
            onCreated(await api.createSpace({ name, description }));
          } catch (err) {
            setError(err instanceof Error ? err.message : "Creazione fallita");
          } finally {
            setBusy(false);
          }
        }}
        className="grid gap-3"
      >
        <Field label="Nome">
          <input
            required
            value={name}
            onChange={(event) => setName(event.target.value)}
            className={inputClass}
            placeholder="es. Circolo dello scalino"
          />
        </Field>
        <Field label="Di cosa si parla">
          <input
            value={description}
            onChange={(event) => setDescription(event.target.value)}
            className={inputClass}
            placeholder="una riga basta"
          />
        </Field>
        {error && <p className="text-sm text-terracotta-700">{error}</p>}
        <button type="submit" disabled={busy} className="rounded-xl bg-terracotta-600 py-2.5 text-white disabled:opacity-50">
          Fonda
        </button>
      </form>
    </Modal>
  );
}

function NewChannelModal({
  spaceId,
  onClose,
  onCreated,
}: {
  spaceId: string;
  onClose: () => void;
  onCreated: (channel: { id: string; kind: "text" | "voice" }) => void;
}) {
  const [name, setName] = useState("");
  const [kind, setKind] = useState<"text" | "voice">("text");
  const [topic, setTopic] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  return (
    <Modal title="Apri un nuovo Flusso" onClose={onClose}>
      <form
        onSubmit={async (event) => {
          event.preventDefault();
          setBusy(true);
          setError(null);
          try {
            onCreated(await api.createChannel(spaceId, { name, kind, topic }));
          } catch (err) {
            setError(err instanceof Error ? err.message : "Creazione fallita");
          } finally {
            setBusy(false);
          }
        }}
        className="grid gap-3"
      >
        <div className="flex rounded-full bg-piazza-100 p-1 text-sm">
          {(["text", "voice"] as const).map((value) => (
            <button
              key={value}
              type="button"
              onClick={() => setKind(value)}
              className={`flex-1 rounded-full py-1.5 ${kind === value ? "bg-white shadow-sm" : ""}`}
            >
              {value === "text" ? "Flusso testuale" : "Tavola vocale"}
            </button>
          ))}
        </div>
        <Field label="Nome">
          <input required value={name} onChange={(event) => setName(event.target.value)} className={inputClass} placeholder="es. annunci" />
        </Field>
        {kind === "text" && (
          <Field label="Motto del Flusso">
            <input
              value={topic}
              onChange={(event) => setTopic(event.target.value)}
              className={inputClass}
              placeholder="una frase che lo spiega"
            />
          </Field>
        )}
        {error && <p className="text-sm text-terracotta-700">{error}</p>}
        <button type="submit" disabled={busy} className="rounded-xl bg-terracotta-600 py-2.5 text-white disabled:opacity-50">
          Apri
        </button>
      </form>
    </Modal>
  );
}
