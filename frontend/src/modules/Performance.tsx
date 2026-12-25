import {
  BarChart, Bar, XAxis, YAxis,
  CartesianGrid, Tooltip, ResponsiveContainer
} from "recharts";

import {
  useEndpoint, PageHeader, Panel, Stat,
  Loading, ErrorState, Empty,
  DownloadButton, JsonViewer, DataTable,
  obj, arr, number, fmt, human,
  tooltipStyle, axisStyle
} from "./shared";

function firstNumber(...values: any[]) {
  return values.map(number).find(value => value !== undefined);
}

export default function Performance() {
  const state = useEndpoint("performance");

  if (state.loading) return <Loading />;
  if (state.error) return <ErrorState error={state.error} retry={state.refresh} />;

  const envelope = obj(state.data);
  const report = obj(envelope.data);

  const raw: Record<string, any>[] = Array.isArray(report.results)
    ? arr(report.results)
    : Object.entries(obj(report.results)).map(([key, value]) => ({
        name: key, ...obj(value)
      }));

  const results = raw.map((row, index) => {
    const metrics: Record<string, any> = {
      ...obj(row.statistics),
      ...obj(row.metrics),
      ...obj(row.timing),
      ...row
    };

    return {
      name: human(String(
        row.name ?? row.benchmark ??
        row.component ?? `Benchmark ${index + 1}`
      )),
      throughput: firstNumber(
        metrics.records_per_second,
        metrics.throughput_records_per_second,
        metrics.median_records_per_second,
        metrics.throughput,
        metrics.records_per_second_at_median
      ),
      seconds: firstNumber(
        metrics.median_seconds,
        metrics.median_execution_seconds,
        metrics.median_duration_seconds,
        metrics.median_time_seconds,
        metrics.median
      ),
      records: firstNumber(
        metrics.records, metrics.record_count,
        metrics.input_records, metrics.rows
      )
    };
  });

  const throughput = results.filter(row => row.throughput !== undefined);
  const timings = results.filter(row => row.seconds !== undefined);

  const fastest = throughput.length
    ? Math.max(...throughput.map(row => row.throughput!))
    : undefined;

  return (
    <>
      <PageHeader
        label="PERFORMANCE ENGINEERING LAB"
        title="Measure what matters."
        description="Inspect reproducible local component benchmarks and timing evidence."
      >
        <DownloadButton name="performance-benchmarks" data={report} />
      </PageHeader>

      <div className="module-stats">
        <Stat label="Benchmark components" value={fmt(results.length)} />
        <Stat label="Peak reported throughput"
              value={fmt(fastest, 0)}
              detail="Records per second" color="green" />
        <Stat label="Throughput measurements" value={fmt(throughput.length)} />
        <Stat label="Timing measurements" value={fmt(timings.length)} color="violet" />
      </div>

      <Panel title="Component throughput"
             subtitle="Reported records per second from local benchmarks">
        {throughput.length ? (
          <div className="module-chart extra-tall">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={throughput} layout="vertical">
                <CartesianGrid stroke="var(--border)" horizontal={false} />
                <XAxis type="number" tick={axisStyle} />
                <YAxis type="category" dataKey="name"
                       width={150} tick={axisStyle} />
                <Tooltip contentStyle={tooltipStyle}
                         formatter={value => `${fmt(Number(value))} records/s`} />
                <Bar dataKey="throughput" fill="#22d3ee"
                     radius={[0, 6, 6, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        ) : <Empty message="No recognized throughput fields. Inspect the raw benchmark report below." />}
      </Panel>

      <Panel title="Median execution time"
             subtitle="Component timing in seconds">
        {timings.length ? (
          <div className="module-chart tall">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={timings} layout="vertical">
                <CartesianGrid stroke="var(--border)" horizontal={false} />
                <XAxis type="number" tick={axisStyle} />
                <YAxis type="category" dataKey="name"
                       width={150} tick={axisStyle} />
                <Tooltip contentStyle={tooltipStyle}
                         formatter={value => `${fmt(Number(value), 5)} s`} />
                <Bar dataKey="seconds" fill="#8b5cf6"
                     radius={[0, 6, 6, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        ) : <Empty />}
      </Panel>

      <Panel title="Benchmark results">
        <DataTable rows={results.map(row => ({
          ...row,
          throughput: fmt(row.throughput),
          seconds: fmt(row.seconds, 6),
          records: fmt(row.records)
        }))} columns={[
          { key: "name", label: "Component" },
          { key: "records", label: "Records" },
          { key: "seconds", label: "Median seconds" },
          { key: "throughput", label: "Records/s" }
        ]} />
        <JsonViewer data={report.results} />
      </Panel>

      <Panel title="Benchmark methodology and environment">
        <JsonViewer data={report.environment} />
        <div className="methodology-block">
          <strong>Methodology</strong>
          <pre>{JSON.stringify(report.methodology, null, 2)}</pre>
        </div>
        <div className="module-notice">
          Local component measurements are not distributed
          end-to-end production pipeline throughput.
        </div>
        <JsonViewer data={report.limitations} />
      </Panel>
    </>
  );
}
