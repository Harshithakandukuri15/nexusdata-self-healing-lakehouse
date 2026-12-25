import DashboardModule from "./modules";
import { useEffect, useState } from "react";
import {
  Activity, ArrowDownRight, ArrowRight,
  BarChart3, BrainCircuit, CheckCircle2,
  ChevronDown, ChevronLeft, ChevronRight,
  Cloud, Database, FileText, Gauge,
  Globe2, Layers3, LayoutDashboard,
  Menu, Moon, RefreshCw, Search,
  ShieldCheck, Sun, Users, Wallet,
  X, AlertCircle, Radio, Cpu,
  type LucideIcon
} from "lucide-react";

import {
  AreaChart, Area, XAxis, YAxis,
  CartesianGrid, Tooltip,
  ResponsiveContainer, PieChart,
  Pie, Cell
} from "recharts";

import {
  fetchAPI, formatMoney, formatNumber,
  numeric, record,
  type Overview
} from "./api";

const modules = [
  { id: "overview", label: "Overview",
    icon: LayoutDashboard, group: "Workspace" },
  { id: "business", label: "Business Intelligence",
    icon: BarChart3, group: "Workspace" },
  { id: "quality", label: "Data Quality",
    icon: ShieldCheck, group: "Intelligence" },
  { id: "anomalies", label: "AI Intelligence",
    icon: BrainCircuit, group: "Intelligence" },
  { id: "recovery", label: "Self-Healing",
    icon: RefreshCw, group: "Intelligence" },
  { id: "cloud", label: "Cloud Operations",
    icon: Cloud, group: "Engineering" },
  { id: "performance", label: "Performance Lab",
    icon: Gauge, group: "Engineering" },
  { id: "reports", label: "System Reports",
    icon: FileText, group: "Engineering" }
];

type MetricProps = {
  label: string;
  value: string;
  detail: string;
  icon: LucideIcon;
  color: string;
};

function Metric({
  label, value, detail, icon: Icon, color
}: MetricProps) {
  return (
    <article className={`metric-card ${color}`}>
      <div className="metric-top">
        <span>{label}</span>
        <span className="metric-icon">
          <Icon size={19} />
        </span>
      </div>
      <strong className="metric-value">{value}</strong>
      <span className="metric-detail">{detail}</span>
    </article>
  );
}

