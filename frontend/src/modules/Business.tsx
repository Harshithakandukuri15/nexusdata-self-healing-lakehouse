import { useState } from "react";
import {
  BarChart, Bar, AreaChart, Area,
  CartesianGrid, XAxis, YAxis,
  ResponsiveContainer, Tooltip
} from "recharts";

import {
  useEndpoint, PageHeader, Panel, Stat,
  Loading, ErrorState, Empty, DataTable,
  DownloadButton, obj, arr, fmt, money,
  tooltipStyle, axisStyle
} from "./shared";

export default function Business() {
  const state = useEndpoint("business");
  const [country, setCountry] = useState("all");
  const [search, setSearch] = useState("");

  if (state.loading) return <Loading />;
  if (state.error) return <ErrorState error={state.error} retry={state.refresh} />;

  const data = obj(state.data);
  const overview = obj(data.overview);
  const countries = arr(data.country_performance);
  const products = arr(data.top_products);
  const daily = arr(data.daily_sales);

  const selected = country === "all"
    ? countries
    : countries.filter(row => row.country === country);

  const filteredProducts = products.filter(row =>
    JSON.stringify(row).toLowerCase().includes(search.toLowerCase())
  );

  return (
    <>
      <PageHeader
        label="BUSINESS INTELLIGENCE STUDIO"
        title="Business intelligence"
        description="Explore revenue, geographic performance and product-level insights."
      >
        <DownloadButton name="business-intelligence" data={data} />
      </PageHeader>

      <div className="module-stats">
        <Stat label="Gross revenue" value={money(overview.gross_revenue)} />
        <Stat label="Net revenue" value={money(overview.net_revenue)} color="green" />
        <Stat label="Customers" value={fmt(overview.customers)} color="violet" />
        <Stat label="Invoices" value={fmt(overview.invoices)} />
      </div>

      <div className="module-stats">
        <Stat label="Transactions" value={fmt(overview.transactions)} />
        <Stat label="Products" value={fmt(overview.products)} color="violet" />
        <Stat label="Countries" value={fmt(overview.countries)} />
        <Stat label="Revenue adjustments"
              value={money(overview.revenue_adjustments)}
              color="amber" />
      </div>

      <Panel title="Revenue evolution"
             subtitle="Gross historical sales by transaction date">
        {daily.length ? (
          <div className="module-chart tall">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={daily}>
                <defs>
                  <linearGradient id="businessRevenue" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="0%" stopColor="#22d3ee" stopOpacity={0.35} />
                    <stop offset="100%" stopColor="#22d3ee" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid stroke="var(--border)" vertical={false} />
                <XAxis dataKey="date" tick={axisStyle} />
                <YAxis tick={axisStyle}
                       tickFormatter={v => `${Number(v) / 1000}k`} />
                <Tooltip contentStyle={tooltipStyle}
                         formatter={v => money(Number(v))} />
                <Area type="linear" dataKey="revenue"
                      stroke="#22d3ee" strokeWidth={3}
                      fill="url(#businessRevenue)" />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        ) : <Empty />}
        <p className="module-note">
          Historical retail sample; the final day may be incomplete.
        </p>
      </Panel>

      <div className="module-two-col">
        <Panel title="Geographic performance"
               subtitle="Filter the country revenue chart">
          <select className="module-select"
                  aria-label="Select country"
                  value={country}
                  onChange={event => setCountry(event.target.value)}>
            <option value="all">All countries</option>
            {countries.map(row =>
              <option key={row.country} value={row.country}>
                {row.country}
              </option>
            )}
          </select>

          {selected.length ? (
            <div className="module-chart tall">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={selected.slice(0, 10)} layout="vertical">
                  <CartesianGrid stroke="var(--border)" horizontal={false} />
                  <XAxis type="number" tick={axisStyle} />
                  <YAxis type="category" dataKey="country"
                         width={100} tick={axisStyle} />
                  <Tooltip contentStyle={tooltipStyle}
                           formatter={v => money(Number(v))} />
                  <Bar dataKey="revenue" fill="#22d3ee"
                       radius={[0, 5, 5, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          ) : <Empty />}
        </Panel>

        <Panel title="Transaction composition"
               subtitle="Actual transaction event types">
          {arr(data.event_types).length ? (
            <div className="module-chart tall">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={arr(data.event_types)}>
                  <CartesianGrid stroke="var(--border)" vertical={false} />
                  <XAxis dataKey="event_type" tick={axisStyle} />
                  <YAxis tick={axisStyle} />
                  <Tooltip contentStyle={tooltipStyle} />
                  <Bar dataKey="count" fill="#8b5cf6"
                       radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          ) : <Empty />}
        </Panel>
      </div>

      <Panel title="Product leaderboard"
             subtitle="Search the stored top-product revenue results">
        <input className="module-input"
               placeholder="Search product ID or description..."
               value={search}
               onChange={event => setSearch(event.target.value)} />

        <DataTable
          rows={filteredProducts.map((row, index) => ({
            ...row,
            rank: products.indexOf(row) + 1 || index + 1,
            revenue: money(row.revenue)
          }))}
          columns={[
            { key: "rank", label: "Rank" },
            { key: "product_id", label: "Product ID" },
            { key: "description", label: "Description" },
            { key: "revenue", label: "Revenue" }
          ]}
          limit={10}
        />
      </Panel>
    </>
  );
}
