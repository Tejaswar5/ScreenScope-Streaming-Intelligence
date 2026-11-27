import { useRef } from 'react'
import { ChevronLeft, ChevronRight } from 'lucide-react'
import { Link } from 'react-router-dom'
import ContentCard from './ContentCard'

export default function ContentRow({ title, subtitle, items = [], viewAll = '/discover', onRemove }) {
  const railRef = useRef(null)
  if (!items.length) return null
  const scroll = (direction) => railRef.current?.scrollBy({ left: direction * Math.max(360, railRef.current.clientWidth * 0.78), behavior: 'smooth' })
  return <section className="stream-row">
    <div className="stream-row-heading">
      <div><h2>{title}</h2>{subtitle && <p>{subtitle}</p>}</div>
      <div className="stream-row-controls">
        <Link to={viewAll} className="row-view-all">Explore all</Link>
        <button type="button" aria-label={`Scroll ${title} left`} onClick={() => scroll(-1)}><ChevronLeft size={18}/></button>
        <button type="button" aria-label={`Scroll ${title} right`} onClick={() => scroll(1)}><ChevronRight size={18}/></button>
      </div>
    </div>
    <div className="content-rail" ref={railRef}>
      {items.map((item) => <ContentCard key={item.content_id} item={item} compact onRemove={onRemove}/>) }
    </div>
  </section>
}
