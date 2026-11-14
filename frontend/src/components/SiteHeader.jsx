import BrandLink from './BrandLink'

export default function SiteHeader({ children, className = '' }) {
  return (
    <header className={`site-nav ${className}`.trim()}>
      <div className="container nav-inner">
        <BrandLink />
        {children}
      </div>
    </header>
  )
}
