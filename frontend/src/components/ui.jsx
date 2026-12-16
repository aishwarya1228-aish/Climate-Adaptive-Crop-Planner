import { AlertTriangle, CheckCircle2, Inbox } from "lucide-react";

export function Card({ title, subtitle, actions, children, className = "" }) {
  return (
    <section className={`bg-white border border-stone rounded-xl shadow-sm ${className}`}>
      {(title || actions) && (
        <header className="flex items-start justify-between gap-3 px-4 pt-4">
          <div>
            {title && <h2 className="font-heading font-semibold text-forest">{title}</h2>}
            {subtitle && <p className="text-sm text-charcoal/70 mt-0.5">{subtitle}</p>}
          </div>
          {actions}
        </header>
      )}
      <div className="p-4">{children}</div>
    </section>
  );
}

export function SectionTitle({ children }) {
  return <h1 className="font-heading text-xl font-semibold text-forest mb-1">{children}</h1>;
}

export function PageSubtitle({ children }) {
  return <p className="text-charcoal/70 text-sm mb-4">{children}</p>;
}

export function Badge({ tone = "sage", children }) {
  const tones = {
    sage: "bg-sage/30 text-forest",
    gold: "bg-gold/25 text-forest",
    olive: "bg-olive/20 text-forest",
    red: "bg-red-100 text-red-800",
    amber: "bg-amber-100 text-amber-800",
    stone: "bg-stone text-charcoal",
  };
  return <span className={`inline-block rounded-full px-2.5 py-0.5 text-xs font-medium ${tones[tone]}`}>{children}</span>;
}

export function StatTile({ label, value, hint }) {
  return (
    <div className="bg-white border border-stone rounded-xl p-4">
      <p className="text-xs uppercase tracking-wide text-charcoal/60">{label}</p>
      <p className="font-heading text-2xl font-semibold text-forest mt-1">{value}</p>
      {hint && <p className="text-xs text-charcoal/60 mt-1">{hint}</p>}
    </div>
  );
}

export function SkeletonBlock({ lines = 3, className = "" }) {
  return (
    <div className={`animate-pulse space-y-2 ${className}`} aria-busy="true" aria-label="loading">
      {Array.from({ length: lines }).map((_, i) => (
        <div key={i} className="h-4 bg-stone rounded w-full" style={{ width: `${100 - i * 12}%` }} />
      ))}
    </div>
  );
}

export function EmptyState({ message }) {
  return (
    <div className="flex flex-col items-center justify-center text-center text-charcoal/60 py-8 gap-2">
      <Inbox className="w-8 h-8 text-sage" aria-hidden="true" />
      <p className="text-sm">{message}</p>
    </div>
  );
}

export function ErrorState({ message, onRetry, retryLabel }) {
  return (
    <div role="alert" className="flex flex-col items-start gap-2 text-red-800 bg-red-50 border border-red-200 rounded-lg p-3">
      <div className="flex items-center gap-2">
        <AlertTriangle className="w-4 h-4" aria-hidden="true" />
        <p className="text-sm">{message}</p>
      </div>
      {onRetry && (
        <button type="button" onClick={onRetry}
          className="text-sm underline text-forest focus-visible:outline">
          {retryLabel || "Retry"}
        </button>
      )}
    </div>
  );
}

export function ScoreBar({ score }) {
  const pct = Math.max(0, Math.min(100, Number(score) || 0));
  const color = pct >= 75 ? "bg-forest" : pct >= 55 ? "bg-olive" : pct >= 35 ? "bg-gold" : "bg-red-400";
  return (
    <div className="w-full bg-stone rounded-full h-2.5" role="img" aria-label={`Suitability score ${pct} of 100`}>
      <div className={`h-2.5 rounded-full ${color}`} style={{ width: `${pct}%` }} />
    </div>
  );
}

export function FactorRow({ factor }) {
  const icon = factor.status === "positive"
    ? <CheckCircle2 className="w-4 h-4 text-forest shrink-0" aria-hidden="true" />
    : factor.status === "limiting"
      ? <AlertTriangle className="w-4 h-4 text-gold shrink-0" aria-hidden="true" />
      : <Inbox className="w-4 h-4 text-charcoal/50 shrink-0" aria-hidden="true" />;
  return (
    <li className="flex items-start gap-2 text-sm">
      {icon}
      <div>
        <span className="font-medium">{factor.factor}: </span>
        <span className="text-charcoal/80">{factor.detail}</span>
      </div>
    </li>
  );
}
