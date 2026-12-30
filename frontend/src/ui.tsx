import {
  AlertTriangle,
  Check,
  CircleCheck,
  Copy,
  Info,
  Lock,
  ShieldAlert,
  Sun,
  Moon,
} from "lucide-react";
import { useEffect, useState, type ReactNode } from "react";

import { copyText } from "./utils";

type BadgeTone = "neutral" | "amber" | "ok" | "danger" | "muted";

export function Badge({ tone = "neutral", children }: { tone?: BadgeTone; children: ReactNode }) {
  return <span className={`badge badge-${tone}`}>{children}</span>;
}

type NoticeTone = "info" | "warning" | "danger" | "ok" | "proposal";

const NOTICE_ICONS = {
  info: Info,
  warning: AlertTriangle,
  danger: AlertTriangle,
  ok: CircleCheck,
  proposal: ShieldAlert,
} as const;

export function Notice({
  tone = "info",
  title,
  children,
}: {
  tone?: NoticeTone;
  title?: string;
  children?: ReactNode;
}) {
  const Icon = NOTICE_ICONS[tone];
  return (
    <div className={`notice notice-${tone}`} role={tone === "danger" ? "alert" : "note"}>
      <Icon size={16} aria-hidden="true" />
      <div>
        {title !== undefined && <p className="notice-title">{title}</p>}
        {children !== undefined && <div className="notice-body">{children}</div>}
      </div>
    </div>
  );
}

export function Metric({
  label,
  value,
  hint,
  mono = false,
}: {
  label: string;
  value: string;
  hint?: string;
  mono?: boolean;
}) {
  return (
    <div className="metric">
      <span className="metric-label">{label}</span>
      <span className={`metric-value${mono ? " metric-mono" : ""}`}>{value}</span>
      {hint !== undefined && <span className="metric-hint">{hint}</span>}
    </div>
  );
}

export function CopyButton({ value, label = "Copy" }: { value: string; label?: string }) {
  const [copied, setCopied] = useState(false);

  const handleCopy = async () => {
    const ok = await copyText(value);
    setCopied(ok);
    if (ok) {
      window.setTimeout(() => setCopied(false), 1600);
    }
  };

  return (
    <button type="button" className="copy-button" onClick={handleCopy} title={`Copy ${label}`}>
      {copied ? <Check size={13} aria-hidden="true" /> : <Copy size={13} aria-hidden="true" />}
      <span>{copied ? "Copied" : label}</span>
    </button>
  );
}

export function ErrorBox({ failure }: { failure: { status: number; message: string } | null }) {
  if (failure === null) {
    return null;
  }
  const statusText = failure.status === 0 ? "Request failed" : `HTTP ${failure.status}`;
  return (
    <Notice tone="danger" title={statusText}>
      <p>{failure.message}</p>
    </Notice>
  );
}

export function Spinner({ label = "Working" }: { label?: string }) {
  return (
    <span className="spinner" role="status" aria-label={label}>
      <span className="visually-hidden">{label}</span>
    </span>
  );
}

export function EmptyState({ title, children }: { title: string; children?: ReactNode }) {
  return (
    <div className="empty-state">
      <p className="empty-title">{title}</p>
      {children !== undefined && <div className="empty-body">{children}</div>}
    </div>
  );
}

export function LockedPanel({ children }: { children: ReactNode }) {
  return (
    <div className="locked-panel">
      <Lock size={18} aria-hidden="true" />
      <div>
        <p className="locked-title">Locked</p>
        <div className="locked-body">{children}</div>
      </div>
    </div>
  );
}

export function Stage({
  number,
  title,
  subtitle,
  badge,
  children,
}: {
  number: 1 | 2 | 3 | 4;
  title: string;
  subtitle: string;
  badge?: ReactNode;
  children: ReactNode;
}) {
  return (
    <section className="stage" aria-labelledby={`stage-${number}-title`}>
      <header className="stage-header">
        <span className="stage-number" aria-hidden="true">
          {String(number).padStart(2, "0")}
        </span>
        <div className="stage-heading">
          <h2 id={`stage-${number}-title`}>{title}</h2>
          <p>{subtitle}</p>
        </div>
        {badge !== undefined && <div className="stage-badge">{badge}</div>}
      </header>
      <div className="stage-body">{children}</div>
    </section>
  );
}

type Theme = "light" | "dark";

function readTheme(): Theme {
  return document.documentElement.dataset.theme === "dark" ? "dark" : "light";
}

export function ThemeToggle() {
  const [theme, setTheme] = useState<Theme>(readTheme);

  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    try {
      window.localStorage.setItem("amr-theme", theme);
    } catch {
      // Storage can be unavailable in private contexts; the theme still applies.
    }
  }, [theme]);

  const toggle = () => setTheme((current) => (current === "dark" ? "light" : "dark"));

  return (
    <button
      type="button"
      className="icon-button"
      onClick={toggle}
      aria-label={`Switch to ${theme === "dark" ? "light" : "dark"} theme`}
      title="Toggle theme"
    >
      {theme === "dark" ? <Sun size={16} aria-hidden="true" /> : <Moon size={16} aria-hidden="true" />}
    </button>
  );
}