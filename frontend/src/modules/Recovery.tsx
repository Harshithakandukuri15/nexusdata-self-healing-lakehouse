import { useEffect, useState } from "react";
import {
  Play, Pause, RotateCcw, ShieldCheck,
  Database, AlertTriangle, CheckCircle2
} from "lucide-react";

import {
  LineChart, Line, XAxis, YAxis,
  CartesianGrid, Tooltip, ResponsiveContainer
} from "recharts";

import {
  useEndpoint, PageHeader, Panel, Stat,
  Loading, ErrorState, Empty, Checks,
  DownloadButton, JsonViewer, DataTable,
  obj, arr, fmt, human, number,
  tooltipStyle, axisStyle
} from "./shared";

export default function Recovery() {
  const state = useEndpoint("recovery");
  const [step, setStep] = useState(0);
  const [playing, setPlaying] = useState(false);
  const [search, setSearch] = useState("");

  useEffect(() => {
    if (!playing) return;

    const timer = window.setTimeout(() => {
      if (step < 2) setStep(step + 1);
      else setPlaying(false);
    }, 1700);

    return () => window.clearTimeout(timer);
  }, [playing, step]);

  if (state.loading) return <Loading />;
  if (state.error) return <ErrorState error={state.error} retry={state.refresh} />;

  const response = obj(state.data);
  const report = obj(obj(response.summary).data);
  const simulation = obj(report.failure_simulation);
  const audit = arr(obj(response.audit).data);

  const stages = [
    {
      label: "Baseline",
      records: number(simulation.records_before_failure),
      icon: Database,
      detail: "Verified sandbox baseline"
    },
    {
      label: "Failure",
      records: number(simulation.records_after_failure),
      icon: AlertTriangle,
      detail: "Controlled record removal"
    },
    {
      label: "Recovered",
      records: number(simulation.records_after_recovery),
      icon: ShieldCheck,
      detail: "Trusted-source reconciliation"
    }
  ];

  const replayAvailable = stages.every(
    stage => stage.records !== undefined
  );

  const CurrentIcon = stages[step].icon;

  const filtered = audit.filter(row =>
    JSON.stringify(row).toLowerCase().includes(search.toLowerCase())
  );

  return (
    <>
      <PageHeader
        label="SELF-HEALING COMMAND CENTER"
        title="Recover with confidence."
        description="Explore verified recovery decisions, sandbox restoration and audit evidence."
      >
        <DownloadButton name="recovery-report" data={report} />
      </PageHeader>

      <div className="module-stats">
        <Stat label="Records repaired" value={fmt(report.repaired_records)} color="green" />
        <Stat label="Duplicates suppressed" value={fmt(report.duplicates_suppressed)} />
        <Stat label="Unresolved records" value={fmt(report.unresolved_records)} />
        <Stat label="Integrity checks"
              value={`${fmt(report.checks_passed)}/${fmt(report.total_checks)}`}
              color="violet" />
      </div>

      <Panel title="Recovery replay"
             subtitle="Interactive replay of a previously executed recovery experiment">
        {replayAvailable ? (
          <>
            <div className="recovery-stage-grid">
              {stages.map((stage, index) => (
                <button key={stage.label}
                        className={`recovery-stage ${index === step ? "selected" : ""}`}
                        onClick={() => {
                          setPlaying(false);
                          setStep(index);
                        }}>
                  <stage.icon size={25} />
                  <span>{stage.label}</span>
                  <strong>{fmt(stage.records)}</strong>
                  <small>{stage.detail}</small>
                </button>
              ))}
            </div>

            <div className={`replay-display ${step === 1 ? "failure" : ""}`}>
              <CurrentIcon size={34} />
              <div>
                <span>{stages[step].label} state</span>
                <strong>{fmt(stages[step].records)}</strong>
                <small>Records in historical sandbox</small>
              </div>
            </div>

            <div className="module-toolbar">
              <button className="primary-button"
                      onClick={() => {
                        if (playing) setPlaying(false);
                        else {
                          if (step === 2) setStep(0);
                          setPlaying(true);
                        }
                      }}>
                {playing ? <Pause size={16} /> : <Play size={16} />}
                {playing ? "Pause replay" : "Play recovery replay"}
              </button>

              <button className="secondary-button"
                      onClick={() => {
                        setPlaying(false);
                        setStep(0);
                      }}>
                <RotateCcw size={15} /> Reset
              </button>
            </div>

            <input type="range" min={0} max={2} step={1}
                   aria-label="Recovery replay stage"
                   className="replay-slider"
                   value={step}
                   onChange={event => {
                     setPlaying(false);
                     setStep(Number(event.target.value));
                   }} />

            <div className="module-chart">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={stages.slice(0, step + 1)}>
                  <CartesianGrid stroke="var(--border)" vertical={false} />
                  <XAxis dataKey="label" tick={axisStyle} />
                  <YAxis tick={axisStyle}
                         domain={["dataMin - 50", "dataMax + 50"]} />
                  <Tooltip contentStyle={tooltipStyle} />
                  <Line dataKey="records" stroke="#34d399"
                        strokeWidth={3} dot={{ r: 6 }}
                        isAnimationActive={false} />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </>
        ) : <Empty message="Recovery replay fields are unavailable." />}

        <div className="module-notice">
          Historical replay only. This interface does not delete,
          repair or modify any Delta Lake records.
        </div>
      </Panel>

      <div className="module-stats">
        <Stat label="Records removed" value={fmt(simulation.records_removed)} color="amber" />
        <Stat label="Missing records detected" value={fmt(simulation.records_detected_missing)} />
        <Stat label="Recovery time" value={number(simulation.recovery_seconds) === undefined
          ? "Unavailable" : `${fmt(simulation.recovery_seconds, 3)} s`} />
        <Stat label="Recovery throughput"
              value={fmt(simulation.recovery_throughput_records_per_second)}
              detail="Records per second" color="green" />
      </div>

      <Panel title="Delta Lake version history"
             subtitle="Stored version identifiers from the recovery experiment">
        <div className="version-grid">
          {[
            ["Baseline", report.baseline_version],
            ["Damaged", report.damaged_version],
            ["Recovered", report.recovered_version],
            ["Final", report.final_version]
          ].map(([label, version]) => (
            <div className="version-card" key={label}>
              <Database size={22} />
              <span>{label}</span>
              <strong>v{fmt(version)}</strong>
            </div>
          ))}
        </div>
      </Panel>

      <Panel title="Recovery integrity checks">
        <Checks data={report.checks} />
      </Panel>

      <Panel title="Recovery audit trail"
             subtitle="Search the actual stored recovery decisions">
        <div className="module-toolbar">
          <input className="module-input"
                 placeholder="Search audit records..."
                 value={search}
                 onChange={event => setSearch(event.target.value)} />
          <DownloadButton name="recovery-audit" data={audit} />
        </div>

        {audit.length ? (
          <DataTable rows={filtered}
                     columns={Object.keys(audit[0])
                       .filter(key => typeof audit[0][key] !== "object")
                       .slice(0, 8)
                       .map(key => ({ key, label: human(key) }))} />
        ) : <Empty />}

        <JsonViewer data={report} />
      </Panel>
    </>
  );
}
