import {
  Cloud as CloudIcon, Database,
  Workflow, ArrowRight, CheckCircle2, Clock
} from "lucide-react";

import {
  useEndpoint, PageHeader, Panel, Stat,
  Loading, ErrorState, Empty, Status,
  DownloadButton, JsonViewer, DataTable,
  obj, arr, fmt, human
} from "./shared";

export default function Cloud() {
  const state = useEndpoint("cloud");

  if (state.loading) return <Loading />;
  if (state.error) return <ErrorState error={state.error} retry={state.refresh} />;

  const response = obj(state.data);
  const envelope = obj(response.report);
  const report = obj(envelope.data);
  const tasks = arr(report.tasks);
  const history = arr(report.history);

  const successful = tasks.filter(task =>
    String(
      task.result ??
      task.result_state ??
      obj(task.state).result_state ??
      ""
    ).toUpperCase() === "SUCCESS"
  ).length;

  return (
    <>
      <PageHeader
        label="CLOUD OPERATIONS"
        title="Cloud execution intelligence"
        description="Inspect the stored Databricks workflow and execution snapshot."
      >
        <button className="secondary-button" onClick={state.refresh}>
          Reload snapshot
        </button>
        <DownloadButton name="cloud-execution" data={report} />
      </PageHeader>

      <section className="cloud-banner">
        <div className="cloud-symbol">
          <CloudIcon size={46} strokeWidth={1.4} />
        </div>
        <div>
          <span className="eyebrow">DATABRICKS CLOUD LAKEHOUSE</span>
          <h2>{String(report.job_name ?? "Cloud execution unavailable")}</h2>
          <p>Serverless Spark and managed Delta Lake processing</p>
        </div>
        <Status value={report.result} />
      </section>

      <div className="module-stats">
        <Stat label="Execution result" value={String(report.result ?? "Unavailable")} color="green" />
        <Stat label="Lifecycle" value={String(report.lifecycle ?? "Unavailable")} />
        <Stat label="Workflow tasks" value={fmt(tasks.length)} color="violet" />
        <Stat label="Successful tasks" value={fmt(successful)} />
      </div>

      <Panel title="Automated workflow"
             subtitle="Tasks recorded in the Databricks execution snapshot">
        {tasks.length ? (
          <div className="cloud-workflow">
            {tasks.map((task, index) => (
              <div className="cloud-task-wrap" key={index}>
                <div className="cloud-task">
                  <span className="cloud-task-icon">
                    {index === 0 ? <Database size={25} />
                      : index === 1 ? <Workflow size={25} />
                      : <CheckCircle2 size={25} />}
                  </span>
                  <small>Task {index + 1}</small>
                  <strong>{human(String(
                    task.task_key ?? task.name ?? `Task ${index + 1}`
                  ))}</strong>
                  <Status value={
                    task.result ??
                    task.result_state ??
                    obj(task.state).result_state
                  } />
                </div>
                {index < tasks.length - 1 && <ArrowRight size={20} />}
              </div>
            ))}
          </div>
        ) : <Empty />}
      </Panel>

      <Panel title="Task execution details">
        {tasks.length ? (
          <DataTable rows={tasks}
                     columns={Object.keys(tasks[0])
                       .slice(0, 8)
                       .map(key => ({ key, label: human(key) }))} />
        ) : <Empty />}
      </Panel>

      <Panel title="Execution history">
        {history.length ? (
          <DataTable rows={history}
                     columns={Object.keys(history[0])
                       .slice(0, 8)
                       .map(key => ({ key, label: human(key) }))} />
        ) : <Empty message="No run history available in this snapshot." />}
        <JsonViewer data={report.history} />
      </Panel>

      <Panel title="Snapshot provenance">
        <div className="provenance-row">
          <Clock size={20} />
          <div>
            <strong>Collected at</strong>
            <p>{String(report.collected_at ?? "Unavailable")}</p>
          </div>
        </div>
        <div className="module-notice">
          This page displays stored cloud execution evidence.
          Reloading reads the local snapshot; it does not trigger
          a Databricks job or contact the cloud service.
        </div>
        <JsonViewer data={report} />
      </Panel>
    </>
  );
}
