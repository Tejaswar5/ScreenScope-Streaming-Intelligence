import { useEffect, useMemo, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { Search, SlidersHorizontal, X, ChevronLeft, ChevronRight, Download, GitCompareArrows, Sparkles } from 'lucide-react'
import api, { unwrap } from '../services/api'
import ContentCard from '../components/ContentCard'

const COMPARE_FIELDS = [
  ['Series or Movie', 'Format'], ['Release Year', 'Release year'], ['IMDb Score', 'IMDb score'],
  ['Genre', 'Genres'], ['Country', 'Country'], ['Runtime', 'Runtime'],
  ['View Rating', 'Content rating'], ['Director', 'Director'], ['Languages', 'Languages'],
]

export default function Discover() {
  const [searchParams, setSearchParams] = useSearchParams()
  const [filters, setFilters] = useState(null)
  const [result, setResult] = useState({ items: [], total: 0, page: 1, pages: 1, per_page: 24 })
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [q, setQ] = useState(searchParams.get('q') || '')
  const [type, setType] = useState(searchParams.get('type') || '')
  const [genre, setGenre] = useState(searchParams.get('genre') || '')
  const [country, setCountry] = useState(searchParams.get('country') || '')
  const [year, setYear] = useState(searchParams.get('year') || '')
  const [addedYear, setAddedYear] = useState(searchParams.get('added_year') || '')
  const [runtime, setRuntime] = useState(searchParams.get('runtime') || '')
  const [minRating, setMinRating] = useState(searchParams.get('min_rating') || '')
  const [maxRating, setMaxRating] = useState(searchParams.get('max_rating') || '')
  const [sort, setSort] = useState(searchParams.get('sort') || 'title')
  const [semantic, setSemantic] = useState(searchParams.get('mode') === 'semantic')
  const [compareIds, setCompareIds] = useState([])
  const [compareItems, setCompareItems] = useState([])
  const page = Number(searchParams.get('page') || 1)

  const params = useMemo(() => ({
    q, type, genre, country, year, added_year: addedYear, runtime,
    min_rating: minRating, max_rating: maxRating, sort, page, per_page: 24,
  }), [q, type, genre, country, year, addedYear, runtime, minRating, maxRating, sort, page])

  // Keep controls in sync when users navigate with browser back/forward buttons.
  useEffect(() => {
    setQ(searchParams.get('q') || '')
    setType(searchParams.get('type') || '')
    setGenre(searchParams.get('genre') || '')
    setCountry(searchParams.get('country') || '')
    setYear(searchParams.get('year') || '')
    setAddedYear(searchParams.get('added_year') || '')
    setRuntime(searchParams.get('runtime') || '')
    setMinRating(searchParams.get('min_rating') || '')
    setMaxRating(searchParams.get('max_rating') || '')
    setSort(searchParams.get('sort') || 'title')
    setSemantic(searchParams.get('mode') === 'semantic')
  }, [searchParams])

  useEffect(() => {
    api.get('/filters').then((r) => setFilters(unwrap(r))).catch((e) => setError(e.message))
  }, [])

  useEffect(() => {
    let live = true
    setLoading(true)
    setError('')
    const path = semantic && q.trim().length >= 2 ? '/search/semantic' : '/content'
    api.get(path, { params }).then((r) => {
      if (live) setResult(unwrap(r))
    }).catch((e) => {
      if (live) setError(e.message)
    }).finally(() => {
      if (live) setLoading(false)
    })
    return () => { live = false }
  }, [params, semantic])

  useEffect(() => {
    let live = true
    if (!compareIds.length) { setCompareItems([]); return undefined }
    api.get('/content', { params: { ids: compareIds.join(',') } })
      .then((response) => { if (live) setCompareItems(unwrap(response) || []) })
      .catch((e) => { if (live) setError(e.message) })
    return () => { live = false }
  }, [compareIds])

  const apply = (next = {}) => {
    const updated = { ...Object.fromEntries(searchParams.entries()), ...next }
    if (!Object.prototype.hasOwnProperty.call(next, 'page')) updated.page = '1'
    Object.entries(updated).forEach(([key, value]) => { if (!String(value ?? '').trim()) delete updated[key] })
    setSearchParams(updated)
  }

  const clear = () => {
    setQ(''); setType(''); setGenre(''); setCountry(''); setYear(''); setAddedYear('')
    setRuntime(''); setMinRating(''); setMaxRating(''); setSort('title'); setSemantic(false)
    setCompareIds([]); setNotice(''); setSearchParams({})
  }

  const exportCsv = async () => {
    try {
      const res = await api.get('/content/export.csv', { params, responseType: 'blob' })
      const url = URL.createObjectURL(res.data)
      const a = document.createElement('a'); a.href = url; a.download = 'screenscope_catalog_export.csv'; a.click()
      URL.revokeObjectURL(url)
    } catch (e) { setError(e.message) }
  }

  const toggleCompare = (id) => {
    setNotice('')
    setCompareIds((current) => {
      if (current.includes(id)) return current.filter((item) => item !== id)
      if (current.length >= 3) { setNotice('Compare up to three titles at a time. Remove one title to add another.'); return current }
      return [...current, id]
    })
  }

  const currentItems = result.items || []
  const pageNumber = result.page || page
  const totalPages = result.pages || 1

  return <div className="page-stack">
    <section className="page-intro"><div><div className="eyebrow">THE CONTENT LIBRARY</div><h1>Discover <em>titles.</em></h1><p>Search and filter the catalog snapshot across formats, genres, countries, dates and ratings.</p></div><div className="discover-header-actions"><Link className="btn btn-secondary" to="/recommendations"><Sparkles size={15}/> For you</Link><button className="btn btn-secondary" onClick={exportCsv}><Download size={16}/> Export filtered CSV</button></div></section>
    <section className="filter-bar">
      <div className="search-field"><Search size={18}/><input value={q} onChange={(e) => { setQ(e.target.value); apply({ q: e.target.value }) }} placeholder="Search titles, cast, directors, genres…" aria-label="Search catalog"/>{q && <button onClick={() => { setQ(''); apply({ q: '' }) }} aria-label="Clear search"><X size={15}/></button>}</div>
      <div className="filter-controls">
        <select aria-label="Content format" value={type} onChange={(e) => { setType(e.target.value); apply({ type: e.target.value }) }}><option value="">All formats</option>{(filters?.types || []).map((v) => <option key={v} value={v}>{v}</option>)}</select>
        <select aria-label="Genre" value={genre} onChange={(e) => { setGenre(e.target.value); apply({ genre: e.target.value }) }}><option value="">All genres</option>{(filters?.genres || []).map((v) => <option key={v} value={v}>{v}</option>)}</select>
        <select aria-label="Country" value={country} onChange={(e) => { setCountry(e.target.value); apply({ country: e.target.value }) }}><option value="">All countries</option>{(filters?.countries || []).map((v) => <option key={v} value={v}>{v}</option>)}</select>
        <select aria-label="Release year" value={year} onChange={(e) => { setYear(e.target.value); apply({ year: e.target.value }) }}><option value="">Any release year</option>{(filters?.years || []).slice().reverse().map((v) => <option key={v} value={v}>{v}</option>)}</select>
        <select aria-label="Netflix added year" value={addedYear} onChange={(e) => { setAddedYear(e.target.value); apply({ added_year: e.target.value }) }}><option value="">Any Netflix added year</option>{(filters?.added_years || []).slice().reverse().map((v) => <option key={v} value={v}>{v}</option>)}</select>
        <select aria-label="Runtime" value={runtime} onChange={(e) => { setRuntime(e.target.value); apply({ runtime: e.target.value }) }}><option value="">Any runtime</option>{(filters?.runtimes || []).map((v) => <option key={v} value={v}>{v}</option>)}</select>
        <select aria-label="Sort results" value={sort} onChange={(e) => { setSort(e.target.value); apply({ sort: e.target.value }) }}><option value="title">Title A–Z</option><option value="rating">IMDb score</option><option value="year">Release year</option><option value="latest">Recently added</option><option value="votes">IMDb votes</option></select>
        <button className="clear-filters" onClick={clear}><SlidersHorizontal size={15}/> Reset</button>
      </div>
      <div className="advanced-filter-row"><label>Minimum IMDb <input aria-label="Minimum IMDb rating" type="number" min="0" max="10" step="0.1" value={minRating} onChange={(e) => { setMinRating(e.target.value); apply({ min_rating: e.target.value }) }}/></label><label>Maximum IMDb <input aria-label="Maximum IMDb rating" type="number" min="0" max="10" step="0.1" value={maxRating} onChange={(e) => { setMaxRating(e.target.value); apply({ max_rating: e.target.value }) }}/></label><label className="semantic-toggle"><input type="checkbox" checked={semantic} onChange={(e) => { setSemantic(e.target.checked); apply({ mode: e.target.checked ? 'semantic' : '' }) }}/> <Sparkles size={14}/> Relevance search</label><span className="muted-caption">Relevance search ranks TF-IDF matches across catalog metadata; it is not an embedding model.</span></div>
    </section>
    <div className="results-heading"><div><b>{(result.total || 0).toLocaleString('en-IN')}</b> titles found <span>· Page {pageNumber} of {totalPages}</span></div><span className="muted-caption">{semantic && q.trim().length >= 2 ? 'Ranked by metadata relevance' : 'Results from the loaded dataset'}</span></div>
    {notice && <div className="alert alert-info">{notice}</div>}{error && <div className="alert alert-error">{error}</div>}
    {loading ? <div className="loading-grid" aria-label="Loading catalog results">{Array.from({ length: 8 }, (_, i) => <div key={i} className="card-skeleton"/>)}</div> : currentItems.length ? <div className="content-grid">{currentItems.map((item) => <ContentCard key={item.content_id} item={item} onCompare={toggleCompare} isCompared={compareIds.includes(item.content_id)}/>)}</div> : <div className="empty-state"><Search size={30}/><h3>No titles matched those filters</h3><p>Try a broader search or clear some filters.</p><button className="btn btn-secondary" onClick={clear}>Clear filters</button></div>}
    <div className="pagination"><span>Showing {currentItems.length ? ((pageNumber - 1) * (result.per_page || 24)) + 1 : 0}–{Math.min(pageNumber * (result.per_page || 24), result.total || 0)} of {(result.total || 0).toLocaleString('en-IN')}</span><div><button disabled={pageNumber <= 1 || loading} onClick={() => apply({ page: String(pageNumber - 1) })}><ChevronLeft size={17}/> Previous</button><button disabled={pageNumber >= totalPages || loading} onClick={() => apply({ page: String(pageNumber + 1) })}>Next <ChevronRight size={17}/></button></div></div>
    {compareIds.length > 0 && <section className="panel compare-panel"><div className="panel-heading"><div><span className="eyebrow">SIDE-BY-SIDE</span><h3>Compare titles ({compareIds.length}/3)</h3></div><button className="btn btn-secondary" onClick={() => { setCompareIds([]); setCompareItems([]) }}>Clear comparison</button></div>{compareItems.length ? <div className="table-scroll"><table className="compare-table"><thead><tr><th>Attribute</th>{compareItems.map((item) => <th key={item.content_id}>{item.Title}</th>)}</tr></thead><tbody>{COMPARE_FIELDS.map(([field, label]) => <tr key={field}><th>{label}</th>{compareItems.map((item) => <td key={item.content_id}>{item[field] ?? '—'}</td>)}</tr>)}</tbody></table></div> : <div className="loading-block">Loading selected titles…</div>}</section>}
    <div className="compare-hint"><GitCompareArrows size={14}/> Select up to three titles using Compare to inspect their metadata side by side.</div>
  </div>
}
