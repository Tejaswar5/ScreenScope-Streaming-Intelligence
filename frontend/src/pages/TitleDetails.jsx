import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { ArrowLeft, BookmarkPlus, CalendarDays, Clock3, Globe2, Star, Sparkles, Play, ExternalLink } from 'lucide-react'
import api, { unwrap } from '../services/api'
import ContentCard from '../components/ContentCard'
import { useAuth } from '../context/AuthContext'

const safeUrl = (value) => {
  try { const url = new URL(value); return url.protocol === 'https:' ? url.href : '' } catch { return '' }
}

export default function TitleDetails() {
  const { id } = useParams()
  const [item, setItem] = useState(null)
  const [similar, setSimilar] = useState([])
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const { user } = useAuth()
  useEffect(() => {
    let active = true
    Promise.all([api.get(`/content/${id}`), api.get(`/recommendations/${id}`)]).then(([a, b]) => {
      if (active) { setItem(unwrap(a)); setSimilar(unwrap(b) || []) }
    }).catch((e) => { if (active) setError(e.message) })
    return () => { active = false }
  }, [id])
  const save = async () => {
    if (!user) { setNotice('Sign in to save this title to My List.'); return }
    try { await api.post(`/watchlist/${id}`); setNotice('Saved to My List.') }
    catch (e) { setNotice(e.message) }
  }
  if (error && !item) return <div className="empty-state"><h3>{error}</h3><Link to="/discover" className="btn btn-secondary">Back to discovery</Link></div>
  if (!item) return <div className="loading-block">Loading title details…</div>
  const poster = safeUrl(item.Image) || safeUrl(item.Poster)
  const watch = safeUrl(item['Netflix Link'])
  const trailer = safeUrl(item['TMDb Trailer'])
  const genres = (item.Genre || '').split(',').map((g) => g.trim()).filter(Boolean)
  return <div className="page-stack title-details-page">
    <Link to="/discover" className="back-link"><ArrowLeft size={16}/> Back to discovery</Link>
    <section className="detail-hero" style={poster ? { '--detail-image': `url("${poster}")` } : undefined}>
      <div className="detail-layout">
        <div className="detail-poster">{poster ? <img src={poster} alt={`${item.Title} artwork`}/> : <div className="poster-placeholder">{item.Title}</div>}</div>
        <div className="detail-copy">
          <div className="eyebrow">{item['Series or Movie']} · SCREENSCOPE CATALOG</div>
          <h1>{item.Title}</h1>
          <div className="detail-meta"><span><CalendarDays size={14}/>{item['Release Year'] || 'Year unavailable'}</span>{item.Runtime && <span><Clock3 size={14}/>{item.Runtime}</span>}{item['IMDb Score'] != null && <span className="rating"><Star size={14} fill="currentColor"/> IMDb {Number(item['IMDb Score']).toFixed(1)}</span>}</div>
          {genres.length > 0 && <div className="genre-chips">{genres.map((g) => <span key={g}>{g}</span>)}</div>}
          <p className="detail-summary">{item.Summary || 'No summary is available for this title in the supplied dataset.'}</p>
          <div className="detail-actions">
            {watch && <a className="stream-button stream-button-light" href={watch} target="_blank" rel="noopener noreferrer"><Play size={16} fill="currentColor"/> Watch Now <ExternalLink size={13}/></a>}
            {trailer && <a className="stream-button stream-button-dark" href={trailer} target="_blank" rel="noopener noreferrer"><Play size={15}/> Watch Trailer <ExternalLink size={13}/></a>}
            <button className="stream-button stream-button-outline" onClick={save}><BookmarkPlus size={16}/> Add to My List</button>
          </div>
          <small className="hero-availability-note">Links are taken from the supplied catalog metadata. Provider availability can change by region and over time.</small>
          {notice && <div className="inline-feedback" role="status">{notice}</div>}
          {!watch && !trailer && <div className="alert alert-info">No provider or trailer link is available for this title in the current dataset.</div>}
          <div className="detail-facts">{item.Director && <Fact label="Director" value={item.Director}/>} {item.Actors && <Fact label="Cast" value={item.Actors}/>} {item.Country && <Fact label="Country" value={item.Country}/>} {item['View Rating'] && <Fact label="Content rating" value={item['View Rating']}/>} {item.Languages && <Fact label="Languages" value={item.Languages}/>}</div>
        </div>
      </div>
    </section>
    <section><div className="section-heading"><div><div className="eyebrow">BASED ON CATALOG METADATA</div><h2>Similar titles</h2></div><span className="muted-caption"><Sparkles size={14}/> Content-based recommendations</span></div><div className="content-grid">{similar.map((title) => <ContentCard key={title.content_id} item={title}/>)}</div>{!similar.length && <div className="empty-state">No similar titles were found from the available metadata.</div>}</section>
  </div>
}
function Fact({ label, value }) { return <div><small>{label}</small><p>{value}</p></div> }
