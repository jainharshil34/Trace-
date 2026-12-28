export function Brand({ compact = false }: { compact?: boolean }) {
  return <div className="brand"><span className="brand-symbol" aria-hidden="true"><svg viewBox="0 0 32 32" fill="none"><path d="M6 8h20M16 8v17M7 17h9m0 0 9-7" stroke="currentColor" strokeWidth="2.5" strokeLinecap="square" /><path d="M7 24h4M23 24h3" stroke="currentColor" strokeWidth="2.5" /></svg></span>{!compact && <><span>TRACE</span><span className="brand-tag">CONSOLE</span></>}</div>
}
