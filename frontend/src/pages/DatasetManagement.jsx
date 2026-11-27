import { useCallback, useEffect, useState } from 'react'
import { AlertTriangle, CheckCircle2, Database, FileSpreadsheet, FileUp, RefreshCw } from 'lucide-react'
import api, { unwrap } from '../services/api'
import { useAuth } from '../context/AuthContext'
import { Link } from 'react-router-dom'

export default function DatasetManagement() {
  const { user } = useAuth()
  const [file, setFile] = useState(null)
  const [history, setHistory] = useState([])
  const [preview, setPreview] = useState(null)
  const [status, setStatus] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const [loading, setLoading] = useState(true)

  const load = useCallback(async () => {
    setLoading(true); setError('')
    try {
      const previewRequest = api.get('/datasets/preview')
      const requests = user?.is_admin ? [api.get('/datasets/imports'), previewRequest] : [previewRequest]
      const responses = await Promise.all(requests)
      if (user?.is_admin) { setHistory(unwrap(responses[0]) || []); setPreview(unwrap(responses[1])) }
      else setPreview(unwrap(responses[0]))
    } catch (e) { setError(e.message) }
    finally { setLoading(false) }
  }, [user?.is_admin])

  useEffect(() => { load() }, [load])

  const upload = async (event) => {
    event.preventDefault()
    if (!file || !user?.is_admin) return
    setBusy(true); setError(''); setStatus('Validating file…')
    const form = new FormData(); form.append('file', file)
    try {
      const result = unwrap(await api.post('/datasets/import', form, { timeout: 120000 }))
      setStatus(`Imported ${result.rows_loaded.toLocaleString()} records from ${result.filename}.`)
      setFile(null); event.target.reset(); await load()
    } catch (e) { setStatus(''); setError(e.message) }
    finally { setBusy(false) }
  }

  return <div className="page-stack">
    <section className="page-intro"><div><div className="eyebrow">DATA OPERATIONS</div><h1>Dataset <em>studio.</em></h1><p>Inspect the catalog source and safely validate a replacement CSV or Excel dataset.</p></div><div className="intro-icon"><Database size={25}/></div></section>
    <div className="dataset-layout">
      <section className="panel upload-panel"><div className="panel-heading"><div><span className="eyebrow">NEW DATASET</span><h3>Import a catalog file</h3></div><FileSpreadsheet size={20} className="subtle-icon"/></div>
        {!user ? <div className="auth-notice"><AlertTriangle size={18}/> Sign in to upload and manage datasets. <Link to="/login">Sign in</Link></div> : !user.is_admin ? <div className="auth-notice"><AlertTriangle size={18}/> Dataset replacement is restricted to administrator accounts. Configure your registered email in <code>ADMIN_EMAILS</code> in the backend environment.</div> : <form onSubmit={upload}><label className="upload-drop"><input type="file" accept=".csv,.xlsx" onChange={(e) => setFile(e.target.files?.[0] || null)}/><FileUp size={28}/><b>{file?.name || 'Choose CSV or XLSX file'}</b><span>Maximum file size: 20 MB · Required columns: Title, Series or Movie</span></label><div className="upload-notice"><AlertTriangle size={16}/> Validation happens before the active catalog is replaced. The original CSV is never overwritten.</div><button className="btn btn-primary" type="submit" disabled={!file || busy}>{busy ? <RefreshCw size={16} className="spin"/> : <FileUp size={16}/>} {busy ? 'Validating…' : 'Validate and import'}</button></form>}
        {status && <div className="alert alert-success" role="status"><CheckCircle2 size={16}/>{status}</div>}{error && <div className="alert alert-error" role="alert">{error}</div>}
      </section>
      <section className="panel dataset-info"><div className="eyebrow">IMPORT SAFETY</div><h3>Protected data workflow</h3><ul className="check-list"><li><CheckCircle2/> File type and required columns checked</li><li><CheckCircle2/> Duplicate and blank title detection</li><li><CheckCircle2/> Candidate dataset validated before activation</li><li><CheckCircle2/> Original CSV is not overwritten</li><li><CheckCircle2/> Import result and quality details recorded</li></ul><p className="muted-caption">Dataset import and import-history access are restricted by the backend to configured administrators. Source CSV/XLSX files remain outside the relational database.</p></section>
    </div>
    <section className="panel history-panel"><div className="panel-heading"><div><span className="eyebrow">ACTIVE CATALOG</span><h3>Dataset preview</h3></div><span className="status-pill success">{preview?.rows?.toLocaleString() || '—'} rows</span></div>
      {loading ? <div className="loading-block" role="status">Loading dataset preview…</div> : !preview ? <div className="empty-inline">Dataset preview is unavailable. Check the backend health endpoint and dataset path.</div> : <><div className="preview-meta"><span>Source: <b>{preview.source_file}</b></span><span>{preview.columns.length} columns</span><span>{preview.exact_duplicates_removed} exact duplicates removed</span></div><div className="table-scroll"><table><thead><tr>{preview.columns.slice(0, 8).map((column) => <th key={column}>{column}</th>)}</tr></thead><tbody>{preview.preview.slice(0, 8).map((row, index) => <tr key={row.content_id || index}>{preview.columns.slice(0, 8).map((column) => <td key={column}>{row[column] ?? '—'}</td>)}</tr>)}</tbody></table></div><div className="missing-fields"><b>Fields with missing values</b>{Object.entries(preview.missing_values).map(([key, value]) => <span key={key}>{key}: {value.toLocaleString()}</span>)}{!Object.keys(preview.missing_values).length && <span>No missing values detected in visible fields.</span>}</div></>}
    </section>
    <section className="panel history-panel"><div className="panel-heading"><div><span className="eyebrow">AUDIT TRAIL</span><h3>Recent imports</h3></div><button className="icon-button" onClick={load} title="Refresh import history" aria-label="Refresh import history" disabled={loading}><RefreshCw size={16}/></button></div>
      {!user ? <p className="muted-caption">Sign in to view import history.</p> : !user.is_admin ? <p className="muted-caption">Import history is visible to configured administrators only.</p> : loading ? <div className="loading-block" role="status">Loading import history…</div> : !history.length ? <div className="empty-inline">No imports have been recorded yet.</div> : <div className="table-scroll"><table><thead><tr><th>File</th><th>Status</th><th>Rows seen</th><th>Rows loaded</th><th>Date</th></tr></thead><tbody>{history.map((row) => <tr key={row.id}><td>{row.filename}</td><td><span className={`status-pill ${row.status}`}>{row.status}</span></td><td>{row.rows_seen.toLocaleString()}</td><td>{row.rows_loaded.toLocaleString()}</td><td>{new Date(row.created_at).toLocaleString()}</td></tr>)}</tbody></table></div>}
    </section>
  </div>
}
