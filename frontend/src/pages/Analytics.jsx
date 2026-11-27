import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { Bar, BarChart, CartesianGrid, Cell, Legend, Line, LineChart, Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { FileDown, ShieldAlert, TrendingUp } from 'lucide-react'
import api, { unwrap } from '../services/api'

const COLORS = ['#e50914', '#a80710', '#7e1118', '#555555', '#888888', '#b3b3b3', '#6a2025', '#d0d0d0']
export default function Analytics() {
  const [data, setData] = useState(null)
  const [insights, setInsights] = useState(null)
  const [forecast, setForecast] = useState(null)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)
  useEffect(() => {
    let live = true
    Promise.all([api.get('/analytics/overview'), api.get('/analytics/insights'), api.get('/analytics/release-forecast')])
      .then(([overview, insightResponse, forecastResponse]) => {
        if (!live) return
        setData(unwrap(overview)); setInsights(unwrap(insightResponse)); setForecast(unwrap(forecastResponse))
      }).catch((e) => { if (live) setError(e.message) }).finally(() => { if (live) setLoading(false) })
    return () => { live = false }
  }, [])
  const download = async () => {
    try {
      const res = await api.get('/analytics/report.pdf', { responseType: 'blob' })
      const url = URL.createObjectURL(res.data); const a = document.createElement('a')
      a.href = url; a.download = 'screenscope_catalog_analytics_report.pdf'; a.click(); URL.revokeObjectURL(url)
    } catch (e) { setError(e.message) }
  }
  if (loading) return <div className="loading-block" role="status">Building analytics from your dataset…</div>
  if (error) return <div className="page-stack"><div className="alert alert-error" role="alert">{error}</div><button className="btn btn-secondary" onClick={() => window.location.reload()}>Retry analytics</button></div>
  const d = data || {}, stats = d.stats || {}
  const genres = (d.top_genres?.labels || []).map((name, i) => ({ name, count: d.top_genres.values[i] }))
  const countries = (d.top_countries?.labels || []).map((name, i) => ({ name, count: d.top_countries.values[i] }))
  const years = (d.release_years?.labels || []).map((year, i) => ({ year, count: d.release_years.values[i] }))
  const types = (d.type_distribution?.labels || []).map((name, i) => ({ name, count: d.type_distribution.values[i] }))
  return <div className="page-stack">
    <section className="page-intro"><div><div className="eyebrow">EXPLORE THE NUMBERS</div><h1>Catalog <em>analytics.</em></h1><p>Explore the distribution, diversity, ratings and metadata patterns in the loaded catalog.</p></div><div className="analytics-header-actions"><Link className="btn btn-secondary" to="/dataset">Dataset Studio</Link><button className="btn btn-secondary" onClick={download}><FileDown size={16}/> Download PDF report</button></div></section>
    <section className="kpi-grid kpi-grid-four"><Kpi label="Total titles" value={stats.total_titles}/><Kpi label="Movies" value={stats.movies}/><Kpi label="Series & TV" value={stats.tv_shows}/><Kpi label="Average IMDb" value={stats.average_imdb_score ?? 'N/A'}/></section>
    <section className="analytics-grid">
      <Chart title="Genre distribution" subtitle="Most frequent genre tags"><ResponsiveContainer width="100%" height="100%"><BarChart data={genres} layout="vertical" margin={{ left: 15, right: 18, top: 5, bottom: 5 }}><CartesianGrid stroke="#282b33" strokeDasharray="3 3" horizontal={false}/><XAxis type="number" tick={{ fill: '#8f96a3', fontSize: 10 }} axisLine={false} tickLine={false}/><YAxis type="category" dataKey="name" width={105} tick={{ fill: '#b5bac5', fontSize: 11 }} axisLine={false} tickLine={false}/><Tooltip contentStyle={{ background: '#171a21', border: '1px solid #343946', borderRadius: 9 }}/><Bar dataKey="count" fill="#e50914" radius={[0, 5, 5, 0]}/></BarChart></ResponsiveContainer></Chart>
      <Chart title="Release-year trend" subtitle="Catalog records grouped by original release year"><ResponsiveContainer width="100%" height="100%"><LineChart data={years} margin={{ left: 0, right: 10, top: 10, bottom: 5 }}><CartesianGrid stroke="#282b33" strokeDasharray="3 3"/><XAxis dataKey="year" minTickGap={28} tick={{ fill: '#8f96a3', fontSize: 10 }} axisLine={false} tickLine={false}/><YAxis tick={{ fill: '#8f96a3', fontSize: 10 }} axisLine={false} tickLine={false}/><Tooltip contentStyle={{ background: '#171a21', border: '1px solid #343946', borderRadius: 9 }}/><Line type="monotone" dataKey="count" stroke="#e50914" strokeWidth={2.4} dot={false} activeDot={{ r: 5 }}/></LineChart></ResponsiveContainer></Chart>
      <Chart title="Content format mix" subtitle="Movies compared with series"><ResponsiveContainer width="100%" height="100%"><PieChart><Pie data={types} dataKey="count" nameKey="name" innerRadius={68} outerRadius={104} paddingAngle={4}>{types.map((v, i) => <Cell key={v.name} fill={COLORS[i % COLORS.length]}/>)}</Pie><Tooltip contentStyle={{ background: '#171a21', border: '1px solid #343946', borderRadius: 9 }}/><Legend wrapperStyle={{ fontSize: 12, color: '#a9afba' }}/></PieChart></ResponsiveContainer></Chart>
      <Chart title="Top countries" subtitle="Country tag appearances across titles"><ResponsiveContainer width="100%" height="100%"><BarChart data={countries} margin={{ left: 0, right: 5, top: 5, bottom: 50 }}><CartesianGrid stroke="#282b33" strokeDasharray="3 3" vertical={false}/><XAxis dataKey="name" angle={-35} textAnchor="end" interval={0} tick={{ fill: '#8f96a3', fontSize: 10 }} axisLine={false} tickLine={false}/><YAxis tick={{ fill: '#8f96a3', fontSize: 10 }} axisLine={false} tickLine={false}/><Tooltip contentStyle={{ background: '#171a21', border: '1px solid #343946', borderRadius: 9 }}/><Bar dataKey="count" fill="#8c3942" radius={[5, 5, 0, 0]}/></BarChart></ResponsiveContainer></Chart>
    </section>
    <section className="panel business-insights"><div className="panel-heading"><div><span className="eyebrow">DECISION SUPPORT</span><h3>Business insights from this snapshot</h3></div><span className="status-pill success">Dataset-derived</span></div>
      <div className="insight-cards"><div className="insight-card"><small>Top genre tag</small><b>{insights?.top_genres?.[0]?.genre || 'Not available'}</b><span>{Number(insights?.top_genres?.[0]?.tag_appearances || 0).toLocaleString('en-IN')} tag appearances</span></div><div className="insight-card"><small>IMDb score coverage</small><b>{Number(insights?.rated_titles || 0).toLocaleString('en-IN')}</b><span>of {Number(insights?.total_titles || 0).toLocaleString('en-IN')} catalog records</span></div><div className="insight-card"><small>Mean IMDb score</small><b>{insights?.average_imdb ?? 'N/A'}</b><span>Among records with a rating</span></div></div>
      <div className="insight-columns"><div><h4>Average rating by format</h4>{(insights?.rating_by_format || []).map((row) => <div className="quality-row" key={row.type}><span>{row.type} · {row.rated_titles.toLocaleString('en-IN')} rated</span><b>{row.mean_imdb ?? 'N/A'}</b></div>)}</div><div><h4>Largest metadata gaps</h4>{(insights?.metadata_gaps || []).map((row) => <div className="quality-row" key={row.field}><span>{row.field}</span><b>{row.missing_pct}% missing</b></div>)}</div></div>
      <p className="footnote">{insights?.interpretation_note}</p>
    </section>
    <section className="panel forecast-panel"><div className="panel-heading"><div><span className="eyebrow">EXPERIMENTAL MODEL CHECK</span><h3>Release-trend forecast assessment</h3></div><TrendingUp size={20} className="subtle-icon"/></div>
      {forecast?.status === 'validated' ? <><p>{forecast.message}</p><div className="table-scroll"><table><thead><tr><th>Year</th><th>Estimated catalog releases</th><th>Validation interval</th></tr></thead><tbody>{forecast.forecast.map((row) => <tr key={row.year}><td>{row.year}</td><td>{row.estimate.toLocaleString('en-IN')}</td><td>{row.lower.toLocaleString('en-IN')}–{row.upper.toLocaleString('en-IN')}</td></tr>)}</tbody></table></div></> : <div className="forecast-withheld"><ShieldAlert size={22}/><div><b>Forecast withheld to avoid misleading projections</b><p>{forecast?.message || 'Forecast diagnostics are not available.'}</p>{forecast?.validation && <small>Holdout MAE: {forecast.validation.mae} · Last-year baseline MAE: {forecast.validation.naive_baseline_mae} · Model improvement: {forecast.validation.improvement_vs_naive}%</small>}</div></div>}
      <p className="footnote">{forecast?.scope || 'The model only evaluates catalog title release-year counts. It does not forecast views, watch time, user engagement, demand or revenue.'}</p>
    </section>
    <div className="footnote">Dataset caveat: country and genre fields may contain multiple comma-separated values per title. Counts represent tag appearances, not mutually exclusive title groups.</div>
  </div>
}
function Kpi({ label, value }) { return <div className="kpi-card"><span>{label}</span><b>{Number.isFinite(Number(value)) && value !== null ? Number(value).toLocaleString('en-IN') : value}</b></div> }
function Chart({ title, subtitle, children }) { return <section className="panel analytics-panel"><div className="panel-heading"><div><h3>{title}</h3><small>{subtitle}</small></div></div><div className="analytics-chart">{children}</div></section> }
