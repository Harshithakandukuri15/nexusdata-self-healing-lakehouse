import { useState } from "react";
import {
  FileJson, Search, Download,
  CheckCircle2, AlertCircle
} from "lucide-react";

import {
  useEndpoint, PageHeader, Panel, Stat,
  Loading, ErrorState, Empty, Status,
  DownloadButton, JsonViewer, arr, obj, fmt, human
} from "./shared";

function ReportDetails({ name }: { name: string }) {
  const state = useEndpoint(`reports/${encodeURIComponent(name)}`);

  if (state.loading) return <Loading />;
  if (state.error) return <ErrorState error={state.error} retry={state.refresh} />;

  const report = obj(state.data);

  return (
    <div className="report-details">
      <div className="module-toolbar">
        <span>{String(report.source ?? "Unknown source")}</span>
        <DownloadButton name={name} data={report.data} />
      </div>

      {report.available
        ? <JsonViewer data={report.data} />
        : <Empty message={String(report.message ?? "Report unavailable")} />}
    </div>
  );
}

export default function Reports() {
  const state = useEndpoint("reports");
  const [search, setSearch] = useState("");
  const [selected, setSelected] = useState("");
  const [filter, setFilter] = useState("all");

  if (state.loading) return <Loading />;
  if (state.error) return <ErrorState error={state.error} retry={state.refresh} />;

  const reports = arr(state.data);
  const available = reports.filter(report => report.available).length;

  const filtered = reports.filter(report =>
    JSON.stringify(report).toLowerCase().includes(search.toLowerCase()) &&
    (
      filter === "all" ||
      (filter === "available" && report.available) ||
      (filter === "missing" && !report.available)
    )
  );

  return (
    <>
      <PageHeader
        label="REPORTS AND DATA PROVENANCE"
        title="Evidence, not assumptions."
        description="Search, inspect and export the execution reports behind NexusData."
      >
        <DownloadButton name="report-inventory" data={reports} />
      </PageHeader>

      <div className="module-stats three">
        <Stat label="Total reports" value={fmt(reports.length)} />
        <Stat label="Available" value={fmt(available)} color="green" />
        <Stat label="Unavailable"
              value={fmt(reports.length - available)} color="amber" />
      </div>

      <Panel title="Execution report library"
             subtitle="Local report inventory and source provenance">
        <div className="module-toolbar">
          <div className="report-search">
            <Search size={17} />
            <input placeholder="Search reports..."
                   value={search}
                   onChange={event => setSearch(event.target.value)} />
          </div>
          <select className="module-select"
                  aria-label="Filter report availability"
                  value={filter}
                  onChange={event => setFilter(event.target.value)}>
            <option value="all">All reports</option>
            <option value="available">Available</option>
            <option value="missing">Unavailable</option>
          </select>
        </div>

        {!filtered.length && <Empty message="No matching reports." />}

        <div className="report-list">
          {filtered.map(report => (
            <article className="report-item" key={report.name}>
              <button className="report-row"
                      aria-expanded={selected === report.name}
                      onClick={() => setSelected(
                        selected === report.name ? "" : report.name
                      )}>
                <span className="report-icon">
                  <FileJson size={23} />
                </span>
                <div className="report-description">
                  <strong>{human(String(report.name))}</strong>
                  <small>{String(report.source ?? "Source unavailable")}</small>
                  <small>{String(report.updated_at ?? "")}</small>
                </div>
                <span className={report.available ? "success-text" : "warning-text"}>
                  {report.available
                    ? <CheckCircle2 size={20} />
                    : <AlertCircle size={20} />}
                </span>
                <span>{selected === report.name ? "Close" : "Inspect"}</span>
              </button>

              {selected === report.name &&
                <ReportDetails name={String(report.name)} />}
            </article>
          ))}
        </div>
      </Panel>

      <div className="module-notice">
        Reports represent stored execution evidence. Availability
        does not establish that a pipeline is currently running.
        Downloads contain the backend-filtered report data.
      </div>
    </>
  );
}
