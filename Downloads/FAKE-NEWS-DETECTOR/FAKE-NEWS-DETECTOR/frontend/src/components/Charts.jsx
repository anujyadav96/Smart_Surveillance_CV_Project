import { Area, AreaChart, Bar, BarChart, CartesianGrid, Cell, Legend, Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'

export const COLORS = { 'Likely Real': '#10b981', 'Likely Fake': '#ef4444', Inconclusive: '#f59e0b' }
const axis = { tick: { fill: 'var(--muted)', fontSize: 11 }, stroke: 'var(--border)' }
const tip = { contentStyle: { background: 'var(--surface-solid)', border: '1px solid var(--border)', borderRadius: 12, color: 'var(--text)' }, labelStyle: { color: 'var(--text)' } }

export function DistributionDonut({ data }) {
  const total = data.reduce((s, d) => s + d.value, 0)
  if (!total) return <p className="text-muted grid h-64 place-items-center text-sm">No data yet</p>
  return (
    <div className="relative h-64">
      <ResponsiveContainer>
        <PieChart>
          <Pie data={data} dataKey="value" nameKey="name" innerRadius={62} outerRadius={92} paddingAngle={3} stroke="none">
            {data.map((d) => <Cell key={d.name} fill={COLORS[d.name]} />)}
          </Pie>
          <Tooltip {...tip} /><Legend wrapperStyle={{ fontSize: 12, color: 'var(--muted)' }} />
        </PieChart>
      </ResponsiveContainer>
      <div className="pointer-events-none absolute inset-0 grid place-items-center pb-6 text-center">
        <div><div className="text-2xl font-extrabold">{total}</div><div className="text-muted text-xs">analyses</div></div>
      </div>
    </div>
  )
}

export function DailyArea({ data }) {
  return (
    <div className="h-64">
      <ResponsiveContainer>
        <AreaChart data={data} margin={{ left: -20, right: 8, top: 8 }}>
          <defs>
            <linearGradient id="gReal" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor="#10b981" stopOpacity={0.5} /><stop offset="1" stopColor="#10b981" stopOpacity={0} /></linearGradient>
            <linearGradient id="gFake" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor="#ef4444" stopOpacity={0.5} /><stop offset="1" stopColor="#ef4444" stopOpacity={0} /></linearGradient>
          </defs>
          <CartesianGrid stroke="var(--border)" vertical={false} />
          <XAxis dataKey="date" tickFormatter={(d) => d.slice(5)} {...axis} />
          <YAxis allowDecimals={false} {...axis} />
          <Tooltip {...tip} /><Legend wrapperStyle={{ fontSize: 12, color: 'var(--muted)' }} />
          <Area type="monotone" dataKey="real" name="Likely Real" stroke="#10b981" fill="url(#gReal)" strokeWidth={2} />
          <Area type="monotone" dataKey="fake" name="Likely Fake" stroke="#ef4444" fill="url(#gFake)" strokeWidth={2} />
          <Area type="monotone" dataKey="inconclusive" name="Inconclusive" stroke="#f59e0b" fill="none" strokeWidth={2} />
        </AreaChart>
      </ResponsiveContainer>
    </div>
  )
}

export function MonthlyBars({ data }) {
  return (
    <div className="h-64">
      <ResponsiveContainer>
        <BarChart data={data} margin={{ left: -20, right: 8, top: 8 }}>
          <defs><linearGradient id="gBar" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor="#7c5cff" /><stop offset="1" stopColor="#3b82f6" /></linearGradient></defs>
          <CartesianGrid stroke="var(--border)" vertical={false} />
          <XAxis dataKey="month" tickFormatter={(m) => m.slice(2)} {...axis} />
          <YAxis allowDecimals={false} {...axis} />
          <Tooltip {...tip} cursor={{ fill: 'rgb(124 92 255 / .1)' }} />
          <Bar dataKey="count" name="Analyses" fill="url(#gBar)" radius={[6, 6, 0, 0]} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  )
}
