import { BookmarkPlus, Info, Play, Star } from 'lucide-react'
import { Link } from 'react-router-dom'
import { useState } from 'react'
import { useAuth } from '../context/AuthContext'
import api from '../services/api'

const safeUrl = (value) => {
  try { const url = new URL(value); return url.protocol === 'https:' ? url.href : '' } catch { return '' }
}

export default function HeroSection({ item }) {
  const [feedback, setFeedback] = useState('')
  const { user } = useAuth()
  if (!item) return <section className="stream-hero stream-hero-empty"><div><span className="hero-kicker">SCREENSCOPE ORIGINAL DISCOVERY</span><h1>Find your next favourite.</h1><p>Explore a catalog of movies and series with data-backed discovery.</p><Link className="stream-button stream-button-light" to="/discover"><SearchIcon/> Explore catalog</Link></div></section>
  const backdrop = safeUrl(item.Image) || safeUrl(item.Poster)
  const watch = safeUrl(item['Netflix Link'])
  const trailer = safeUrl(item['TMDb Trailer'])
  const genres = (item.Genre || '').split(',').map((x) => x.trim()).filter(Boolean).slice(0, 3)
  const save = async () => {
    if (!user) { setFeedback('Sign in to add titles to My List.'); return }
    try { await api.post(`/watchlist/${item.content_id}`); setFeedback('Added to My List.') }
    catch (error) { setFeedback(error.message) }
  }
  return <section className="stream-hero" style={backdrop ? { '--hero-image': `url("${backdrop}")` } : undefined}>
    <div className="stream-hero-content">
      <span className="hero-kicker">SCREENSCOPE PICK</span>
      <h1>{item.Title}</h1>
      <div className="hero-meta"><span>{item['Release Year'] || 'Year unavailable'}</span><span>{item['Series or Movie'] || 'Title'}</span>{item['IMDb Score'] != null && <span className="hero-rating"><Star size={14} fill="currentColor"/> {Number(item['IMDb Score']).toFixed(1)} IMDb</span>}</div>
      {genres.length > 0 && <div className="hero-genres">{genres.map((genre) => <span key={genre}>{genre}</span>)}</div>}
      <p>{item.Summary || 'Explore the title details, metadata and recommendations from the catalog.'}</p>
      <div className="stream-hero-actions">
        {watch && <a className="stream-button stream-button-light" href={watch} target="_blank" rel="noopener noreferrer"><Play size={17} fill="currentColor"/> Watch Now</a>}
        {trailer && <a className="stream-button stream-button-dark" href={trailer} target="_blank" rel="noopener noreferrer"><Play size={16}/> Trailer</a>}
        {!watch && !trailer && <Link className="stream-button stream-button-dark" to={`/title/${item.content_id}`}><Info size={17}/> View Details</Link>}
        <button className="stream-button stream-button-outline" onClick={save}><BookmarkPlus size={17}/> My List</button>
        <Link className="hero-details-link" to={`/title/${item.content_id}`}>More details</Link>
      </div>
      <small className="hero-availability-note">Provider and trailer links are shown only when present in the source dataset. Availability may vary.</small>
      {feedback && <span className="hero-feedback" role="status">{feedback}</span>}
    </div>
  </section>
}
function SearchIcon(){ return <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><circle cx="11" cy="11" r="7"/><path d="m20 20-4-4"/></svg> }
