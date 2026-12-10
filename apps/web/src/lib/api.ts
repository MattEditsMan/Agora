/**
 * Typed REST client for the Agora API. Every call is same-origin `/api` with cookies.
 */

export interface Me {
  id: string;
  username: string;
  display_name: string;
  accent: string;
}

export interface UserView {
  id: string;
  username: string;
  display_name: string;
  accent: string;
}

export interface ChannelView {
  id: string;
  name: string;
  kind: "text" | "voice";
  topic: string;
  slowmode: number;
  position?: number;
}

export interface MessageView {
  id: string;
  channel_id: string;
  author: UserView | null;
  body: string;
  thread_root_id: string | null;
  replies: number;
  created_at: string;
  edited_at: string | null;
  deleted: boolean;
}

export interface MemberView {
  user: UserView;
  role: "owner" | "mod" | "member";
  banned: boolean;
  joined_at: string;
}

export interface SpaceSummary {
  id: string;
  name: string;
  description: string;
  join_code: string;
  role: "owner" | "mod" | "member";
  owner: UserView | null;
  created_at: string;
}

export interface SpaceDetail {
  id: string;
  name: string;
  description: string;
  join_code: string;
  my_role: "owner" | "mod" | "member";
  channels: ChannelView[];
  members: MemberView[];
}

export interface BookmarkView {
  bookmark_id: string;
  saved_at: string;
  message: MessageView;
}

export interface ReminderView {
  id: string;
  body: string;
  due_at: string;
  channel_id: string | null;
  message_id: string | null;
  delivered: boolean;
  created_at: string;
}

export class ApiError extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

async function call<T>(method: string, path: string, body?: unknown): Promise<T> {
  const res = await fetch(`/api${path}`, {
    method,
    credentials: "include",
    headers: body !== undefined ? { "content-type": "application/json" } : undefined,
    body: body !== undefined ? JSON.stringify(body) : undefined,
  });
  if (!res.ok) {
    let message = `Errore ${res.status}`;
    try {
      const detail = (await res.json()) as { detail?: unknown };
      if (typeof detail.detail === "string") message = detail.detail;
    } catch {
      // keep the status-message fallback
    }
    throw new ApiError(res.status, message);
  }
  return (await res.json()) as T;
}

export const api = {
  signup: (payload: { username: string; display_name: string; password: string }) =>
    call<Me>("POST", "/auth/signup", payload),
  login: (payload: { username: string; password: string }) => call<Me>("POST", "/auth/login", payload),
  logout: () => call<{ ok: boolean }>("POST", "/auth/logout"),
  me: () => call<Me>("GET", "/auth/me"),

  spaces: () => call<SpaceSummary[]>("GET", "/v1/spaces"),
  createSpace: (payload: { name: string; description: string }) => call<SpaceSummary>("POST", "/v1/spaces", payload),
  space: (spaceId: string) => call<SpaceDetail>("GET", `/v1/spaces/${spaceId}`),
  deleteSpace: (spaceId: string) => call<{ ok: boolean }>("DELETE", `/v1/spaces/${spaceId}`),
  join: (code: string) => call<{ space_id: string; name: string }>("POST", "/v1/join", { code }),

  createChannel: (spaceId: string, payload: { name: string; kind: "text" | "voice"; topic?: string }) =>
    call<ChannelView>("POST", `/v1/spaces/${spaceId}/channels`, payload),
  updateChannel: (spaceId: string, channelId: string, payload: { name?: string; topic?: string; slowmode?: number }) =>
    call<ChannelView>("PATCH", `/v1/spaces/${spaceId}/channels/${channelId}`, payload),
  deleteChannel: (spaceId: string, channelId: string) =>
    call<{ ok: boolean }>("DELETE", `/v1/spaces/${spaceId}/channels/${channelId}`),

  messages: (channelId: string, before?: string) =>
    call<MessageView[]>(
      "GET",
      `/v1/channels/${channelId}/messages${before ? `?before=${encodeURIComponent(before)}` : ""}`
    ),
  send: (channelId: string, payload: { body: string; thread_root_id?: string | null }) =>
    call<MessageView>("POST", `/v1/channels/${channelId}/messages`, payload),
  thread: (messageId: string) => call<MessageView[]>("GET", `/v1/messages/${messageId}/thread`),
  editMessage: (messageId: string, body: string) => call<MessageView>("PATCH", `/v1/messages/${messageId}`, { body }),
  deleteMessage: (messageId: string) => call<{ ok: boolean }>("DELETE", `/v1/messages/${messageId}`),

  bookmarks: () => call<BookmarkView[]>("GET", "/v1/bookmarks"),
  bookmark: (messageId: string) => call<{ bookmark_id: string }>("POST", "/v1/bookmarks", { message_id: messageId }),
  unbookmark: (messageId: string) => call<{ ok: boolean }>("DELETE", `/v1/bookmarks/${messageId}`),

  reminders: () => call<ReminderView[]>("GET", "/v1/reminders"),
  addReminder: (payload: {
    body: string;
    due_at: string;
    channel_id?: string | null;
    message_id?: string | null;
  }) => call<ReminderView>("POST", "/v1/reminders", payload),
  removeReminder: (reminderId: string) => call<{ ok: boolean }>("DELETE", `/v1/reminders/${reminderId}`),

  setRole: (spaceId: string, userId: string, role: "mod" | "member") =>
    call<{ user_id: string; role: string }>("PATCH", `/v1/spaces/${spaceId}/members/${userId}`, { role }),
  expel: (spaceId: string, userId: string, ban: boolean) =>
    call<{ user_id: string; banned: boolean }>(
      "DELETE",
      `/v1/spaces/${spaceId}/members/${userId}${ban ? "?ban=true" : ""}`
    ),
};
