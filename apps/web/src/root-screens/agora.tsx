import { useQueryClient } from "@tanstack/react-query";
import { useNavigate } from "@tanstack/react-router";
import { useState } from "react";

import { api, ApiError } from "../lib/api";
import type { RootScreens, RootTexts, StarterScreenProps } from "../root-screens";

const ITALIAN: RootTexts = {
  lang: "it",
  dir: "ltr",
  missingChunkTitle: "L'app è stata aggiornata",
  missingChunk:
    "Questa pagina non si è caricata, probabilmente perché l'app è stata aggiornata. Ricarica per avere l'ultima versione.",
  reload: "Ricarica",
  errorTitle: "Qualcosa è andato storto",
  errorDescription:
    "Questa pagina ha incontrato un problema inatteso. Riprova, o torna tra un momento.",
  retry: "Riprova",
  errorDetails: "Dettagli",
  notFound: "Pagina non trovata",
  notFoundDescription: "Qui non c'è niente.",
  home: "Torna all'inizio",
  starterEyebrow: "Per iniziare",
  starterHint: ({ file, directory }) => (
    <>
      Modifica {file}, o aggiungi una rotta in {directory}.
    </>
  ),
};

type Mode = "login" | "signup";

/** The piazza: Agora's front door, with auth and the join-by-code box. */
const Landing = ({ appName }: StarterScreenProps) => {
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const [mode, setMode] = useState<Mode>("login");
  const [username, setUsername] = useState("");
  const [displayName, setDisplayName] = useState("");
  const [password, setPassword] = useState("");
  const [joinCode, setJoinCode] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const submit = async (event: React.FormEvent) => {
    event.preventDefault();
    setError(null);
    setBusy(true);
    try {
      if (mode === "signup") {
        await api.signup({
          username: username.toLowerCase(),
          display_name: displayName || username,
          password,
        });
      } else {
        await api.login({ username: username.toLowerCase(), password });
      }
      await queryClient.invalidateQueries();
      await navigate({ to: "/app" });
    } catch (err) {
      setError(
        err instanceof ApiError ? err.message : "Qualcosa è andato storto, riprova"
      );
    } finally {
      setBusy(false);
    }
  };

  return (
    <main className="grid min-h-full lg:grid-cols-[1.1fr_1fr]">
      <section className="relative hidden flex-col justify-between overflow-hidden bg-notte-800 p-12 text-piazza-100 lg:flex">
        <div className="serif text-2xl tracking-wide">
          {appName}
          <span className="text-terracotta-400">.</span>
        </div>
        <div className="max-w-md">
          <h1 className="serif text-5xl leading-tight">
            La piazza dove le conversazioni restano{" "}
            <em className="text-terracotta-300">in fila</em>.
          </h1>
          <p className="mt-6 text-lg text-piazza-200">
            Orbite invece di server. Fili invece di caos. Tavole dove ti siedi e
            parli. Promemoria e segnalibri che ti seguono. Niente scroll infinito.
          </p>
        </div>
        <ul className="grid gap-2 text-sm text-piazza-300">
          <li>— Flussi testuali che si dividono in fili, non in sub-caos</li>
          <li>— Tavole vocali: entri, parli, esci</li>
          <li>— Ogni messaggio può diventare promemoria</li>
        </ul>
      </section>

      <section className="flex items-center justify-center p-6">
        <div className="w-full max-w-sm">
          <div className="serif mb-8 text-center text-3xl lg:hidden">
            {appName}
            <span className="text-terracotta-600">.</span>
          </div>
          <div className="mb-6 flex rounded-full bg-piazza-100 p-1 text-sm">
            {(["login", "signup"] as Mode[]).map((value) => (
              <button
                key={value}
                type="button"
                onClick={() => {
                  setMode(value);
                  setError(null);
                }}
                className={`flex-1 rounded-full py-2 transition ${
                  mode === value
                    ? "bg-notte-800 text-piazza-50"
                    : "text-notte-500 hover:text-notte-800"
                }`}
              >
                {value === "login" ? "Entra" : "Crea l'account"}
              </button>
            ))}
          </div>

          <form onSubmit={submit} className="grid gap-4">
            <label className="grid gap-1 text-sm">
              <span className="text-notte-500">Nome utente</span>
              <input
                required
                value={username}
                onChange={(event) => setUsername(event.target.value)}
                autoComplete="username"
                placeholder="paolo"
                className="rounded-xl border border-piazza-200 bg-white px-4 py-2.5 outline-none focus:border-terracotta-500"
              />
            </label>
            {mode === "signup" && (
              <label className="grid gap-1 text-sm">
                <span className="text-notte-500">Come ti chiamano</span>
                <input
                  value={displayName}
                  onChange={(event) => setDisplayName(event.target.value)}
                  placeholder="Paolo Rossi"
                  className="rounded-xl border border-piazza-200 bg-white px-4 py-2.5 outline-none focus:border-terracotta-500"
                />
              </label>
            )}
            <label className="grid gap-1 text-sm">
              <span className="text-notte-500">Password</span>
              <input
                required
                type="password"
                value={password}
                onChange={(event) => setPassword(event.target.value)}
                autoComplete={mode === "signup" ? "new-password" : "current-password"}
                placeholder="almeno 8 caratteri"
                className="rounded-xl border border-piazza-200 bg-white px-4 py-2.5 outline-none focus:border-terracotta-500"
              />
            </label>
            {error && (
              <p className="rounded-xl bg-terracotta-50 px-4 py-2 text-sm text-terracotta-700">
                {error}
              </p>
            )}
            <button
              type="submit"
              disabled={busy}
              className="rounded-xl bg-terracotta-600 py-3 font-medium text-white transition hover:bg-terracotta-700 disabled:opacity-60"
            >
              {busy ? "Un attimo…" : mode === "signup" ? "Prendi posto in piazza" : "Entra"}
            </button>
          </form>

          <div className="mt-8 rounded-2xl border border-dashed border-piazza-300 p-4 text-sm">
            <p className="mb-2 text-notte-500">Hai un codice invito?</p>
            <div className="flex gap-2">
              <input
                value={joinCode}
                onChange={(event) => setJoinCode(event.target.value)}
                placeholder="es. a1b2c3"
                className="min-w-0 flex-1 rounded-xl border border-piazza-200 bg-white px-4 py-2 uppercase outline-none focus:border-terracotta-500"
              />
              <button
                type="button"
                disabled={joinCode.trim().length < 4 || busy}
                onClick={async () => {
                  setError(null);
                  setBusy(true);
                  try {
                    await api.join(joinCode.trim());
                    await queryClient.invalidateQueries();
                    await navigate({ to: "/app" });
                  } catch (err) {
                    setError(
                      err instanceof ApiError ? err.message : "Codice non valido"
                    );
                  } finally {
                    setBusy(false);
                  }
                }}
                className="rounded-xl bg-notte-800 px-4 py-2 text-piazza-50 disabled:opacity-40"
              >
                Entra
              </button>
            </div>
          </div>
        </div>
      </section>
    </main>
  );
};

const agoraRootScreens: RootScreens = {
  resolveLocale: () => "it",
  texts: () => ITALIAN,
  Starter: Landing,
};

export default agoraRootScreens;
