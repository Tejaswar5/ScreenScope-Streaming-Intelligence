import { useEffect, useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import { ArrowRight, Clapperboard, Search, Sparkles } from 'lucide-react'
import api, { unwrap } from '../services/api'
import { useAuth } from '../context/AuthContext'
import HeroSection from '../components/HeroSection'
import ContentRow from '../components/ContentRow'

function itemsFrom(response) { return unwrap(response)?.items || [] }
export default function Dashboard() {
  const { user } = useAuth()
  const [catalog, setCatalog] = useState({ popular: [], movies: [], series: [], latest: [], genres: [], watchlist: [] })
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const hero = useMemo(() => catalog.popular.find((item) => item.Image || item.Poster) || catalog.movies[0] || catalog.series[0], [catalog])

  useEffect(() => {
    let live = true
    const requests = [
      api.get('/content', { params: { page: 1, per_page: 20, sort: 'votes' } }),
      api.get('/content', { params: { page: 1, per_page: 20, type: 'Movie', sort: 'rating' } }),
      api.get('/content', { params: { page: 1, per_page: 20, type: 'Series', sort: 'rating' } }),
      api.get('/content', { params: { page: 1, per_page: 20, sort: 'latest' } }),
      api.get('/analytics/overview'),
    ]
    if (user) requests.push(api.get('/watchlist'))
    Promise.all(requests).then((responses) => {
      if (!live) return
      const overview = unwrap(responses[4])
      const topGenre = overview?.top_genres?.labels?.[0]
      setCatalog({
        popular: itemsFrom(responses[0]), movies: itemsFrom(responses[1]), series: itemsFrom(responses[2]),
        latest: itemsFrom(responses[3]), genres: topGenre ? [topGenre] : [],
        watchlist: user ? (unwrap(responses[5]) || []) : [],
      })
    }).catch((err) => { if (live) setError(err.message) }).finally(() => { if (live) setLoading(false) })
    return () => { live = false }
  }, [user])

  const removeFromList = async (id) => {
    try { await api.delete(`/watchlist/${id}`); setCatalog((old) => ({ ...old, watchlist: old.watchlist.filter((item) => item.content_id !== id) })) }
    catch (err) { setError(err.message) }
  }

  return <div className="stream-home">
    <HeroSection item={hero}/>
    {error && <div className="alert alert-error">{error}</div>}
    <div className="home-welcome-line"><div><span className="home-eyebrow">YOUR NEXT WATCH STARTS HERE</span><h2>Explore the collection</h2></div><Link to="/discover" className="home-search-link"><Search size={16}/> Search all titles <ArrowRight size={15}/></Link></div>
    {loading ? <div className="stream-loading" role="status">Loading catalog collections…</div> : <>
      <ContentRow title="Popular Picks" subtitle="Ordered by IMDb vote count in the supplied dataset" items={catalog.popular}/>
      <ContentRow title="Top Rated Movies" subtitle="Movies with the highest available IMDb ratings" items={catalog.movies} viewAll="/discover?type=Movie&sort=rating"/>
      <ContentRow title="Series to Explore" subtitle="Series with the highest available IMDb ratings" items={catalog.series} viewAll="/discover?type=Series&sort=rating"/>
      <ContentRow title="Recently Added to the Catalog" subtitle="Sorted by the Netflix release date recorded in the dataset" items={catalog.latest} viewAll="/discover?sort=latest"/>
      {catalog.watchlist.length > 0 && <ContentRow title="My List" subtitle="Your saved titles" items={catalog.watchlist} viewAll="/watchlist" onRemove={removeFromList}/>}
    </>}
    <section className="home-discovery-callout"><div className="home-discovery-icon"><Clapperboard size={20}/></div><div><b>Discover something specific</b><p>Filter the catalog by format, genre, country, year and rating.</p></div><Link to="/discover" className="stream-button stream-button-dark">Open Discover <ArrowRight size={15}/></Link></section>
    <section className="home-analyst-callout"><Sparkles size={18}/><span>Want to explore the dataset in plain language?</span><Link to="/ai-analyst">Ask the AI Analyst</Link></section>
  </div>
}
