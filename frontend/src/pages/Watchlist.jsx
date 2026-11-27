import { useEffect, useState } from 'react'
import { Bookmark, LogIn } from 'lucide-react'
import { Link } from 'react-router-dom'
import api,{unwrap} from '../services/api'
import ContentCard from '../components/ContentCard'
import {useAuth} from '../context/AuthContext'
export default function Watchlist(){const{user}=useAuth();const[items,setItems]=useState([]);const[error,setError]=useState('');const[loading,setLoading]=useState(true)
 useEffect(()=>{if(!user){setLoading(false);return}api.get('/watchlist').then(r=>setItems(unwrap(r))).catch(e=>setError(e.message)).finally(()=>setLoading(false))},[user])
 const remove=async(id)=>{try{await api.delete(`/watchlist/${id}`);setItems(old=>old.filter(item=>item.content_id!==id))}catch(e){setError(e.message)}}
 return <div className="page-stack"><section className="page-intro"><div><div className="eyebrow">YOUR SAVED COLLECTION</div><h1>My <em>List.</em></h1><p>Keep a personal collection of catalog titles worth coming back to.</p></div><div className="intro-icon"><Bookmark size={25}/></div></section>
 {!user?<div className="empty-state"><LogIn size={32}/><h3>Sign in to sync your list</h3><p>Your watchlist is saved to your account so it can follow you between sessions.</p><Link to="/login" className="btn btn-primary">Sign in</Link></div>:loading?<div className="loading-block">Loading your list…</div>:error?<div className="alert alert-error">{error}</div>:items.length?<div className="content-grid">{items.map(item=><ContentCard key={item.content_id} item={item} onRemove={remove}/>)}</div>:<div className="empty-state"><Bookmark size={32}/><h3>Your list is waiting</h3><p>Explore the catalog and save titles you want to revisit.</p><Link to="/discover" className="btn btn-primary">Discover titles</Link></div>}</div>
}
