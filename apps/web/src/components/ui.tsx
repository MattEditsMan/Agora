import type { ReactNode } from "react";

const PALETTE = [
  "bg-terracotta-600",
  "bg-piazza-600",
  "bg-emerald-700",
  "bg-sky-700",
  "bg-amber-600",
  "bg-rose-700",
  "bg-indigo-700",
];

export function colorOf(id: string): string {
  let hash = 0;
  for (let index = 0; index < id.length; index += 1) {
    hash = (hash * 31 + id.charCodeAt(index)) >>> 0;
  }
  return PALETTE[hash % PALETTE.length] ?? "bg-terracotta-600";
}

export function initialOf(user: { display_name?: string; username?: string } | null | undefined): string {
  const name = user?.display_name || user?.username || "?";
  return name.trim().charAt(0).toLocaleUpperCase("it-IT") || "?";
}

export function Avatar({
  user,
  size = "md",
  ring = false,
}: {
  user: { id: string; display_name?: string } | null;
  size?: "sm" | "md" | "lg";
  ring?: boolean;
}) {
  const dimension = size === "lg" ? "h-12 w-12 text-lg" : size === "sm" ? "h-6 w-6 text-[11px]" : "h-9 w-9 text-sm";
  return (
    <span
      className={`inline-flex shrink-0 items-center justify-center rounded-full font-semibold text-white ${dimension} ${
        ring ? "ring-2 ring-terracotta-500 ring-offset-2 ring-offset-piazza-50" : ""
      } ${colorOf(user?.id ?? "?")}`}
    >
      {initialOf(user as { display_name?: string; username?: string })}
    </span>
  );
}

export function Modal({ title, onClose, children }: { title: string; onClose: () => void; children: ReactNode }) {
  return (
    <div
      className="fixed inset-0 z-50 flex items-end justify-center bg-notte-900/40 p-4 backdrop-blur-sm sm:items-center"
      onClick={onClose}
      role="presentation"
    >
      <div
        className="w-full max-w-md rounded-3xl bg-white p-6 shadow-xl"
        onClick={(event) => event.stopPropagation()}
        role="dialog"
        aria-label={title}
      >
        <h2 className="serif mb-4 text-xl">{title}</h2>
        {children}
      </div>
    </div>
  );
}

export function Field({ label, children }: { label: string; children: ReactNode }) {
  return (
    <label className="grid gap-1 text-sm">
      <span className="text-notte-500">{label}</span>
      {children}
    </label>
  );
}

export const inputClass =
  "rounded-xl border border-piazza-200 bg-white px-4 py-2.5 outline-none focus:border-terracotta-500";

export function timeOf(iso: string): string {
  return new Date(iso).toLocaleTimeString("it-IT", { hour: "2-digit", minute: "2-digit" });
}

export function dayOf(iso: string): string {
  const date = new Date(iso);
  const today = new Date();
  const yesterday = new Date(today);
  yesterday.setDate(today.getDate() - 1);
  if (date.toDateString() === today.toDateString()) return "Oggi";
  if (date.toDateString() === yesterday.toDateString()) return "Ieri";
  return date.toLocaleDateString("it-IT", { day: "numeric", month: "long", year: "numeric" });
}
