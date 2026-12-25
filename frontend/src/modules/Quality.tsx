import {
  BarChart, Bar, CartesianGrid, XAxis, YAxis,
  ResponsiveContainer, Tooltip
} from "recharts";

import {
  useEndpoint, PageHeader, Panel, Stat,
  Loading, ErrorState, Empty, Checks,
  DownloadButton, JsonViewer, DataTable,
  obj, arr, fmt, percent, number, human,
  tooltipStyle, axisStyle
} from "./shared";

export default function Quality() {
  const state = useEndpoint("quality");

  if (state.loading) return <Loading />;
  if (state.error) return <ErrorState error={state.error} retry={state.refresh} />;

  const response = obj(state.data);
  const report = obj(response.summary);
  const data = obj(report.data);
  const quality = obj(data.quality);
  const rules = obj(data.rule_evaluation);

  const score = number(
    quality.quality_score ??
    quality.overall_score ??
    quality.score ??
    data.quality_score
  );

  const faults = Object.entries(obj(data.fault_detection))
    .filter(([, value]) => number(obj(value).detected) !== undefined)
    .map(([key, value]) => ({
      fault: human(key),
      detected: obj(value).detected,
      expected: obj(value).expected,
      matched: obj(value).matched
    }));

  const incidents = arr(obj(response.incidents).data);

  return (
    <>
      <PageHeader
        label="DATA QUALITY CENTER"
        title="Trust starts with quality."
        description="Inspect validation results, injected faults and incident evidence."
      >
        <DownloadButton name="quality-report" data={report.data} />
      </PageHeader>

      <div className="module-stats">
        <Stat label="Quality score" value={percent(score)} color="violet" />
        <Stat label="Rule precision" value={percent(rules.precision, true)} />
        <Stat label="Rule recall" value={percent(rules.recall, true)} color="green" />
        <Stat label="Incidents generated" value={fmt(data.incidents_generated)} color="amber" />
      </div>

      <div className="module-two-col">
        <Panel title="Data quality index"
               subtitle="Stored local validation score">
          {score !== undefined ? (
            <div className="quality-gauge">
              <svg viewBox="0 0 240 145">
                <path d="M25 120 A95 95 0 0 1 215 120"
                      pathLength="100" fill="none"
                      stroke="var(--border)" strokeWidth="17"
                      strokeLinecap="round" />
                <path d="M25 120 A95 95 0 0 1 215 120"
                      pathLength="100" fill="none"
                      stroke="#8b5cf6" strokeWidth="17"
                      strokeLinecap="round"
                      strokeDasharray={`${Math.max(0, Math.min(100, score))} 100`} />
                <text x="120" y="106" textAnchor="middle"
                      fill="var(--text)" fontSize="32" fontWeight="700">
                  {score.toFixed(2)}%
                </text>
                <text x="120" y="126" textAnchor="middle"
                      fill="var(--muted)" fontSize="11">
                  Overall quality
                </text>
              </svg>
            </div>
          ) : <Empty />}
        </Panel>

        <Panel title="Quality dimensions"
               subtitle="Actual values from the validation report">
          <div className="dimension-list">
            {Object.entries(quality)
              .filter(([key, value]) =>
                number(value) !== undefined &&
                /validity|uniqueness|completeness|conformity/i.test(key)
              )
              .map(([key, value]) => (
                <div className="dimension" key={key}>
                  <span>{human(key)}</span>
                  <strong>{fmt(value, 4)}</strong>
                </div>
              ))}
          </div>
          <JsonViewer data={quality} />
        </Panel>
      </div>

      <Panel title="Fault detection distribution"
             subtitle="Expected versus detected faults in the controlled experiment">
        {faults.length ? (
          <div className="module-chart extra-tall">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={faults} layout="vertical">
                <CartesianGrid stroke="var(--border)" horizontal={false} />
                <XAxis type="number" tick={axisStyle} />
                <YAxis type="category" dataKey="fault"
                       width={145} tick={axisStyle} />
                <Tooltip contentStyle={tooltipStyle} />
                <Bar dataKey="expected" fill="#64748b" radius={[0, 4, 4, 0]} />
                <Bar dataKey="detected" fill="#22d3ee" radius={[0, 4, 4, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        ) : <Empty />}
        <DataTable rows={faults} columns={[
          { key: "fault", label: "Fault category" },
          { key: "expected", label: "Expected" },
          { key: "detected", label: "Detected" },
          { key: "matched", label: "Matched" }
        ]} />
      </Panel>

      <Panel title="Validation integrity"
             subtitle={`${fmt(data.checks_passed)} / ${fmt(data.total_checks)} checks passed`}>
        <Checks data={data.checks} />
      </Panel>

      <Panel title="Incident evidence">
        {incidents.length ? (
          <DataTable rows={incidents}
                     columns={Object.keys(incidents[0])
                       .filter(key => !Array.isArray(incidents[0][key]))
                       .slice(0, 7)
                       .map(key => ({ key, label: human(key) }))} />
        ) : <Empty />}
        <JsonViewer data={obj(response.incidents).data} />
      </Panel>
    </>
  );
}
