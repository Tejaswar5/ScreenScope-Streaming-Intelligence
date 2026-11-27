import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { Sparkles, SlidersHorizontal } from 'lucide-react'
import api, { unwrap } from '../services/api'
import ContentCard from '../components/ContentCard'

export default function Recommendations() {
  const [filters, setFilters] = useState(null)
  const [filtersLoading, setFiltersLoading] = useState(true)
  const [genres, setGenres] = useState([])
  const [types, setTypes] = useState([])
  const [items, setItems] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    let live = true
    api.get('/filters')
      .then((response) => { if (live) setFilters(unwrap(response)) })
      .catch((requestError) => { if (live) setError(requestError.message) })
      .finally(() => { if (live) setFiltersLoading(false) })
    return () => { live = false }
  }, [])

  const toggle = (value, values, setter) => {
    setter(values.includes(value) ? values.filter((entry) => entry !== value) : [...values, value])
  }

  const run = async () => {
    setLoading(true)
    setError('')
    try {
      const response = await api.get('/recommendations/personalized', {
        params: { genres: genres.join(','), types: types.join(','), limit: 24 },
      })
      setItems(unwrap(response).items || [])
    } catch (requestError) {
      setError(requestError.message)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { run() }, [])

  return (
    <div className="page-stack">
      <section className="page-intro">
        <div>
          <div className="eyebrow">DISCOVERY, PERSONALIZED</div>
          <h1>Find your <em>next watch.</em></h1>
          <p>Choose catalog preferences to rank titles using metadata and available IMDb ratings. This is a transparent content match, not a prediction of personal taste.</p>
        </div>
        <div className="intro-icon"><Sparkles size={25} /></div>
      </section>

      <section className="panel preference-panel">
        <div className="panel-heading">
          <div><span className="eyebrow">TUNE YOUR DISCOVERY</span><h3>What are you in the mood for?</h3></div>
          <SlidersHorizontal size={19} className="subtle-icon" />
        </div>
        <div className="preference-group">
          <label>Genres</label>
          {filtersLoading ? <div className="loading-block" role="status">Loading available genres…</div> : (
            <div className="chip-select">
              {(filters?.genres || []).slice(0, 32).map((genre) => (
                <button key={genre} type="button" aria-pressed={genres.includes(genre)} onClick={() => toggle(genre, genres, setGenres)} className={genres.includes(genre) ? 'selected' : ''}>{genre}</button>
              ))}
            </div>
          )}
        </div>
        <div className="preference-group">
          <label>Format</label>
          <div className="chip-select">
            {(filters?.types || []).map((type) => (
              <button key={type} type="button" aria-pressed={types.includes(type)} onClick={() => toggle(type, types, setTypes)} className={types.includes(type) ? 'selected' : ''}>{type}</button>
            ))}
          </div>
        </div>
        <div className="preference-actions">
          <span className="muted-caption">{genres.length} genres · {types.length} formats selected</span>
          <button className="btn btn-primary" type="button" onClick={run} disabled={loading || filtersLoading}>
            <Sparkles size={16} />{loading ? 'Finding matches…' : 'Generate recommendations'}
          </button>
        </div>
      </section>

      {error && <div className="alert alert-error" role="alert">{error} <button className="text-link" type="button" onClick={run}>Try again</button></div>}
      <div className="section-heading">
        <div><div className="eyebrow">CATALOG MATCHES</div><h2>Recommended for exploration</h2></div>
        <span className="muted-caption">{items.length} titles</span>
      </div>
      {loading ? <div className="loading-block" role="status">Ranking catalog titles…</div> : items.length ? (
        <div className="content-grid">{items.map((item) => <ContentCard key={item.content_id} item={item} />)}</div>
      ) : (
        <div className="empty-state"><Sparkles size={30}/><h3>No recommendations matched</h3><p>Try a different combination of genres or formats. You can also explore the complete catalog.</p><Link to="/discover" className="btn btn-secondary">Open discovery</Link></div>
      )}
    </div>
  )
}
