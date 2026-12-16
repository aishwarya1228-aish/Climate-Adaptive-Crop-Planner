import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { Leaf } from "lucide-react";
import { useAuth } from "../auth/AuthContext.jsx";
import { useI18n } from "../i18n/index.jsx";

export default function AuthPage() {
  const { login, register } = useAuth();
  const { t, isTamil } = useI18n();
  const navigate = useNavigate();
  const [mode, setMode] = useState("signin");
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);

  async function onSubmit(event) {
    event.preventDefault();
    setError(null);
    setBusy(true);
    const form = new FormData(event.target);
    const payload = {
      email: form.get("email"),
      password: form.get("password"),
    };
    try {
      if (mode === "register") payload.full_name = form.get("full_name");
      await (mode === "register" ? register(payload) : login(payload.email, payload.password));
      navigate("/app");
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className={`min-h-screen grid place-items-center px-4 bg-ivory ${isTamil ? "ta" : ""}`}>
      <div className="w-full max-w-md">
        <div className="flex items-center gap-2 justify-center mb-6">
          <Leaf className="w-8 h-8 text-forest" aria-hidden="true" />
          <div className="text-center">
            <h1 className="font-heading text-2xl font-bold text-forest">{t("common.appName")}</h1>
            <p className="text-sm text-charcoal/70">{t("common.tagline")}</p>
          </div>
        </div>
        <form onSubmit={onSubmit} className="bg-white border border-stone rounded-xl shadow-sm p-6 space-y-4"
          aria-label={mode === "signin" ? t("auth.signInTitle") : t("auth.registerTitle")}>
          <h2 className="font-heading font-semibold text-forest">
            {mode === "signin" ? t("auth.signInTitle") : t("auth.registerTitle")}
          </h2>

          {mode === "register" && (
            <div>
              <label htmlFor="full_name" className="block text-sm font-medium mb-1">{t("auth.fullName")}</label>
              <input id="full_name" name="full_name" required minLength={2}
                className="w-full border border-stone rounded-lg px-3 py-2" />
            </div>
          )}
          <div>
            <label htmlFor="email" className="block text-sm font-medium mb-1">{t("auth.email")}</label>
            <input id="email" name="email" type="email" required autoComplete="email"
              className="w-full border border-stone rounded-lg px-3 py-2" />
          </div>
          <div>
            <label htmlFor="password" className="block text-sm font-medium mb-1">{t("auth.password")}</label>
            <input id="password" name="password" type="password" required minLength={8}
              autoComplete={mode === "signin" ? "current-password" : "new-password"}
              className="w-full border border-stone rounded-lg px-3 py-2" />
            <p className="text-xs text-charcoal/60 mt-1">{t("auth.passwordHint")}</p>
          </div>

          {error && <p role="alert" className="text-sm text-red-700 bg-red-50 border border-red-200 rounded p-2">{error}</p>}

          <button type="submit" disabled={busy}
            className="w-full bg-forest hover:bg-botanical text-ivory font-medium rounded-lg px-4 py-2.5 disabled:opacity-60">
            {busy ? t("common.loading") : mode === "signin" ? t("auth.signIn") : t("auth.createAccount")}
          </button>
          <button type="button" onClick={() => setMode(mode === "signin" ? "register" : "signin")}
            className="w-full text-sm text-forest underline">
            {mode === "signin" ? t("auth.noAccount") : t("auth.haveAccount")}
          </button>
        </form>
        <p className="text-center text-xs text-charcoal/50 mt-4">{t("weather.attribution")}</p>
      </div>
    </div>
  );
}
