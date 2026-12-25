import { useState } from "react";
import {
  ScatterChart, Scatter, XAxis, YAxis,
  CartesianGrid, Tooltip, ResponsiveContainer,
  BarChart, Bar, Legend
} from "recharts";

import {
  useEndpoint, PageHeader, Panel, Stat,
  Loading, ErrorState, Empty, DownloadButton,
  DataTable, obj, arr, fmt, percent, number,
  tooltipStyle, axisStyle
} from "./shared";

export default function Anomalies() {
  const state = useEndpoint("anomalies");
  const [filter, setFilter] = useState("all");

  if (state.loading) return <Loading />;
  if (state.error) return <ErrorState error={state.error} retry={state.refresh} />;

  const response = obj(state.data);
  const report = obj(obj(response.evaluation).data);
  const ml = obj(report.machine_learning);
  const evaluation = obj(ml.evaluation);
  const observations = arr(obj(response.observations).data);

  const valid = observations.filter(row =>
    number(row.isolation_score) !== undefined &&
    number(row.modified_z_score) !== undefined
  );

  const flagged = (row: any) =>
    row.isolation_forest_anomaly === true ||
    row.statistical_anomaly === true;

  const filtered = valid.filter(row =>
    filter === "all" ||
    (filter === "flagged" && flagged(row)) ||
    (filter === "normal" && !flagged(row)) ||
    (filter === "isolation" && row.isolation_forest_anomaly) ||
    (filter === "statistical" && row.statistical_anomaly)
  );

  const models: Record<string, any>[] = [
    { model: "Isolation Forest", ...obj(evaluation.isolation_forest) },
    { model: "Modified Z-Score", ...obj(evaluation.statistical_detector) }
  ];

  return (
    <>
      <PageHeader
        label="AI INTELLIGENCE LAB"
        title="Discover the unexpected."
        description="Compare machine learning and statistical anomaly detection."
      >
        <DownloadButton name="anomaly-observations" data={observations} />
      </PageHeader>

      <div className="module-stats">
        <Stat label="Training records" value={fmt(ml.training_records)} />
        <Stat label="Holdout observations" value={fmt(observations.length)} />
        <Stat label="Isolation Forest flags" value={fmt(ml.holdout_ml_flags)} color="violet" />
        <Stat label="Statistical flags" value={fmt(ml.holdout_statistical_flags)} color="amber" />
      </div>

      <Panel title="Anomaly explorer"
             subtitle="Actual stored holdout observations and detector scores">
        <div className="module-toolbar">
          <select className="module-select"
                  value={filter}
                  aria-label="Filter anomalies"
                  onChange={event => setFilter(event.target.value)}>
            <option value="all">All observations</option>
            <option value="flagged">Flagged by either detector</option>
            <option value="normal">Not flagged</option>
            <option value="isolation">Isolation Forest flags</option>
            <option value="statistical">Statistical flags</option>
          </select>
          <span>{fmt(filtered.length)} observations</span>
        </div>

        {filtered.length ? (
          <div className="module-chart extra-tall">
            <ResponsiveContainer width="100%" height="100%">
              <ScatterChart margin={{ top: 10, right: 15, bottom: 20, left: 10 }}>
                <CartesianGrid stroke="var(--border)" strokeDasharray="3 4" />
                <XAxis type="number" dataKey="isolation_score"
                       name="Isolation score" tick={axisStyle}
                       label={{ value: "Isolation Forest score",
                                position: "insideBottom", offset: -12,
                                fill: "var(--muted)" }} />
                <YAxis type="number" dataKey="modified_z_score"
                       name="Modified Z-score" tick={axisStyle} />
                <Tooltip contentStyle={tooltipStyle} cursor={false} />
                <Legend verticalAlign="top" />
                <Scatter name="Not flagged"
                         data={filtered.filter(row => !flagged(row))}
                         fill="#22d3ee" fillOpacity={0.35}
                         isAnimationActive={false} />
                <Scatter name="Flagged"
                         data={filtered.filter(flagged)}
                         fill="#fb7185" fillOpacity={0.85}
                         isAnimationActive={false} />
              </ScatterChart>
            </ResponsiveContainer>
          </div>
        ) : <Empty message="No observations match the selected filter." />}
      </Panel>

      <Panel title="Model evaluation"
             subtitle="Precision, recall and F1 on the synthetic anomaly benchmark">
        <div className="module-chart tall">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={models}>
              <CartesianGrid stroke="var(--border)" vertical={false} />
              <XAxis dataKey="model" tick={axisStyle} />
              <YAxis domain={[0, 1]} tick={axisStyle}
                     tickFormatter={value => `${Math.round(value * 100)}%`} />
              <Tooltip contentStyle={tooltipStyle}
                       formatter={value => percent(Number(value), true)} />
              <Legend />
              <Bar dataKey="precision" fill="#22d3ee" radius={[4, 4, 0, 0]} />
              <Bar dataKey="recall" fill="#34d399" radius={[4, 4, 0, 0]} />
              <Bar dataKey="f1_score" fill="#8b5cf6" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>

        <DataTable rows={models.map(model => ({
          ...model,
          precision: percent(model.precision, true),
          recall: percent(model.recall, true),
          f1_score: percent(model.f1_score, true)
        }))} columns={[
          { key: "model", label: "Detector" },
          { key: "precision", label: "Precision" },
          { key: "recall", label: "Recall" },
          { key: "f1_score", label: "F1 score" },
          { key: "true_positives", label: "True positives" },
          { key: "false_positives", label: "False positives" }
        ]} />

        <div className="module-notice">
          {String(evaluation.limitation ??
            "Synthetic benchmark results are not evidence of real-world fraud detection.")}
        </div>
      </Panel>

      <Panel title="Observation inspector"
             subtitle="Paginated evidence for the selected anomaly filter">
        <DataTable rows={filtered.map(row => ({
          ...row,
          event_id: String(row.event_id).slice(0, 16) + "...",
          isolation_score: fmt(row.isolation_score, 5),
          modified_z_score: fmt(row.modified_z_score, 5)
        }))} columns={[
          { key: "event_id", label: "Event ID" },
          { key: "isolation_score", label: "Isolation score" },
          { key: "modified_z_score", label: "Z-score" },
          { key: "isolation_forest_anomaly", label: "ML flag" },
          { key: "statistical_anomaly", label: "Statistical flag" }
        ]} />
      </Panel>
    </>
  );
}
