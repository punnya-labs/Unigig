import { useEffect, useState } from "react";
import { StatusBadge } from "./components/AdminPrimitives";
import { Activity, ArrowRight, ArrowUpRight, BriefcaseBusiness, Building2, Check, ChevronDown, CircleHelp, CreditCard, FileWarning, LayoutDashboard, Menu, Search, Settings2, ShieldCheck, Users, Wallet, X } from "lucide-react";

type Metric = { label: string; value: number; change: string; icon: string };
type Work = { title: string; description: string; count: number; tone: string; href: string };
type Overview = { totals: Metric[]; activity: Metric[]; pending: Work[]; audit: { actor: string; action: string; target: string; time: string }[] };
const preview: Overview = {
  totals: [
    { label: "Total users", value: 12480, change: "+8.2%", icon: "users" },
    { label: "Employers", value: 846, change: "+4.1%", icon: "building" },
    { label: "Open gigs", value: 328, change: "+12.6%", icon: "gigs" },
    { label: "Transactions", value: 5196, change: "+6.4%", icon: "wallet" },
  ],
  activity: [
    { label: "New signups", value: 684, change: "+11.2%", icon: "users" },
    { label: "Gigs posted", value: 146, change: "+5.8%", icon: "gigs" },
    { label: "Applications", value: 2340, change: "+9.3%", icon: "activity" },
    { label: "Completed payments", value: 412, change: "+3.7%", icon: "wallet" },
  ],
  pending: [
    { title: "Employer verification", description: "Businesses waiting for review", count: 18, tone: "amber", href: "/admin/users-employers" },
    { title: "Reported content", description: "Gigs and reviews flagged", count: 7, tone: "red", href: "/admin/gigs-platform" },
    { title: "Finance exceptions", description: "Payouts and refunds to resolve", count: 4, tone: "blue", href: "/admin/finance-analytics" },
  ],
  audit: [
    { actor: "Admin user", action: "approved employer verification", target: "Northstar Events", time: "12 min ago" },
    { actor: "Admin user", action: "paused a gig", target: "Weekend Event Crew", time: "48 min ago" },
    { actor: "Admin user", action: "resolved a report", target: "Review #RV-1042", time: "2 hr ago" },
  ],
};
const nav = [
  { label: "Overview", href: "/admin", icon: LayoutDashboard },
  { label: "Users & Employers", href: "/admin/users-employers", icon: Users },
  { label: "Gigs & Platform", href: "/admin/gigs-platform", icon: BriefcaseBusiness },
  { label: "Finance & Analytics", href: "/admin/finance-analytics", icon: CreditCard },
];
const iconMap: Record<string, typeof Users> = { users: Users, building: Building2, gigs: BriefcaseBusiness, wallet: Wallet, activity: Activity };
const fmt = (n: number) => new Intl.NumberFormat("en").format(n);

