import { Link } from 'react-router-dom'
import { ShieldCheck, Trash2, UserRound } from 'lucide-react'
import SiteHeader from '../components/SiteHeader'

export default function Privacy() {
  return (
    <div className="page-shell privacy-page">
      <SiteHeader />
      <main className="container privacy-main">
        <p className="eyebrow"><ShieldCheck size={14} /> Privacy at OralGuard</p>
        <h1>Your answers, <span className="gradient-text">your choice.</span></h1>
        <p className="privacy-lead">Guest mode stores nothing. Sign in only if you want to save your reports. They are private to you and you can delete them anytime.</p>
        <div className="privacy-grid">
          <article className="privacy-card glass-card">
            <UserRound size={20} />
            <h2>What is stored</h2>
            <p>Guest answers are sent to the prediction service to create your report and are not saved to an account. If you are signed in, a report is stored only when you choose “Save this report to my account.” Saved reports include your assessment answers, model result, confidence, category scores, and explanation factors. Your account stores your email, optional name, and a securely hashed password.</p>
          </article>
          <article className="privacy-card glass-card">
            <ShieldCheck size={20} />
            <h2>Who can see it</h2>
            <p>Saved reports are associated with your account and the app only returns reports belonging to the signed-in user. Do not share your password or access token. OralGuard does not use account data for public profiles.</p>
          </article>
          <article className="privacy-card glass-card">
            <Trash2 size={20} />
            <h2>Delete anytime</h2>
            <p>Delete individual reports or all saved reports from your dashboard. Deleting your account removes the account and its saved reports. Guest answers are not retained as saved reports.</p>
            <Link to="/dashboard">Manage account data</Link>
          </article>
          <article className="privacy-card glass-card">
            <h2>Awareness, not medical advice</h2>
            <p>OralGuard is an awareness tool, not a medical advice service, diagnosis, or substitute for professional care. Model estimates may be wrong. For symptoms or health concerns, contact a qualified dentist or doctor.</p>
          </article>
        </div>
      </main>
    </div>
  )
}
