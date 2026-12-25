import { useEffect, useState, type ReactNode } from "react";
import {
  AlertCircle, CheckCircle2, Download,
  RefreshCw, FileJson
} from "lucide-react";

import { fetchAPI } from "../api";

export type Obj = Record<string, any>;

export const obj = (value: any): Obj =>
  value && typeof value === "object" && !Array.isArray(value)
    ? value : {};

export const arr = (value: any): Obj[] =>
  Array.isArray(value) ? value.filter(
    item => item && typeof item === "object"
  ) : [];

export const number = (value: any): number | undefined =>
  typeof value === "number" && Number.isFinite(value)
    ? value : undefined;

export const fmt = (value: any, digits = 2): string =>
  number(value) === undefined
    ? "Unavailable"
    : value.toLocaleString("en-GB", {
        maximumFractionDigits: digits
      });

export const money = (value: any): string =>
  number(value) === undefined
    ? "Unavailable"
    : new Intl.NumberFormat("en-GB", {
        style: "currency", currency: "GBP"
      }).format(value);

export const percent = (value: any, fraction = false): string =>
  number(value) === undefined
    ? "Unavailable"
    : `${(value * (fraction ? 100 : 1)).toFixed(2)}%`;

export const human = (value: string): string =>
  value.replace(/_/g, " ")
    .replace(/\b\w/g, char => char.toUpperCase());

export function useEndpoint(endpoint: string) {
  const [data, setData] = useState<any>(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const [revision, setRevision] = useState(0);

  useEffect(() => {
    const controller = new AbortController();

    setLoading(true);
    setError("");

    fetchAPI<any>(endpoint, controller.signal)
      .then(value => {
        setData(value);
        setLoading(false);
      })
      .catch(error => {
        if (error.name !== "AbortError") {
          setError(error.message);
          setLoading(false);
        }
      });

    return () => controller.abort();
  }, [endpoint, revision]);

  return {
    data, error, loading,
    refresh: () => setRevision(value => value + 1)
  };
}

export function PageHeader({
  label, title, description, children
}: {
  label: string;
  title: string;
  description: string;
  children?: ReactNode;
}) {
  return (
    <div className="module-header">
      <div>
        <span className="eyebrow">{label}</span>
        <h1>{title}</h1>
        <p>{description}</p>
      </div>
      <div className="module-actions">{children}</div>
    </div>
  );
}

export function Panel({
  title, subtitle, children
}: {
  title: string;
  subtitle?: string;
  children: ReactNode;
}) {
  return (
    <section className="panel module-panel">
      <div className="panel-heading">
        <div>
          <h2>{title}</h2>
          {subtitle && <p>{subtitle}</p>}
        </div>
      </div>
      {children}
    </section>
  );
}

export function Stat({
  label, value, detail, color = "cyan"
}: {
  label: string;
  value: string;
  detail?: string;
  color?: string;
}) {
  return (
    <article className={`module-stat ${color}`}>
      <span>{label}</span>
      <strong>{value}</strong>
      {detail && <small>{detail}</small>}
    </article>
  );
}

export function Empty({
  message = "Data unavailable in the stored report."
}: {
  message?: string;
}) {
  return (
    <div className="module-empty">
      <AlertCircle size={25} />
      <p>{message}</p>
    </div>
  );
}

export function Loading() {
  return (
    <div className="module-loading">
      <RefreshCw className="spin" size={24} />
      Loading execution evidence...
    </div>
  );
}

export function ErrorState({
  error, retry
}: {
  error: string;
  retry: () => void;
}) {
  return (
    <Panel title="Unable to load module">
      <Empty message={error} />
      <button className="secondary-button" onClick={retry}>
        Retry connection
      </button>
    </Panel>
  );
}

export function Status({ value }: { value: any }) {
  const text = typeof value === "boolean"
    ? value ? "PASS" : "FAIL"
    : String(value ?? "UNKNOWN");

  const success = [
    "PASS", "PASSED", "SUCCESS", "SUCCEEDED",
    "REPAIRED", "RESOLVED", "TERMINATED",
    "DUPLICATE_SUPPRESSED"
  ].includes(text.toUpperCase());

  return (
    <span className={`status-pill ${success ? "good" : "neutral"}`}>
      {success && <CheckCircle2 size={12} />}
      {text}
    </span>
  );
}

export function downloadJSON(name: string, value: any) {
  const blob = new Blob(
    [JSON.stringify(value, null, 2)],
    { type: "application/json" }
  );

  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");

  link.href = url;
  link.download = `${name.replace(/[^a-zA-Z0-9_-]/g, "_")}.json`;

  document.body.appendChild(link);
  link.click();
  link.remove();

  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

export function DownloadButton({
  name, data
}: {
  name: string;
  data: any;
}) {
  return (
    <button className="secondary-button"
            disabled={data == null}
            onClick={() => downloadJSON(name, data)}>
      <Download size={15} /> Export JSON
    </button>
  );
}

export function JsonViewer({ data }: { data: any }) {
  return (
    <details className="json-viewer">
      <summary><FileJson size={15} /> Inspect raw evidence</summary>
      <pre>{JSON.stringify(data, null, 2)}</pre>
    </details>
  );
}

export function Checks({ data }: { data: any }) {
  const entries = Object.entries(obj(data));

  if (!entries.length) return <Empty />;

  return (
    <div className="checks-grid">
      {entries.map(([key, value]) => (
        <div className="check-item" key={key}>
          <span>{human(key)}</span>
          <Status value={value} />
        </div>
      ))}
    </div>
  );
}

export function DataTable({
  rows, columns, limit = 15
}: {
  rows: Obj[];
  columns: { key: string; label: string }[];
  limit?: number;
}) {
  const [page, setPage] = useState(0);
  const pages = Math.max(1, Math.ceil(rows.length / limit));
  const activePage = Math.min(page, pages - 1);

  if (!rows.length) return <Empty message="No matching records." />;

  return (
    <>
      <div className="table-scroll">
        <table className="data-table">
          <thead>
            <tr>
              {columns.map(column =>
                <th key={column.key}>{column.label}</th>
              )}
            </tr>
          </thead>
          <tbody>
            {rows.slice(
              activePage * limit,
              (activePage + 1) * limit
            ).map((row, index) => (
              <tr key={index}>
                {columns.map(column => {
                  const value = row[column.key];

                  return (
                    <td key={column.key}>
                      {typeof value === "boolean"
                        ? <Status value={value} />
                        : typeof value === "object" && value !== null
                          ? JSON.stringify(value)
                          : String(value ?? "-")}
                    </td>
                  );
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div className="table-pagination">
        <span>{fmt(rows.length, 0)} records</span>
        <button className="secondary-button"
                disabled={activePage === 0}
                onClick={() => setPage(activePage - 1)}>
          Previous
        </button>
        <span>{activePage + 1} / {pages}</span>
        <button className="secondary-button"
                disabled={activePage >= pages - 1}
                onClick={() => setPage(activePage + 1)}>
          Next
        </button>
      </div>
    </>
  );
}

export const tooltipStyle = {
  background: "var(--panel)",
  border: "1px solid var(--border)",
  borderRadius: 10,
  color: "var(--text)"
};

export const axisStyle = {
  fill: "var(--muted)",
  fontSize: 11
};