function Panel({
  title, subtitle, children
}: {
  title: string;
  subtitle?: string;
  children: React.ReactNode;
}) {
  return (
    <section className="panel">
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

function OverviewPage({
  data, navigate
}: {
  data: Overview;
  navigate: (page: string) => void;
}) {
  const business = data.business.overview;
  const lake = record(data.lakehouse.data);
  const quality = record(data.quality.data);
  const recovery = record(data.recovery.data);

  const trusted = numeric(lake, "silver_records")
    ?? numeric(lake, "silver_count")
    ?? business?.transactions;

  const score = numeric(quality, "quality", "quality_score")
    ?? numeric(quality, "quality", "overall_score")
    ?? numeric(quality, "quality", "score")
    ?? numeric(quality, "quality_score");

  const repaired = numeric(recovery, "repaired_records");
  const unresolved = numeric(recovery, "unresolved_records");

  const invalid = numeric(recovery, "faulty_records");
  const clean = numeric(recovery, "clean_records");

  const reconciliation =
    clean !== undefined && invalid !== undefined
      ? [
          { name: "Clean records", value: clean },
          { name: "Faulty records", value: invalid }
        ]
      : [];

  const pipeline = [
    {
      name: "Kafka",
      detail: "Event ingestion",
      icon: Radio,
      page: "reports"
    },
    {
      name: "PySpark",
      detail: "Processing",
      icon: Cpu,
      page: "performance"
    },
    {
      name: "Delta Lake",
      detail: "Medallion storage",
      icon: Database,
      page: "reports"
    },
    {
      name: "Quality AI",
      detail: "Validation",
      icon: BrainCircuit,
      page: "quality"
    },
    {
      name: "Recovery",
      detail: "Self-healing",
      icon: ShieldCheck,
      page: "recovery"
    }
  ];

  return (
    <>
      <section className="hero">
        <div className="hero-content">
          <span className="eyebrow">
            <Activity size={14} /> DATA RELIABILITY PLATFORM
          </span>
          <h1>Intelligence you can trust.</h1>
          <p>
            Explore your data ecosystem, understand anomalies
            and verify recovery from a unified workspace.
          </p>
          <button className="primary-button"
                  onClick={() => navigate("recovery")}>
            Explore recovery <ArrowRight size={17} />
          </button>
        </div>
        <div className="hero-art" aria-hidden="true">
          <div className="orbit orbit-one" />
          <div className="orbit orbit-two" />
          <div className="orbit orbit-three" />
          <div className="hero-core">
            <Layers3 size={66} strokeWidth={1.3} />
          </div>
          <span className="orb orb-one" />
          <span className="orb orb-two" />
          <span className="orb orb-three" />
        </div>
      </section>

      <div className="section-heading">
        <div>
          <h2>Platform overview</h2>
          <p>Verified historical execution results</p>
        </div>
        <span className="subtle-tag">Historical replay</span>
      </div>

      <div className="metrics-grid">
        <Metric label="Trusted transactions"
                value={formatNumber(trusted)}
                detail="Historical source records"
                icon={Database} color="cyan" />
        <Metric label="Data quality"
                value={score === undefined
                  ? "Unavailable" : `${score.toFixed(2)}%`}
                detail="Stored validation report"
                icon={ShieldCheck} color="violet" />
        <Metric label="Records repaired"
                value={formatNumber(repaired)}
                detail="Controlled recovery experiment"
                icon={RefreshCw} color="green" />
        <Metric label="Unresolved records"
                value={formatNumber(unresolved)}
                detail="Recovery report"
                icon={CheckCircle2} color="green" />
      </div>

      <Panel title="Data pipeline"
             subtitle="Explore the NexusData architecture">
        <div className="pipeline">
          {pipeline.map((stage, index) => (
            <div className="pipeline-item" key={stage.name}>
              <button className="pipeline-node"
                      onClick={() => navigate(stage.page)}>
                <span className="pipeline-icon">
                  <stage.icon size={23} />
                </span>
                <strong>{stage.name}</strong>
                <small>{stage.detail}</small>
              </button>
              {index < pipeline.length - 1 &&
                <ArrowRight className="pipeline-arrow" size={18} />}
            </div>
          ))}
        </div>
      </Panel>

      <div className="chart-grid">
        <Panel title="Revenue intelligence"
               subtitle="Gross sales from historical transactions">
          <div className="chart-summary">
            <strong>{formatMoney(business?.gross_revenue)}</strong>
            <span>GBP</span>
          </div>
          <div className="chart-container">
            {data.business.daily_sales?.length ? (
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={data.business.daily_sales}>
                  <defs>
                    <linearGradient id="revenueGradient"
                                    x1="0" y1="0" x2="0" y2="1">
                      <stop offset="0%" stopColor="#22d3ee"
                            stopOpacity={0.28} />
                      <stop offset="100%" stopColor="#22d3ee"
                            stopOpacity={0} />
                    </linearGradient>
                  </defs>
                  <CartesianGrid stroke="var(--border)"
                                 vertical={false}
                                 strokeDasharray="4 4" />
                  <XAxis dataKey="date"
                         tickFormatter={(v: string) => v.slice(5)}
                         tick={{ fill: "var(--muted)", fontSize: 11 }}
                         axisLine={false} tickLine={false} />
                  <YAxis width={48}
                         tickFormatter={(v: number) => `${v / 1000}k`}
                         tick={{ fill: "var(--muted)", fontSize: 11 }}
                         axisLine={false} tickLine={false} />
                  <Tooltip
                    contentStyle={{
                      background: "var(--panel)",
                      border: "1px solid var(--border)",
                      borderRadius: 12,
                      color: "var(--text)"
                    }}
                    formatter={(v) => [
                      formatMoney(Number(v)), "Revenue"
                    ]}
                  />
                  <Area type="linear" dataKey="revenue"
                        stroke="#22d3ee" strokeWidth={3}
                        fill="url(#revenueGradient)" />
                </AreaChart>
              </ResponsiveContainer>
            ) : <div className="empty">Revenue data unavailable</div>}
          </div>
          <p className="chart-note">
            Historical sample. The final day may be incomplete.
          </p>
        </Panel>

        <Panel title="Event reconciliation"
               subtitle="Controlled data quality experiment">
          <div className="donut-container">
            {reconciliation.length ? (
              <>
                <ResponsiveContainer width="100%" height="100%">
                  <PieChart>
                    <Pie data={reconciliation}
                         dataKey="value" nameKey="name"
                         innerRadius="68%" outerRadius="88%"
                         paddingAngle={3} stroke="none">
                      <Cell fill="#22d3ee" />
                      <Cell fill="#f59e0b" />
                    </Pie>
                    <Tooltip
                      contentStyle={{
                        background: "var(--panel)",
                        border: "1px solid var(--border)",
                        borderRadius: 10
                      }}
                    />
                  </PieChart>
                </ResponsiveContainer>
                <div className="donut-center">
                  <strong>
                    {formatNumber((clean ?? 0) + (invalid ?? 0))}
                  </strong>
                  <small>Total events</small>
                </div>
              </>
            ) : <div className="empty">Report data unavailable</div>}
          </div>
          {reconciliation.map((item, index) => (
            <div className="legend-row" key={item.name}>
              <span className={`legend-dot legend-${index}`} />
              <span>{item.name}</span>
              <strong>{formatNumber(item.value)}</strong>
            </div>
          ))}
        </Panel>
      </div>

      <div className="metrics-grid">
        <Metric label="Net revenue"
                value={formatMoney(business?.net_revenue)}
                detail="After signed adjustments"
                icon={Wallet} color="cyan" />
        <Metric label="Customers"
                value={formatNumber(business?.customers)}
                detail="Distinct known customers"
                icon={Users} color="violet" />
        <Metric label="Countries"
                value={formatNumber(business?.countries)}
                detail="Geographic coverage"
                icon={Globe2} color="cyan" />
        <Metric label="Available reports"
                value={`${data.reports_available}/${data.reports_total}`}
                detail="Local report inventory"
                icon={FileText} color="green" />
      </div>

      <Panel title="Report availability"
             subtitle="Stored execution evidence, not live monitoring">
        <div className="health-grid">
          {[
            data.lakehouse, data.quality,
            data.recovery, data.cloud
          ].map(report => (
            <div className="health-row" key={report.name}>
              {report.available
                ? <CheckCircle2 size={18} className="success-text" />
                : <AlertCircle size={18} className="warning-text" />}
              <span>{report.name}</span>
              <small>{report.available ? "Available" : "Missing"}</small>
            </div>
          ))}
        </div>
      </Panel>
    </>
  );
}

export default function App() {
  const [page, setPage] = useState("overview");
  const [theme, setTheme] = useState(
    () => localStorage.getItem("nexusdata-theme") === "light"
      ? "light" : "dark"
  );
  const [collapsed, setCollapsed] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);
  const [searchOpen, setSearchOpen] = useState(false);
  const [query, setQuery] = useState("");
  const [data, setData] = useState<Overview | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [refresh, setRefresh] = useState(0);

  const current = modules.find(item => item.id === page)!;

  function navigate(next: string) {
    setPage(next);
    setMobileOpen(false);
    setSearchOpen(false);
    setQuery("");
    window.scrollTo({ top: 0, behavior: "smooth" });
  }

  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    localStorage.setItem("nexusdata-theme", theme);
  }, [theme]);

  useEffect(() => {
    const controller = new AbortController();
    setLoading(true);
    setError("");

    fetchAPI<Overview>("overview", controller.signal)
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
  }, [refresh]);

  useEffect(() => {
    function keyboard(event: KeyboardEvent) {
      if ((event.ctrlKey || event.metaKey) &&
          event.key.toLowerCase() === "k") {
        event.preventDefault();
        setSearchOpen(value => !value);
      }
      if (event.key === "Escape") {
        setSearchOpen(false);
        setMobileOpen(false);
      }
    }

    window.addEventListener("keydown", keyboard);
    return () => window.removeEventListener("keydown", keyboard);
  }, []);

  return (
    <div className={`app ${collapsed ? "collapsed" : ""}`}>
      {mobileOpen &&
        <button className="mobile-overlay"
                aria-label="Close navigation"
                onClick={() => setMobileOpen(false)} />}

      <aside className={`sidebar ${mobileOpen ? "mobile-open" : ""}`}>
        <div className="brand">
          <span className="brand-icon"><Layers3 size={25} /></span>
          <div className="brand-copy">
            <strong>nexus<span>data.</span></strong>
            <small>INTELLIGENCE PLATFORM</small>
          </div>
        </div>

        <div className="workspace">
          <span className="workspace-icon">N</span>
          <div className="workspace-copy">
            <strong>NexusData Workspace</strong>
            <small>Local environment</small>
          </div>
          <ChevronDown size={15} />
        </div>

        <nav aria-label="Main navigation">
          {["Workspace", "Intelligence", "Engineering"].map(group => (
            <div className="nav-group" key={group}>
              <span className="nav-heading">{group}</span>
              {modules.filter(item => item.group === group)
                .map(item => (
                  <button
                    key={item.id}
                    title={item.label}
                    aria-current={page === item.id ? "page" : undefined}
                    className={`nav-item ${page === item.id ? "active" : ""}`}
                    onClick={() => navigate(item.id)}
                  >
                    <item.icon size={19} strokeWidth={1.8} />
                    <span>{item.label}</span>
                    {page === item.id &&
                      <ChevronRight className="nav-arrow" size={15} />}
                  </button>
                ))}
            </div>
          ))}
        </nav>

        <div className="sidebar-bottom">
          <div className="version-info">
            <span className="status-dot" />
            <span>Development v2.0</span>
          </div>
          <button className="collapse-button"
                  aria-label="Toggle sidebar"
                  onClick={() => setCollapsed(!collapsed)}>
            {collapsed ? <ChevronRight size={18} />
                       : <ChevronLeft size={18} />}
            <span>Collapse sidebar</span>
          </button>
        </div>
      </aside>

      <div className="main-shell">
        <header className="topbar">
          <button className="icon-button mobile-menu"
                  aria-label="Open navigation"
                  onClick={() => setMobileOpen(true)}>
            <Menu size={21} />
          </button>

          <div className="breadcrumb">
            <span>Workspace</span>
            <ChevronRight size={14} />
            <strong>{current.label}</strong>
          </div>

          <div className="topbar-actions">
            <button className="search-button"
                    onClick={() => setSearchOpen(true)}>
              <Search size={17} />
              <span>Search modules</span>
              <kbd>Ctrl K</kbd>
            </button>
            <button className="icon-button"
                    aria-label="Refresh data"
                    onClick={() => setRefresh(value => value + 1)}>
              <RefreshCw size={18} className={loading ? "spin" : ""} />
            </button>
            <button className="icon-button"
                    aria-label="Toggle color theme"
                    onClick={() => setTheme(
                      theme === "dark" ? "light" : "dark"
                    )}>
              {theme === "dark" ? <Sun size={19} /> : <Moon size={19} />}
            </button>
            <div className="avatar" title="Harshitha Kandukuri">HK</div>
          </div>
        </header>

        <main className="content">
          <div className="connection-row">
            <span className="connection">
              <span className={`status-dot ${error ? "offline" : ""}`} />
              {loading ? "Connecting to API"
                : error ? "API unavailable" : "API connected"}
            </span>
            <span>Local development workspace</span>
          </div>

          {page !== "overview" ? (
            <DashboardModule key={`${page}-${refresh}`} page={page} />
          ) : loading ? (
            <div className="loading-grid">
              <div className="skeleton skeleton-large" />
              {[1, 2, 3, 4].map(i =>
                <div className="skeleton" key={i} />
              )}
            </div>
          ) : error || !data ? (
            <Panel title="Unable to connect">
              <div className="module-preview">
                <AlertCircle size={42} />
                <p>{error || "Overview data unavailable"}</p>
                <p>Ensure FastAPI is running on port 8000.</p>
                <button className="primary-button"
                        onClick={() => setRefresh(value => value + 1)}>
                  Retry connection
                </button>
              </div>
            </Panel>
          ) : (
            <OverviewPage data={data} navigate={navigate} />
          )}

          <footer>
            <span>NexusData Intelligence Platform</span>
            <span>Engineered by Harshitha Kandukuri</span>
          </footer>
        </main>
      </div>

      {searchOpen && (
        <div className="modal-backdrop"
             onClick={() => setSearchOpen(false)}>
          <section className="search-modal" role="dialog"
                   aria-modal="true" aria-label="Search modules"
                   onClick={event => event.stopPropagation()}>
            <div className="search-input-row">
              <Search size={21} />
              <input autoFocus value={query}
                     placeholder="Find a workspace module..."
                     onChange={event => setQuery(event.target.value)} />
              <button className="icon-button" aria-label="Close search"
                      onClick={() => setSearchOpen(false)}>
                <X size={20} />
              </button>
            </div>
            <div className="search-results">
              {modules.filter(item =>
                item.label.toLowerCase().includes(query.toLowerCase())
              ).map(item => (
                <button key={item.id}
                        onClick={() => navigate(item.id)}>
                  <item.icon size={19} />
                  <span>{item.label}</span>
                  <ArrowDownRight size={16} />
                </button>
              ))}
              {!modules.some(item =>
                item.label.toLowerCase().includes(query.toLowerCase())
              ) && <p>No matching modules.</p>}
            </div>
          </section>
        </div>
      )}
    </div>
  );
}
