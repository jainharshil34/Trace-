import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'

// Only render recorded counts. Never create illustrative reputation scores.
export function ContributionChart({ counts }: { counts: { criterion: string; count: number }[] }) {
  return <div style={{ width: '100%', height: 240 }} aria-label="Recorded contribution criteria"><ResponsiveContainer><BarChart data={counts}><CartesianGrid stroke="var(--border)" strokeDasharray="3 3" vertical={false} /><XAxis dataKey="criterion" stroke="var(--secondary)" tick={{ fontSize: 12 }} /><YAxis allowDecimals={false} stroke="var(--secondary)" tick={{ fontSize: 12 }} /><Tooltip contentStyle={{ background: 'var(--panel)', border: '1px solid var(--border)', color: 'var(--foreground)' }} /><Bar dataKey="count" fill="var(--accent)" radius={[3, 3, 0, 0]} /></BarChart></ResponsiveContainer></div>
}
