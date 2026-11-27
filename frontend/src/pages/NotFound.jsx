import { Link } from 'react-router-dom'
export default function NotFound(){return <div className="empty-state"><h1>404</h1><h3>This page isn't in the catalog.</h3><p>The route may have moved or the link is unavailable.</p><Link to="/" className="btn btn-primary">Back to overview</Link></div>}
