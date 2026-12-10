import { useState } from "react";

import type { MessageView, SpaceDetail } from "../lib/api";
import { api } from "../lib/api";
import { Avatar, inputClass, Modal } from "./ui";

export function MembersPanel({ space, onClose }: { space: SpaceDetail; onClose: () => void }) {
  const isOwner = space.my_role === "owner";
  const isMod = space.my_role !== "member";

  const act = async (fn: () => Promise<unknown>) => {
    await fn();
    onClose();
  };

  return (
    <Modal title={`Gente di ${space.name}`} onClose={onClose}>
      <ul className="ago-scroll grid max-h-96 gap-2 overflow-y-auto pr-1">
        {space.members.map((member) => (
          <li key={member.user.id} className="flex items-center gap-3 rounded-2xl bg-piazza-50 px-3 py-2">
            <Avatar user={member.user} size="sm" />
            <div className="min-w-0 flex-1">
              <p className="truncate text-sm font-medium">{member.user.display_name}</p>
              <p className="text-xs text-piazza-500">
                {member.role === "owner" ? "fondatore" : member.role === "mod" ? "guardiano" : "ospite"}
                {member.banned ? " · espulso" : ""}
              </p>
            </div>
            {isOwner && member.role !== "owner" && (
              <button
                type="button"
                onClick={() => act(() => api.setRole(space.id, member.user.id, member.role === "mod" ? "member" : "mod"))}
                className="text-xs text-terracotta-700 underline"
              >
                {member.role === "mod" ? "degrada" : "promuovi"}
              </button>
            )}
            {isMod && member.role === "member" && (
              <>
                <button
                  type="button"
                  onClick={() => act(() => api.expel(space.id, member.user.id, false))}
                  className="text-xs text-terracotta-700 underline"
                >
                  espelli
                </button>
                {isOwner && (
                  <button
                    type="button"
                    onClick={() => act(() => api.expel(space.id, member.user.id, true))}
                    className="text-xs text-terracotta-700 underline"
                  >
                    banna
                  </button>
                )}
              </>
            )}
          </li>
        ))}
      </ul>
      <div className="mt-4 rounded-2xl border border-dashed border-piazza-300 p-3 text-center">
        <p className="mb-1 text-xs text-notte-500">Codice invito</p>
        <p className="select-all font-mono text-lg tracking-widest">{space.join_code}</p>
      </div>
    </Modal>
  );
}

export function BookmarksPanel({ onClose }: { onClose: () => void }) {
  const [rows, setRows] = useState<MessageView[] | null>(null);

  if (rows === null) {
    api
      .bookmarks()
      .then((bookmarks) => setRows(bookmarks.map((bookmark) => bookmark.message)))
      .catch(() => setRows([]));
  }

  return (
    <Modal title="I tuoi Segnalibri" onClose={onClose}>
      {rows === null ? (
        <p className="text-sm text-piazza-500">Ripescaggio…</p>
      ) : rows.length === 0 ? (
        <p className="text-sm text-piazza-500">Nessun segnalibro: passa sopra un messaggio e premi ★.</p>
      ) : (
        <ul className="ago-scroll grid max-h-96 gap-2 overflow-y-auto pr-1">
          {rows.map((message) => (
            <li key={message.id} className="rounded-2xl bg-piazza-50 px-3 py-2 text-sm">
              <p className="text-xs text-piazza-500">{message.author?.display_name}</p>
              <p className="break-words">{message.body}</p>
              <button
                type="button"
                onClick={async () => {
                  await api.unbookmark(message.id);
                  setRows(rows.filter((row) => row.id !== message.id));
                }}
                className="mt-1 text-xs text-terracotta-700 underline"
              >
                togli
              </button>
            </li>
          ))}
        </ul>
      )}
    </Modal>
  );
}

export function RemindersPanel({
  onClose,
  onGoto,
}: {
  onClose: () => void;
  onGoto?: (channelId: string) => void;
}) {
  const [rows, setRows] = useState<
    { id: string; body: string; due_at: string; channel_id: string | null }[] | null
  >(null);
  const [body, setBody] = useState("");
  const [when, setWhen] = useState("");

  if (rows === null) {
    api
      .reminders()
      .then((reminders) => setRows(reminders.filter((reminder) => !reminder.delivered)))
      .catch(() => setRows([]));
  }

  const add = async (event: React.FormEvent) => {
    event.preventDefault();
    if (!body.trim() || !when) return;
    const created = await api.addReminder({ body: body.trim(), due_at: new Date(when).toISOString() });
    setRows([...(rows ?? []), created]);
    setBody("");
    setWhen("");
  };

  return (
    <Modal title="Promemoria" onClose={onClose}>
      <ul className="ago-scroll mb-4 grid max-h-64 gap-2 overflow-y-auto pr-1">
        {(rows ?? []).map((reminder) => (
          <li key={reminder.id} className="flex items-center gap-2 rounded-2xl bg-piazza-50 px-3 py-2 text-sm">
            <div className="min-w-0 flex-1">
              <p className="truncate">{reminder.body}</p>
              <p className="text-xs text-piazza-500">
                {new Date(reminder.due_at).toLocaleString("it-IT", {
                  day: "numeric",
                  month: "short",
                  hour: "2-digit",
                  minute: "2-digit",
                })}
              </p>
            </div>
            {reminder.channel_id && onGoto && (
              <button
                type="button"
                onClick={() => {
                  onGoto(reminder.channel_id as string);
                  onClose();
                }}
                className="text-xs text-terracotta-700 underline"
              >
                vai
              </button>
            )}
            <button
              type="button"
              onClick={async () => {
                await api.removeReminder(reminder.id);
                setRows((current) => (current ?? []).filter((row) => row.id !== reminder.id));
              }}
              className="text-xs text-terracotta-700 underline"
            >
              annulla
            </button>
          </li>
        ))}
        {rows !== null && rows.length === 0 && (
          <li className="text-sm text-piazza-500">Nessun promemoria in attesa.</li>
        )}
      </ul>
      <form onSubmit={add} className="grid gap-2">
        <input
          value={body}
          onChange={(event) => setBody(event.target.value)}
          placeholder="Cosa non devi dimenticare?"
          className={inputClass}
        />
        <input type="datetime-local" value={when} onChange={(event) => setWhen(event.target.value)} className={inputClass} />
        <button
          type="submit"
          disabled={!body.trim() || !when}
          className="rounded-xl bg-terracotta-600 py-2 text-white disabled:opacity-40"
        >
          Fissane uno
        </button>
      </form>
    </Modal>
  );
}