export default function App() {
  const [data, setData] = useState(preview);
  const [live, setLive] = useState(false);
  const [auth, setAuth] = useState<"checking" | "admin" | "denied">("checking");
  const [open, setOpen] = useState(false);
  const [query, setQuery] = useState("");
  useEffect(() => {
    fetch("/api/admin/session/", { credentials: "include" })
      .then((r) => { if (!r.ok) throw new Error("Admin session required"); return r.json(); })
      .then(() => {
        setAuth("admin");
        return fetch("/api/admin/overview/", { credentials: "include" });
      })
      .then((r) => { if (!r || !r.ok) throw new Error("Overview unavailable"); return r.json() as Promise<Overview>; })
      .then((result) => { setData(result); setLive(true); })
      .catch(() => setAuth("denied"));
  }, []);
  if (auth === "checking") return <main className="auth-screen"><span className="loading-spinner"/><strong>Checking admin access…</strong></main>;
  if (auth === "denied") return <main className="auth-screen"><span className="auth-shield"><ShieldCheck size={24}/></span><h1>Admin sign-in required</h1><p>Sign in with an administrator account to open the UniGig console.</p><a className="primary-button" href="/django-admin/login/?next=/django-admin/">Sign in as admin</a></main>;
  const current = nav.find((item) => item.href === window.location.pathname) ?? nav[0];
  const pending = data.pending.filter((item) => (item.title + " " + item.description).toLowerCase().includes(query.toLowerCase()));
  return <div className="shell">
    <aside className={"sidebar " + (open ? "sidebar-open" : "")} aria-label="Admin navigation">
      <a className="brand" href="/admin"><span className="brand-mark"><BriefcaseBusiness size={19}/></span><span className="brand-name">UNI<span>GIG</span><small>ADMIN CONSOLE</small></span></a>
      <div className="nav-caption">WORKSPACE</div><nav className="nav">
        {nav.map(({ label, href, icon: Icon }) => <a key={href} href={href} className={"nav-link " + (current.href === href ? "selected" : "")} aria-current={current.href === href ? "page" : undefined}><Icon size={18}/>{label}{label === "Users & Employers" && <span className="nav-number">18</span>}</a>)}
      </nav>
      <div className="sidebar-fill"/>
      <div className="secure-box"><ShieldCheck size={18}/><div><b>Admin access</b><small>Protected workspace</small></div></div>
      <a className="nav-link settings" href="#settings"><Settings2 size={18}/>Settings</a>
      <div className="profile"><span className="avatar">AD</span><div><b>Admin</b><small>Administrator</small></div><ChevronDown size={16}/></div>
    </aside>
    {open && <button className="scrim" aria-label="Close navigation" onClick={() => setOpen(false)}/>}
    <main className="main">
      <header className="topbar"><button className="icon-button mobile-toggle" aria-label={open ? "Close menu" : "Open menu"} onClick={() => setOpen(!open)}>{open ? <X size={20}/> : <Menu size={20}/>}</button>
        <div className="crumb">Admin <span>/</span> <b>{current.label}</b></div>
        <div className="top-actions"><label className="search"><Search size={15}/><input aria-label="Search pending work" placeholder="Search pending work…" value={query} onChange={(e) => setQuery(e.target.value)}/></label><button className="icon-button help" aria-label="Help"><CircleHelp size={18}/></button><button className="admin-chip"><span className="avatar avatar-small">AD</span>Admin<ChevronDown size={14}/></button></div>
      </header>
      <div className="content">
        <div className="intro"><div><div className="eyebrow">MONDAY, DECEMBER 22</div><h1>Good morning, Admin <span>✳</span></h1><p>Here’s what’s happening across UniGig today.</p></div><div className={"data-pill " + (live ? "is-live" : "")}><i/>{live ? "Live data" : "Preview data"}</div></div>
        {!live && <div className="notice"><ShieldCheck size={17}/><p><b>Preview dashboard</b> Sample figures are shown until the admin API is connected.</p></div>}
        <section className="section"><div className="section-head"><div><h2>Platform overview</h2><p>All-time totals across your marketplace</p></div><button className="period">All time <ChevronDown size={14}/></button></div><div className="metrics">{data.totals.map((metric) => <MetricCard key={metric.label} metric={metric}/>)}</div></section>
        <section className="section"><div className="section-head"><div><h2>Activity</h2><p>Marketplace activity in the last 30 days</p></div><button className="period">Last 30 days <ChevronDown size={14}/></button></div><div className="metrics">{data.activity.map((metric) => <MetricCard key={metric.label} metric={metric}/>)}</div></section>
        <div className="columns">
          <section className="panel"><div className="panel-head"><div><h2>Needs your attention</h2><p>Items currently waiting for admin action</p></div><span className="pending-total">{data.pending.reduce((sum, item) => sum + item.count, 0)} pending</span></div>
            <div className="work-list">{pending.map((item) => <a className="work-item" href={item.href} key={item.title}><span className={"work-icon " + item.tone}>{item.tone === "red" ? <FileWarning size={17}/> : item.tone === "blue" ? <Wallet size={17}/> : <Building2 size={17}/>}</span><span className="work-copy"><b>{item.title}</b><small>{item.description}</small></span><StatusBadge label={item.tone === "red" ? "Flagged" : item.tone === "blue" ? "Review" : "Needs review"} status={item.tone === "red" ? "danger" : "warning"}/><strong className={"count " + item.tone}>{item.count}</strong><ArrowRight size={16} className="arrow"/></a>)}
              {pending.length === 0 && <div className="empty"><Search size={20}/><b>No matching work</b><span>Try another search term.</span></div>}</div>
            <div className="panel-foot"><span>● Updated just now</span><a href="/admin/users-employers">View all queues <ArrowRight size={14}/></a></div>
          </section>
          <section className="panel"><div className="panel-head"><div><h2>Recent admin activity</h2><p>Latest actions recorded in the audit trail</p></div><button className="text-button">View all <ArrowRight size={14}/></button></div>
            <div className="audit-list">{data.audit.length ? data.audit.map((event, i) => <div className="audit-item" key={event.target}><span className="audit-mark">{i === 0 ? <Check size={13}/> : <Activity size={13}/>}</span><div><p><b>{event.actor}</b> {event.action}</p><small>{event.target}</small></div><time>{event.time}</time></div>) : <div className="empty"><Activity size={20}/><b>No activity yet</b><span>Admin actions will appear here.</span></div>}</div>
            <div className="panel-foot"><span><ShieldCheck size={14}/> Audit entries are read-only</span><b className="secure-label">SECURE LOG</b></div>
          </section>
        </div>
        <footer>UniGig Admin Console · Module 5 <span>Built for a safer marketplace</span></footer>
      </div>
    </main>
  </div>;
}
function MetricCard({ metric }: { metric: Metric }) {
  const Icon = iconMap[metric.icon] ?? Activity;
  return <article className="metric-card"><div className="metric-top"><span className="metric-icon"><Icon size={17}/></span><span className="growth"><ArrowUpRight size={13}/>{metric.change}</span></div><strong className="metric-value">{fmt(metric.value)}</strong><span className="metric-label">{metric.label}</span></article>;
}


