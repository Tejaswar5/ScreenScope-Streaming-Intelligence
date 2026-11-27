import { Link } from 'react-router-dom'
import { BookmarkPlus, Star, Film, Trash2, Play, Info } from 'lucide-react'
import api from '../services/api'
import { useAuth } from '../context/AuthContext'
import { useState } from 'react'

const safeUrl = (value) => {
  try { const url = new URL(value); return url.protocol === 'https:' ? url.href : '' } catch { return '' }
}

export default function ContentCard({ item, compact = false, onRemove, onCompare, isCompared = false }) {
  const [saved, setSaved] = useState(false)
  const [message, setMessage] = useState('')
  const [posterFallback, setPosterFallback] = useState(false)
  const [imageFailed, setImageFailed] = useState(false)
  const { user } = useAuth()
  const image = posterFallback ? item.Poster : (item.Image || item.Poster)
  const handleImageError = () => {
    if (!posterFallback && item.Poster && item.Poster !== image) setPosterFallback(true)
    else setImageFailed(true)
  }
  const watch = safeUrl(item['Netflix Link'])
  const trailer = safeUrl(item['TMDb Trailer'])
  const add = async () => {
    if (!user) { setMessage('Sign in to save titles'); return }
    try { await api.post(`/watchlist/${item.content_id}`); setSaved(true); setMessage('Saved to My List') }
    catch (error) { setMessage(error.message) }
  }
  return <article className={`content-card ${compact ? 'content-card-compact' : ''}`}>
    <div className="poster-wrap">
      <Link to={`/title/${item.content_id}`} className="poster-image-link" aria-label={`View details for ${item.Title}`}>
        {image && !imageFailed ? <img src={image} alt={`${item.Title} artwork`} loading="lazy" onError={handleImageError}/>: <div className="poster-placeholder"><Film size={24}/><span>{item.Title?.slice(0, 30)}</span></div>}
      </Link>
      <span className="poster-type">{item['Series or Movie'] || 'Title'}</span>
      <div className="poster-hover-actions">
        <Link to={`/title/${item.content_id}`} className="poster-action poster-action-details"><Info size={15}/> Details</Link>
        {watch && <a href={watch} target="_blank" rel="noopener noreferrer" className="poster-action poster-action-watch"><Play size={14} fill="currentColor"/> Watch</a>}
        {trailer && <a href={trailer} target="_blank" rel="noopener noreferrer" className="poster-action poster-action-trailer"><Play size={14}/> Trailer</a>}
      </div>
    </div>
    <div className="content-info">
      <div className="content-title-row"><Link to={`/title/${item.content_id}`} className="content-title">{item.Title}</Link>
        <div className="content-card-actions">
          <button onClick={onRemove ? () => onRemove(item.content_id) : add} className={`save-mini ${saved ? 'saved' : ''}`} aria-label={onRemove ? 'Remove from My List' : 'Add to My List'} title={onRemove ? 'Remove from My List' : 'Add to My List'}>{onRemove ? <Trash2 size={15}/> : <BookmarkPlus size={16}/>}</button>
          {onCompare && <button onClick={() => onCompare(item.content_id)} className={`compare-mini ${isCompared ? 'selected' : ''}`} aria-label={`${isCompared ? 'Remove' : 'Add'} ${item.Title} ${isCompared ? 'from' : 'to'} comparison`} title="Compare title">⇄</button>}
        </div>
      </div>
      <div className="content-meta"><span>{item['Release Year'] || 'Year n/a'}</span>{item['IMDb Score'] != null && <span className="rating"><Star size={12} fill="currentColor"/> {Number(item['IMDb Score']).toFixed(1)}</span>}</div>
      {!compact && <p>{item.Genre || 'Genre not listed'}</p>}
      {((item.recommendation_reasons?.length ? item.recommendation_reasons : item.preference_reasons) || []).length > 0 && <div className="recommendation-reasons">{((item.recommendation_reasons?.length ? item.recommendation_reasons : item.preference_reasons) || []).slice(0, 2).map((reason) => <span key={reason}>{reason}</span>)}</div>}
      {Number.isFinite(Number(item.semantic_score)) && <small className="semantic-score">Metadata relevance · {Number(item.semantic_score).toFixed(1)}</small>}
      {message && <small className="inline-feedback" role="status">{message}</small>}
    </div>
  </article>
}
