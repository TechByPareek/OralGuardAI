import { useCallback, useEffect, useMemo, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { motion } from 'framer-motion'
import { ArrowRight, ChartNoAxesCombined, Clock3, Trash2, TriangleAlert } from 'lucide-react'
import { CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import SiteHeader from '../components/SiteHeader'
import { API_BASE_URL, authFetch, readApiResponse } from '../api'
import { useAuth } from '../context/auth'

const categoryNames = ['Symptoms', 'Habits', 'Hygiene', 'Lifestyle', 'Medical']

function RiskBadge({ risk }) {
  const riskClass = (risk || 'low').toLowerCase()
  return <span className={`risk-badge risk-${riskClass}`}>{risk || 'Unknown'} risk</span>
}

function ReportSkeleton() {
  return (
    <div className="report-skeleton glass-card" aria-hidden="true">
      <span /><span /><span />
      <div className="skeleton-scores">{categoryNames.map(name => <i key={name} />)}</div>
    </div>
  )
}

export default function Dashboard() {
  const { user, logout } = useAuth()
  const navigate = useNavigate()
  const [reports, setReports] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [deleting, setDeleting] = useState('')

  const loadReports = useCallback(async () => {
    setLoading(true)
    setError('')
    let lastError
    for (let attempt = 0; attempt < 2; attempt += 1) {
      try {
        const response = await authFetch(`${API_BASE_URL}/assessments`)
        if (!response.ok && response.status !== 401 && attempt === 0 && response.status >= 500) {
          await new Promise(resolve => setTimeout(resolve, 1200))
          continue
        }
        const data = await readApiResponse(response)
        setReports(data)
        setLoading(false)
        return
      } catch (requestError) {
        lastError = requestError
        if (requestError.status === 401 || attempt === 1) break
        await new Promise(resolve => setTimeout(resolve, 1200))
      }
    }
    setError(lastError?.message || 'We could not load your reports right now.')
    setLoading(false)
  }, [])

  useEffect(() => { loadReports() }, [loadReports])

  const chartData = useMemo(() => [...reports].reverse().map(report => ({
    date: new Date(report.created_at).toLocaleDateString(undefined, { month: 'short', day: 'numeric' }),
    confidence: Math.round(report.confidence * 100),
  })), [reports])

  const deleteReport = async report => {
    if (!window.confirm('Delete this report? This cannot be undone.')) return
    setDeleting(report.id)
    try {
      await readApiResponse(await authFetch(`${API_BASE_URL}/assessments/${report.id}`, { method: 'DELETE' }))
      setReports(current => current.filter(item => item.id !== report.id))
    } catch (requestError) {
      setError(requestError.message || 'Unable to delete this report.')
    } finally {
      setDeleting('')
    }
  }

  const deleteAllReports = async () => {
    const confirmation = window.prompt('This permanently deletes every saved report. Type DELETE REPORTS to confirm.')
    if (confirmation !== 'DELETE REPORTS') return
    setDeleting('all')
    try {
      await readApiResponse(await authFetch(`${API_BASE_URL}/me/data`, { method: 'DELETE' }))
      setReports([])
    } catch (requestError) {
      setError(requestError.message || 'Unable to delete your reports.')
    } finally {
      setDeleting('')
    }
  }

  const deleteAccount = async () => {
    const confirmation = window.prompt('This permanently deletes your account and all saved reports. Type DELETE ACCOUNT to confirm.')
    if (confirmation !== 'DELETE ACCOUNT') return
    setDeleting('account')
    try {
      await readApiResponse(await authFetch(`${API_BASE_URL}/me`, { method: 'DELETE' }))
      logout()
      navigate('/', { replace: true })
    } catch (requestError) {
      setError(requestError.message || 'Unable to delete your account.')
      setDeleting('')
    }
  }

  return (
    <div className="page-shell dashboard-page">
      <SiteHeader />
      <main className="container dashboard-main">
        <motion.div className="dashboard-heading" initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }}>
          <div>
            <p className="eyebrow"><ChartNoAxesCombined size={14} /> Your private health reports</p>
            <h1>Hello{user?.name ? `, ${user.name}` : ''}.</h1>
            <p>Review your saved awareness reports over time.</p>
          </div>
          <Link className="btn-primary" to="/assess">New assessment <ArrowRight size={16} /></Link>
        </motion.div>

        {error && <div className="dashboard-error" role="alert"><TriangleAlert size={17} />{error}</div>}

        {reports.length >= 2 && !loading && (
          <section className="dashboard-chart glass-card">
            <div className="card-heading"><h2>Confidence over time</h2><span className="chip">{reports.length} reports</span></div>
            <div className="confidence-chart">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={chartData} margin={{ top: 12, right: 12, bottom: 4, left: -18 }}>
                  <CartesianGrid stroke="rgba(182,194,225,.12)" vertical={false} />
                  <XAxis dataKey="date" tick={{ fill: '#9aa6c0', fontSize: 11 }} axisLine={false} tickLine={false} />
                  <YAxis domain={[0, 100]} tick={{ fill: '#9aa6c0', fontSize: 10 }} axisLine={false} tickLine={false} />
                  <Tooltip contentStyle={{ background: '#11182c', border: '1px solid rgba(255,255,255,.13)', borderRadius: 12, color: '#eef2ff' }} formatter={value => [`${value}%`, 'Confidence']} />
                  <Line type="monotone" dataKey="confidence" stroke="#22d3ee" strokeWidth={3} dot={{ fill: '#8b7bff', stroke: '#c4b5fd', strokeWidth: 2, r: 4 }} activeDot={{ r: 6 }} />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </section>
        )}

        <section className="dashboard-reports">
          <div className="card-heading"><h2>Saved reports</h2>{!loading && <span className="chip">{reports.length}</span>}</div>
          {loading && (
            <div className="dashboard-loading">
              <div className="waking-message"><span className="loading-spinner" /><div><strong>Waking up the server</strong><p>Loading your private reports…</p></div></div>
              <div className="report-grid">{[1, 2, 3].map(key => <ReportSkeleton key={key} />)}</div>
            </div>
          )}
          {!loading && reports.length > 0 && (
            <div className="report-grid">
              {reports.map(report => (
                <motion.article className="report-card glass-card" key={report.id} initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }}>
                  <div className="report-card-top">
                    <RiskBadge risk={report.risk_level} />
                    <span className="report-date"><Clock3 size={13} />{new Date(report.created_at).toLocaleDateString(undefined, { year: 'numeric', month: 'short', day: 'numeric' })}</span>
                  </div>
                  <Link className="report-open" to={`/results/${report.id}`}>
                    <strong>{Math.round(report.confidence * 100)}% <span>confidence</span></strong>
                    <div className="mini-scores">
                      {categoryNames.map(category => {
                        const score = Number(report.category_scores?.[category] || 0)
                        return <span key={category} title={`${category}: ${score}/10`}><i style={{ height: `${Math.max(6, score * 10)}%` }} />{category.slice(0, 3)}</span>
                      })}
                    </div>
                    <span className="report-view">View report <ArrowRight size={14} /></span>
                  </Link>
                  <button className="report-delete" type="button" onClick={() => deleteReport(report)} disabled={deleting === report.id} aria-label="Delete report">
                    <Trash2 size={15} />{deleting === report.id ? 'Deleting…' : 'Delete'}
                  </button>
                </motion.article>
              ))}
            </div>
          )}
          {!loading && !reports.length && (
            <div className="dashboard-empty glass-card">
              <span className="auth-icon"><ChartNoAxesCombined size={20} /></span>
              <h3>No saved reports yet</h3>
              <p>When you choose to save an assessment, it will appear here. Guest assessments are never stored.</p>
              <Link className="btn-primary" to="/assess">Take an assessment <ArrowRight size={15} /></Link>
            </div>
          )}
          {!loading && error && <button className="btn-ghost dashboard-retry" type="button" onClick={loadReports}>Try again</button>}
        </section>

        <section className="account-settings glass-card">
          <div>
            <p className="eyebrow">Account & privacy</p>
            <h2>Manage your data</h2>
            <p>Your reports are private to your account and can be removed at any time.</p>
          </div>
          <div className="settings-actions">
            <button type="button" className="btn-ghost" onClick={deleteAllReports} disabled={Boolean(deleting)}>Delete all my reports</button>
            <button type="button" className="btn-danger" onClick={deleteAccount} disabled={Boolean(deleting)}>{deleting === 'account' ? 'Deleting account…' : 'Delete my account'}</button>
          </div>
        </section>
      </main>
    </div>
  )
}
