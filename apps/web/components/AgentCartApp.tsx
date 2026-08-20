"use client";

import { AnimatePresence, motion } from "framer-motion";
import {
  Activity,
  ArrowRight,
  BadgeCheck,
  BarChart3,
  Bot,
  Boxes,
  Check,
  CheckCircle2,
  ChevronRight,
  CircleDollarSign,
  Clock3,
  Code2,
  Copy,
  CreditCard,
  FileDown,
  FileJson,
  FileClock,
  Gauge,
  LayoutDashboard,
  LockKeyhole,
  PackageCheck,
  Play,
  Plug,
  RefreshCcw,
  RotateCcw,
  Search,
  Settings2,
  ShieldCheck,
  ShoppingBag,
  Sparkles,
  Store,
  TerminalSquare,
  TrendingUp,
  TriangleAlert,
  X,
  Zap,
} from "lucide-react";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";

type AuditEvent = {
  id: string;
  actor: string;
  event_type: string;
  status: string;
  summary: string;
  metadata: Record<string, unknown>;
  created_at: string;
  offset_seconds: number;
};

type DemoResult = {
  session_id: string;
  order_id: string;
  status: string;
  provider: string;
  simulated: boolean;
  base_order_value: number;
  final_order_value: number;
  incremental_revenue: number;
  selection: { match_score: number; product: { id: string; name: string; price: number } };
  growth: { expected_attach_probability: number; recommended_product: { id: string; name: string; price: number } };
  buyer_policy: { approved: boolean; checks: Array<{ rule: string; result: string; detail: string }> };
  merchant_policy: { approved: boolean; checks: Array<{ rule: string; result: string; detail: string }> };
  events: AuditEvent[];
};

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
const REQUEST = "I need a wireless mechanical keyboard for programming. My total budget is ₹6,500. Prefer hot-swappable switches. Don’t spend above ₹6,500 without asking me.";

const fallbackEvents: AuditEvent[] = [
  [0, "Buyer Agent", "BUYER_REQUEST_RECEIVED", "RECEIVED", "Wireless mechanical keyboard requested with a hard ₹6,500 ceiling."],
  [3, "Buyer Intent Agent", "INTENT_PARSED", "SUCCESS", "Converted natural language into bounded, structured purchase authorization."],
  [6, "Catalog Agent", "CATALOG_SEARCH", "SUCCESS", "68 products evaluated; 1 passed every hard constraint."],
  [9, "Catalog Agent", "PRODUCT_SELECTED", "SUCCESS", "KeyPro 75 satisfied all hard requirements and ranked highest within budget."],
  [12, "Merchant Growth Agent", "GROWTH_OPPORTUNITY", "PROPOSED", "A relevant ergonomic wrist rest adds ₹599 while preserving buyer authorization."],
  [15, "Policy Engine", "BUYER_POLICY_CHECK", "APPROVED", "Buyer spend, category, merchant, cross-sell, and payment permissions validated."],
  [18, "Policy Engine", "MERCHANT_POLICY_CHECK", "APPROVED", "Inventory, product eligibility, order value, and upsell limit validated."],
  [21, "Transaction Agent", "PAYMENT_ORDER_CREATED", "SUCCESS", "Demo Payment Provider order created for ₹6,098."],
  [25, "Transaction Agent", "PAYMENT_FAILED", "FAILED", "UPI authorization expired. The failure is recoverable."],
  [28, "Recovery Agent", "RECOVERY_STARTED", "RUNNING", "Classified AUTHORIZATION_EXPIRED and selected an allowed alternate payment route."],
  [31, "Policy Engine", "RECOVERY_POLICY_CHECK", "APPROVED", "Full buyer and merchant policy gates rerun before retry."],
  [34, "Recovery Agent", "ALTERNATIVE_PAYMENT_ATTEMPTED", "RUNNING", "One bounded retry initiated using Card test flow."],
  [38, "Transaction Agent", "PAYMENT_SUCCESSFUL", "SUCCESS", "Payment confirmed for ₹6,098 after safe recovery."],
  [41, "Transaction Agent", "ORDER_CONFIRMED", "SUCCESS", "Order confirmed and inventory reservation finalized."],
  [45, "Measurement Agent", "REVENUE_ATTRIBUTED", "SUCCESS", "₹599 attributed to the contextual AI cross-sell."],
].map(([offset, actor, eventType, status, summary], index) => ({
  id: `fallback_${index}`,
  actor: String(actor),
  event_type: String(eventType),
  status: String(status),
  summary: String(summary),
  metadata: {},
  created_at: new Date(Date.now() + Number(offset) * 1000).toISOString(),
  offset_seconds: Number(offset),
}));

const FALLBACK: DemoResult = {
  session_id: "session_demo_preview",
  order_id: "order_demo_preview",
  status: "COMPLETED",
  provider: "Demo Payment Provider",
  simulated: true,
  base_order_value: 5499,
  final_order_value: 6098,
  incremental_revenue: 599,
  selection: { match_score: 0.94, product: { id: "prod_keyboard_75", name: "KeyPro 75", price: 5499 } },
  growth: { expected_attach_probability: 0.72, recommended_product: { id: "prod_wristrest_01", name: "Memory Foam Wrist Rest", price: 599 } },
  buyer_policy: { approved: true, checks: [
    { rule: "MAX_SPEND", result: "PASS", detail: "₹6,098 of ₹6,500 authorized" },
    { rule: "CATEGORY_ALLOWED", result: "PASS", detail: "All product categories allowed" },
    { rule: "MERCHANT_TRUST", result: "PASS", detail: "Merchant is trusted" },
    { rule: "CROSS_SELL_PERMISSION", result: "PASS", detail: "Cross-sell permitted" },
  ] },
  merchant_policy: { approved: true, checks: [
    { rule: "INVENTORY_AVAILABLE", result: "PASS", detail: "24 units available" },
    { rule: "AUTO_UPSELL", result: "PASS", detail: "Automatic cross-sell allowed" },
    { rule: "UPSELL_PERCENTAGE", result: "PASS", detail: "10.9% of base order" },
    { rule: "PRODUCT_ELIGIBILITY", result: "PASS", detail: "All products eligible" },
  ] },
  events: fallbackEvents,
};

const money = (value: number) => `₹${value.toLocaleString("en-IN")}`;
const prettyEvent = (value: string) => value.split("_").map((word) => word[0] + word.slice(1).toLowerCase()).join(" ");

const nav = [
  ["Overview", LayoutDashboard],
  ["AI Storefront", Store],
  ["Transactions", CreditCard],
  ["Agent Activity", Activity],
  ["Catalog", Boxes],
  ["Policies", ShieldCheck],
  ["Revenue", BarChart3],
  ["Integrations", Plug],
] as const;

function Logo({ inverse = false }: { inverse?: boolean }) {
  return (
    <div className={`logo ${inverse ? "inverse" : ""}`}>
      <AgentCartMark />
      <span>AgentCart</span>
    </div>
  );
}

function AgentCartMark({ size = 29 }: { size?: number }) {
  return <svg className="agentcart-mark" width={size} height={size} viewBox="0 0 32 32" role="img" aria-label="AgentCart mark">
    <defs><linearGradient id="acMark" x1="3" y1="3" x2="29" y2="29" gradientUnits="userSpaceOnUse"><stop stopColor="#3478F6"/><stop offset="1" stopColor="#1748B7"/></linearGradient></defs>
    <rect x="1" y="1" width="30" height="30" rx="8" fill="url(#acMark)"/>
    <path d="M8 10.5h3.1l1.7 8.2h9.5l1.7-5.5H12.1" fill="none" stroke="white" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round"/>
    <path d="M14 9.2l2-2 2 2M16 7.5v7" fill="none" stroke="#BFD5FF" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round"/>
    <circle cx="14.2" cy="22.3" r="1.45" fill="white"/><circle cx="21.2" cy="22.3" r="1.45" fill="white"/>
    <circle cx="8" cy="10.5" r="1.25" fill="#83E2C1"/>
  </svg>;
}

function ProviderMark() {
  return <svg className="provider-mark" width="31" height="31" viewBox="0 0 32 32" aria-hidden="true"><rect x="1" y="1" width="30" height="30" rx="8" fill="#17366D"/><path d="M8 12h16M10 9h12M10 16h12v7H10z" fill="none" stroke="#9FC0FF" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round"/><path d="M18 19h2.5" stroke="#61D5AD" strokeWidth="1.8" strokeLinecap="round"/></svg>;
}

function Landing({ onLaunch, onOpen }: { onLaunch: () => void; onOpen: () => void }) {
  return (
    <main className="landing">
      <nav className="landing-nav">
        <Logo />
        <div className="landing-links"><a href="#platform">Platform</a><a href="#safety">Safety</a><a href="#developers">Developers</a></div>
        <button className="button small secondary" onClick={onOpen}>Open dashboard <ArrowRight size={15} /></button>
      </nav>
      <section className="hero">
        <div className="eyebrow"><span className="live-dot" /> Razorpay test-mode commerce gateway</div>
        <motion.h1 initial={{ opacity: 0, y: 14 }} animate={{ opacity: 1, y: 0 }}>Make your store<br /><span>buyable by AI.</span></motion.h1>
        <p>AgentCart turns your catalog and Razorpay checkout into an agent-native commerce layer where autonomous buyers can discover, purchase, and pay safely.</p>
        <div className="hero-actions">
          <button className="button primary" onClick={onLaunch}><Play size={17} fill="currentColor" /> Run AI commerce demo</button>
          <button className="button secondary" onClick={onOpen}>See AI transaction <ArrowRight size={17} /></button>
        </div>
        <div className="trust-line"><ShieldCheck size={16} /> Every money action is permissioned, policy-checked, and auditable.</div>
      </section>
      <section className="flow-strip" id="platform">
        {[{ icon: Bot, title: "Buyer Agent", sub: "Structured intent" }, { icon: Zap, title: "AgentCart", sub: "Policy gateway" }, { icon: Store, title: "Merchant", sub: "Growth agent" }, { icon: CreditCard, title: "Razorpay", sub: "Test mode" }].map((item, i) => (
          <div className="flow-item" key={item.title}><div className="flow-icon"><item.icon size={20} /></div><div><strong>{item.title}</strong><span>{item.sub}</span></div>{i < 3 && <ChevronRight className="flow-arrow" size={18} />}</div>
        ))}
      </section>
      <section className="landing-proof" id="safety">
        <div><span>AI buyers.</span><br />Real transactions.</div>
        <div className="proof-grid">
          {["Machine-readable catalog", "Agentic checkout", "Policy-controlled spending", "Revenue-growing cross-sells", "Payment recovery", "Complete audit trail"].map((label) => <p key={label}><CheckCircle2 size={16} />{label}</p>)}
        </div>
      </section>
      <footer className="landing-footer" id="developers"><Logo /><p>Humans have storefronts. AgentCart gives merchants a storefront for AI buyers.</p></footer>
    </main>
  );
}

function Sidebar({ active, onNavigate, onDemo, result }: { active: string; onNavigate: (page: string) => void; onDemo: () => void; result: DemoResult }) {
  const providerStatus = result.provider.includes("Razorpay") ? "Test order · outcome simulated" : "Demo provider · Simulated";
  return (
    <aside className="sidebar">
      <div className="side-top"><Logo /><button className="merchant-switch"><span className="merchant-avatar">DE</span><span><strong>Demo Electronics</strong><small>Test workspace</small></span><ChevronRight size={15} /></button></div>
      <div className="nav-section"><span className="nav-label">Workspace</span>{nav.map(([label, Icon]) => <button key={label} className={active === label ? "active" : ""} onClick={() => onNavigate(label)}><Icon size={18} /><span>{label}</span>{label === "Agent Activity" && <i>3</i>}</button>)}</div>
      <div className="side-bottom"><div className="provider-card"><ProviderMark /><div><strong>{result.provider.includes("Razorpay") ? "Razorpay" : "Payment provider"}</strong><small><span className="status-dot" /> {providerStatus}</small></div></div><button className="demo-side" onClick={onDemo}><Play size={16} fill="currentColor" /> Run AI Commerce Demo</button><div className="profile"><span>BK</span><div><strong>Bikash</strong><small>Merchant admin</small></div><Settings2 size={16} /></div></div>
    </aside>
  );
}

function Header({ title, running, onDemo }: { title: string; running: boolean; onDemo: () => void }) {
  return <header className="topbar"><div><div className="breadcrumbs">AgentCart <ChevronRight size={13} /> <span>{title}</span></div><h2>{title}</h2></div><div className="top-actions"><div className="environment"><span /> TEST MODE</div><button className="icon-button"><Search size={18} /></button><button className="icon-button notification"><Activity size={18} /><i /></button><button className="button primary compact" onClick={onDemo} disabled={running}>{running ? <RefreshCcw className="spin" size={16} /> : <Play size={16} fill="currentColor" />}{running ? "Demo running" : "Run demo"}</button></div></header>;
}

const stageNames = ["Buyer Intent", "Catalog Search", "Product Match", "Growth Offer", "Policy Gate", "Payment", "Recovery", "Completed"];
function stageIndex(event?: AuditEvent) {
  if (!event) return -1;
  const type = event.event_type;
  if (type.includes("REQUEST") || type.includes("INTENT")) return 0;
  if (type.includes("CATALOG_SEARCH")) return 1;
  if (type.includes("PRODUCT_SELECTED")) return 2;
  if (type.includes("GROWTH")) return 3;
  if (type.includes("POLICY")) return 4;
  if (type.includes("ORDER_CREATED") || type.includes("PAYMENT_FAILED")) return 5;
  if (type.includes("RECOVERY") || type.includes("ALTERNATIVE")) return 6;
  return 7;
}

function StageRail({ current }: { current: number }) {
  return <div className="stage-rail">{stageNames.map((stage, index) => <div key={stage} className={`${index < current ? "done" : ""} ${index === current ? "current" : ""}`}><div className="stage-node">{index < current ? <Check size={13} /> : index + 1}</div><span>{stage}</span>{index < stageNames.length - 1 && <div className="stage-line" />}</div>)}</div>;
}

function Kpis() {
  const items = [
    { label: "AI transactions", value: "147", note: "+18.4%", icon: Bot },
    { label: "AI revenue", value: "₹3,84,920", note: "+12.8%", icon: CircleDollarSign },
    { label: "Incremental agent revenue", value: "₹41,860", note: "+₹5,420", icon: TrendingUp },
    { label: "Recovered transactions", value: "23", note: "88.5% rate", icon: RefreshCcw },
  ];
  return <div className="kpi-grid">{items.map((item) => <div className="kpi-card" key={item.label}><div className="kpi-head"><span>{item.label}</span><div><item.icon size={17} /></div></div><strong>{item.value}</strong><small><b>{item.note}</b> <span>vs last month</span></small></div>)}</div>;
}

function PolicyPanel({ title, checks }: { title: string; checks: DemoResult["buyer_policy"]["checks"] }) {
  return <div className="policy-mini"><div className="policy-mini-head"><span>{title}</span><b><ShieldCheck size={13} /> APPROVED</b></div>{checks.slice(0, 4).map((check) => <div className="check-row" key={check.rule}><CheckCircle2 size={15} /><span>{check.rule.replaceAll("_", " ")}</span><small>{check.detail}</small></div>)}</div>;
}

function TransactionPanel({ result, visibleEvents, elapsed, running }: { result: DemoResult; visibleEvents: AuditEvent[]; elapsed: number; running: boolean }) {
  const current = visibleEvents.at(-1);
  const stage = stageIndex(current);
  const failed = current?.event_type === "PAYMENT_FAILED";
  const recovery = stage === 6;
  const complete = stage === 7;
  return (
    <section className={`commerce-card ${complete ? "complete" : ""}`}>
      <div className="commerce-head"><div><div className="section-kicker"><span className={running ? "pulse-dot" : "live-dot"} /> LIVE AGENT COMMERCE</div><h3>{complete ? "Transaction completed" : running ? "Autonomous purchase in progress" : "Ready for buyer request"}</h3></div><div className="session-chip"><TerminalSquare size={14} /><span>{result.session_id.slice(0, 20)}</span></div></div>
      <StageRail current={stage} />
      <div className="agent-columns">
        <div className="agent-card buyer-card"><div className="agent-title"><div className="agent-icon buyer"><Bot size={18} /></div><div><strong>Buyer Agent</strong><span>AUTONOMOUS BUYER</span></div></div><div className="request-box">“{REQUEST}”</div><div className="requirement-tags"><span><WifiIcon /> Wireless</span><span><Code2 size={13} /> Programming</span><span><Zap size={13} /> Hot-swappable</span></div><div className="authorization"><div><span>Maximum spend</span><strong>₹6,500</strong></div><div><span>Approval threshold</span><strong>₹6,500</strong></div><div><span>Cross-sell</span><b>Allowed</b></div></div></div>
        <div className="engine-card">
          <div className="engine-brand"><AgentCartMark size={24} /><strong>AgentCart</strong><small>COMMERCE GATEWAY</small></div>
          <div className={`current-action ${failed ? "danger" : recovery ? "warning" : complete ? "success" : ""}`}>
            <AnimatePresence mode="wait"><motion.div key={current?.event_type || "idle"} initial={{ opacity: 0, y: 7 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: -5 }}>
              <div className="action-orb">{failed ? <X size={20} /> : recovery ? <RefreshCcw size={19} className="spin" /> : complete ? <Check size={21} /> : <Sparkles size={19} />}</div>
              <strong>{current ? prettyEvent(current.event_type) : "Awaiting commerce request"}</strong><span>{current?.summary || "The gateway is ready to receive structured buyer intent."}</span>
            </motion.div></AnimatePresence>
          </div>
          <div className="engine-stats"><div><span>Policy gates</span><strong>{stage >= 4 ? "11 / 11" : "—"}</strong></div><div><span>Elapsed</span><strong>{Math.min(45, Math.floor(elapsed))}s</strong></div><div><span>Recovery</span><strong>{stage >= 6 ? "1 / 1" : "0 / 1"}</strong></div></div>
        </div>
        <div className="agent-card merchant-card"><div className="agent-title"><div className="agent-icon merchant"><Store size={18} /></div><div><strong>Merchant Agent</strong><span>GROWTH & TRANSACTION</span></div></div><div className="product-row"><div className="product-art keyboard"><KeyboardArt /></div><div><span>BEST MATCH · 94%</span><strong>{result.selection.product.name}</strong><small>Wireless · Hot-swap · 75%</small></div><b>{money(result.selection.product.price)}</b></div><div className={`product-row cross ${stage >= 3 ? "revealed" : ""}`}><div className="product-art rest"><span /></div><div><span>AI CROSS-SELL · 72%</span><strong>{result.growth.recommended_product.name}</strong><small>Complementary · In budget</small></div><b>+{money(result.growth.recommended_product.price)}</b></div><div className="order-total"><span>Authorized order total</span><strong>{stage >= 3 ? money(result.final_order_value) : money(result.base_order_value)}</strong><small className={stage >= 3 ? "shown" : ""}>+{money(result.incremental_revenue)} incremental revenue</small></div></div>
      </div>
      {stage >= 4 && stage < 7 && <motion.div className="policy-strip" initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }}><PolicyPanel title="Buyer policy" checks={result.buyer_policy.checks} /><PolicyPanel title="Merchant policy" checks={result.merchant_policy.checks} /></motion.div>}
      {complete && <Climax result={result} />}
    </section>
  );
}

function Climax({ result }: { result: DemoResult }) {
  return <><motion.div className="climax" initial={{ opacity: 0, scale: 0.985 }} animate={{ opacity: 1, scale: 1 }}><div className="success-seal"><Check size={22} /></div><div><span className="success-label">PAYMENT SUCCESSFUL · ORDER COMPLETED</span><div className="amount-equation"><span>{money(result.base_order_value)}</span><i>+</i><span className="increment">{money(result.incremental_revenue)} <small>AI CROSS-SELL</small></span><i>=</i><strong>{money(result.final_order_value)}</strong></div><div className="climax-proof"><span><RefreshCcw size={15} /> Payment failure recovered automatically</span><span><ShieldCheck size={15} /> Every action passed policy validation</span><span><FileClock size={15} /> Complete audit trail available</span></div></div><div className="revenue-burst"><TrendingUp size={17} /><span>INCREMENTAL REVENUE</span><strong>+{money(result.incremental_revenue)}</strong><small>Generated by Merchant Growth Agent</small></div></motion.div><div className="completion-actions"><span><LockKeyhole size={14}/> Server-persisted audit ready</span><ExportActions result={result} compact /></div></>;
}

function AuditPreview({ events, onOpen }: { events: AuditEvent[]; onOpen: () => void }) {
  return <section className="audit-card"><div className="card-title"><div><span className="section-kicker">AUDIT TRAIL</span><h3>Every decision. Fully traceable.</h3></div><button className="text-button" onClick={onOpen}>View complete trail <ArrowRight size={15} /></button></div><div className="audit-list">{events.slice(-5).reverse().map((event) => <div className="audit-item" key={event.id}><div className={`audit-symbol ${event.status.toLowerCase()}`}>{event.status === "FAILED" ? <TriangleAlert size={15} /> : event.event_type.includes("RECOVERY") ? <RefreshCcw size={15} /> : <Check size={15} />}</div><div><div><strong>{prettyEvent(event.event_type)}</strong><span>{event.actor}</span></div><p>{event.summary}</p></div><time>+{event.offset_seconds}s</time></div>)}</div></section>;
}

function Overview({ result, visibleEvents, elapsed, running, onAudit }: { result: DemoResult; visibleEvents: AuditEvent[]; elapsed: number; running: boolean; onAudit: () => void }) {
  return <><div className="welcome"><div><h1>Good morning, Bikash.</h1><p>Your AI storefront is live and ready to transact.</p></div><div className="storefront-status"><div><span className="live-dot" /><b>AI STOREFRONT LIVE</b></div><span>68 products · 6 agent endpoints</span></div></div><Kpis /><TransactionPanel result={result} visibleEvents={visibleEvents} elapsed={elapsed} running={running} /><AuditPreview events={visibleEvents.length ? visibleEvents : result.events.slice(0, 3)} onOpen={onAudit} /></>;
}

async function downloadAudit(result: DemoResult, format: "pdf" | "csv" | "json") {
  if (result.session_id === "session_demo_preview") return;
  const response = await fetch(`${API_URL}/api/audit/${result.session_id}/export.${format}`);
  if (!response.ok) throw new Error(`Export failed with ${response.status}`);
  const blob = await response.blob();
  const disposition = response.headers.get("content-disposition") || "";
  const filename = disposition.match(/filename="?([^";]+)"?/i)?.[1] || `agentcart-audit-${result.session_id}.${format}`;
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url; anchor.download = filename; document.body.appendChild(anchor); anchor.click(); anchor.remove();
  window.setTimeout(() => URL.revokeObjectURL(url), 1000);
}

function ExportActions({ result, compact = false }: { result: DemoResult; compact?: boolean }) {
  const [busy, setBusy] = useState<string | null>(null);
  const available = result.session_id !== "session_demo_preview";
  const run = async (format: "pdf" | "csv" | "json") => { setBusy(format); try { await downloadAudit(result, format); } finally { setBusy(null); } };
  return <div className={`export-actions ${compact ? "compact" : ""}`}>
    <button disabled={!available || busy !== null} onClick={() => run("pdf")}><FileDown size={14}/>{busy === "pdf" ? "Preparing…" : "PDF report"}</button>
    <button disabled={!available || busy !== null} onClick={() => run("csv")}><BarChart3 size={14}/>{busy === "csv" ? "Preparing…" : "CSV data"}</button>
    {!compact && <button disabled={!available || busy !== null} onClick={() => run("json")}><FileJson size={14}/>JSON record</button>}
    {!available && <small>Run the live demo to enable verified exports.</small>}
  </div>;
}

function AuditPage({ events, result }: { events: AuditEvent[]; result: DemoResult }) {
  return <div className="content-page"><div className="page-intro"><div><span className="section-kicker">AGENT ACTIVITY</span><h1>Complete audit trail</h1><p>A durable decision record from buyer intent through revenue attribution.</p></div><ExportActions result={result} /></div><div className="audit-proof-row"><div><ShieldCheck size={17}/><span><strong>Policy gated</strong><small>Buyer and merchant rules passed</small></span></div><div><RefreshCcw size={17}/><span><strong>1 bounded recovery</strong><small>Full policy validation rerun</small></span></div><div><CircleDollarSign size={17}/><span><strong>{money(result.incremental_revenue)} attributed</strong><small>Contextual cross-sell only</small></span></div><div><LockKeyhole size={17}/><span><strong>Server persisted</strong><small>Export integrity hashed</small></span></div></div><div className="audit-full"><div className="audit-full-head"><span>SESSION</span><code>{result.session_id}</code><i /><b><LockKeyhole size={14} /> INTEGRITY HASH INCLUDED ON EXPORT</b></div>{events.map((event, index) => <div className="timeline-row" key={event.id}><div className="timeline-time"><strong>+{event.offset_seconds}s</strong><span>{new Date(event.created_at).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", second: "2-digit" })}</span></div><div className="timeline-track"><div className={`timeline-dot ${event.status.toLowerCase()}`}>{event.status === "FAILED" ? <X size={12} /> : <Check size={12} />}</div>{index < events.length - 1 && <i />}</div><div className="timeline-content"><div><span>{event.actor}</span><b className={event.status.toLowerCase()}>{event.status}</b></div><h3>{prettyEvent(event.event_type)}</h3><p>{event.summary}</p>{Object.keys(event.metadata).length > 0 && <details><summary>View event metadata</summary><pre>{JSON.stringify(event.metadata, null, 2)}</pre></details>}</div></div>)}</div></div>;
}

function StorefrontPage({ onDemo, result }: { onDemo: () => void; result: DemoResult }) {
  const endpoints = ["/.well-known/agent-commerce", "/api/agent/catalog", "/api/agent/search", "/api/agent/products/{id}", "/api/agent/quote", "/api/agent/checkout"];
  const paymentStatus = result.provider.includes("Razorpay") ? "Test order API · Simulated outcome" : "Demo provider · Simulated";
  return <div className="content-page"><div className="page-intro"><div><span className="section-kicker">AI STOREFRONT</span><h1>Your merchant is AI-buyable.</h1><p>A structured commerce surface designed for autonomous buyer agents.</p></div><div className="live-badge"><span /> LIVE</div></div><div className="storefront-hero"><div><div className="store-globe"><Store size={34} /><span /><span /></div><div><span>DEMO ELECTRONICS</span><h2>Agent commerce gateway</h2><p>Catalog, checkout, policies, and payment recovery are online.</p></div></div><div className="store-actions"><button className="button primary"><Copy size={16} /> Copy agent endpoint</button><button className="button secondary" onClick={onDemo}><Play size={16} /> Test buyer agent</button></div></div><div className="status-grid">{[["Machine-readable catalog", "68 products", Boxes], ["Commerce API", "6 endpoints", Code2], ["Payments", paymentStatus, CreditCard], ["Policy Engine", "11 rules active", ShieldCheck]].map(([name, value, Icon]) => <div key={String(name)}><div className="status-icon"><Icon size={19} /></div><span>{name as string}</span><strong>{value as string}</strong><b><CheckCircle2 size={13} /> ACTIVE</b></div>)}</div><div className="endpoint-card"><div className="card-title"><div><span className="section-kicker">INTERNAL AGENT COMMERCE API</span><h3>Machine-readable endpoints</h3></div><span className="neutral-pill">agentcart-internal-v1</span></div>{endpoints.map((endpoint, i) => <div className="endpoint" key={endpoint}><span>{i === 0 ? "GET" : i > 3 ? "POST" : "GET"}</span><code>{endpoint}</code><button><Copy size={14} /></button></div>)}<p className="protocol-note"><ShieldCheck size={15} /> This is AgentCart’s internal interface. ACP, AP2, and x402 adapters are extension points—not claimed compatibility.</p></div></div>;
}

function PolicyPage() {
  return <div className="content-page"><div className="page-intro"><div><span className="section-kicker">POLICY CENTER</span><h1>Boundaries before autonomy.</h1><p>Deterministic controls govern every agent-proposed money action.</p></div><button className="button primary"><Check size={16} /> Save policies</button></div><div className="policy-page-grid"><PolicySettings title="Buyer policies" icon={Bot} accent="blue" rows={[["Maximum autonomous purchase", "₹6,500", "money"], ["Require approval above", "₹6,500", "money"], ["Cross-sells", "Enabled", "toggle"], ["Maximum cross-sell amount", "₹1,000", "money"], ["Allowed payment methods", "UPI, Card", "chips"]]} /><PolicySettings title="Merchant policies" icon={Store} accent="green" rows={[["Automatic upsells", "Enabled", "toggle"], ["Maximum upsell percentage", "20%", "money"], ["Minimum inventory", "2 units", "money"], ["Maximum autonomous order", "₹25,000", "money"], ["Alternative payment recovery", "Enabled", "toggle"]]} /></div><div className="safety-flow"><div><ShieldCheck size={24} /><span><strong>Financial action lifecycle</strong><small>No agent can skip or reorder these gates.</small></span></div>{["PROPOSE", "VALIDATE", "AUTHORIZE", "EXECUTE", "VERIFY", "AUDIT"].map((step, i) => <span key={step}>{step}{i < 5 && <ChevronRight size={14} />}</span>)}</div></div>;
}

function PolicySettings({ title, icon: Icon, accent, rows }: { title: string; icon: typeof Bot; accent: string; rows: string[][] }) {
  return <section className="settings-card"><div className="settings-head"><div className={`settings-icon ${accent}`}><Icon size={20} /></div><div><h3>{title}</h3><p>Applied to autonomous checkout sessions</p></div><span>ACTIVE</span></div>{rows.map(([label, value, type]) => <div className="setting-row" key={label}><div><strong>{label}</strong><small>{label.includes("Maximum") ? "Hard limit enforced by policy engine" : "Applies before transaction execution"}</small></div>{type === "toggle" ? <button className="toggle on"><i /></button> : type === "chips" ? <div className="method-chips"><span>UPI</span><span>Card</span></div> : <div className="value-input">{value}</div>}</div>)}</section>;
}

function RevenuePage() {
  const bars = [54, 62, 58, 76, 70, 82, 79, 91, 86, 100, 94, 108];
  return <div className="content-page"><div className="page-intro"><div><span className="section-kicker">REVENUE ATTRIBUTION</span><h1>Agent-generated revenue</h1><p>Only demonstrated cross-sells, upsells, and recovered value are attributed.</p></div><div className="date-filter"><Clock3 size={15} /> Last 30 days <ChevronRight size={14} /></div></div><div className="revenue-summary"><div><span>AGENT-GENERATED REVENUE</span><strong>₹41,860</strong><small><TrendingUp size={14} /> 15.4% vs previous period</small></div><div className="revenue-breakdown">{[["Cross-sell revenue", "₹27,420", "65.5%"], ["Upsell revenue", "₹8,940", "21.4%"], ["Recovered payments", "₹5,500", "13.1%"]].map(([label, value, pct]) => <div key={label}><span>{label}</span><strong>{value}</strong><i><b style={{ width: pct }} /></i><small>{pct}</small></div>)}</div></div><div className="chart-card"><div className="card-title"><div><span className="section-kicker">GMV UPLIFT</span><h3>Base GMV vs AgentCart GMV</h3></div><div className="legend"><span><i className="base" /> Base GMV</span><span><i className="agent" /> Incremental</span></div></div><div className="bar-chart">{bars.map((bar, i) => <div className="bar-group" key={i}><div className="bar-stack" style={{ height: `${bar}px` }}><i style={{ height: `${Math.round(bar * .82)}px` }} /><b /></div><span>{["Jul 22", "24", "26", "28", "30", "Aug 1", "3", "5", "7", "9", "11", "13"][i]}</span></div>)}</div></div><div className="metric-row">{[["Base GMV", "₹3,43,060"], ["AgentCart GMV", "₹3,84,920"], ["Cross-sell attach rate", "18.7%"], ["AOV uplift", "+10.9%"], ["Recovered value", "₹5,500"]].map(([label, value]) => <div key={label}><span>{label}</span><strong>{value}</strong></div>)}</div></div>;
}

function PlaceholderPage({ title, onDemo }: { title: string; onDemo: () => void }) {
  return <div className="content-page"><div className="page-intro"><div><span className="section-kicker">{title.toUpperCase()}</span><h1>{title}</h1><p>The P0 commerce path is operational. This workspace view is intentionally focused.</p></div></div><div className="empty-state"><div><PackageCheck size={32} /></div><h2>Built around the live transaction</h2><p>Run the canonical buyer-to-merchant purchase to inspect this capability in context.</p><button className="button primary" onClick={onDemo}><Play size={16} /> Run AI Commerce Demo</button></div></div>;
}

function KeyboardArt() { return <div className="keys">{Array.from({ length: 18 }).map((_, i) => <i key={i} />)}</div>; }
function WifiIcon() { return <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M5 12.55a11 11 0 0114.08 0M1.42 9a16 16 0 0121.16 0M8.53 16.11a6 6 0 016.95 0M12 20h.01" /></svg>; }

export function AgentCartApp() {
  const [landing, setLanding] = useState(true);
  const [page, setPage] = useState("Overview");
  const [result, setResult] = useState<DemoResult>(FALLBACK);
  const [visibleEvents, setVisibleEvents] = useState<AuditEvent[]>([]);
  const [running, setRunning] = useState(false);
  const [elapsed, setElapsed] = useState(0);
  const timer = useRef<ReturnType<typeof setInterval> | null>(null);
  const eventStream = useRef<EventSource | null>(null);
  const started = useRef(0);

  const stopDemoStreams = useCallback(() => {
    if (timer.current) clearInterval(timer.current);
    timer.current = null;
    eventStream.current?.close();
    eventStream.current = null;
  }, []);
  useEffect(() => stopDemoStreams, [stopDemoStreams]);
  useEffect(() => { window.scrollTo({ top: 0, behavior: "auto" }); }, [landing, page]);

  const runDemo = useCallback(async () => {
    stopDemoStreams();
    setLanding(false); setPage("Overview"); setRunning(true); setVisibleEvents([]); setElapsed(0);
    let trace = FALLBACK;
    try {
      const response = await fetch(`${API_URL}/api/demo/start`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ text: REQUEST }) });
      if (response.ok) trace = await response.json();
    } catch { /* Explicit demo fallback remains clearly marked in the provider chip. */ }
    setResult(trace);
    started.current = Date.now();
    const runLocalFallback = () => {
      stopDemoStreams(); started.current = Date.now();
      timer.current = setInterval(() => {
        const seconds = (Date.now() - started.current) / 1000;
        setElapsed(seconds);
        setVisibleEvents(trace.events.filter((event) => event.offset_seconds <= seconds));
        if (seconds >= 45.5) { stopDemoStreams(); setRunning(false); setElapsed(45); setVisibleEvents(trace.events); }
      }, 120);
    };
    if (trace.session_id === "session_demo_preview" || typeof EventSource === "undefined") { runLocalFallback(); return; }
    let received = 0;
    timer.current = setInterval(() => setElapsed(Math.min(45, (Date.now() - started.current) / 1000)), 120);
    const source = new EventSource(`${API_URL}/api/sessions/${trace.session_id}/events`);
    eventStream.current = source;
    source.onmessage = (message) => {
      const event = JSON.parse(message.data) as AuditEvent;
      received += 1;
      setElapsed(event.offset_seconds);
      setVisibleEvents((current) => current.some((item) => item.id === event.id) ? current : [...current, event]);
    };
    source.addEventListener("complete", () => {
      stopDemoStreams(); setRunning(false); setElapsed(45); setVisibleEvents(trace.events);
    });
    source.onerror = () => {
      source.close(); eventStream.current = null;
      if (received === 0) runLocalFallback();
      else { stopDemoStreams(); setRunning(false); }
    };
  }, [stopDemoStreams]);

  const openDashboard = () => { setLanding(false); setPage("Overview"); setVisibleEvents(result.events); setElapsed(45); };
  const pageContent = useMemo(() => {
    if (page === "Overview") return <Overview result={result} visibleEvents={visibleEvents} elapsed={elapsed} running={running} onAudit={() => setPage("Agent Activity")} />;
    if (page === "Agent Activity" || page === "Transactions") return <AuditPage events={visibleEvents.length ? visibleEvents : result.events} result={result} />;
    if (page === "AI Storefront") return <StorefrontPage onDemo={runDemo} result={result} />;
    if (page === "Policies") return <PolicyPage />;
    if (page === "Revenue") return <RevenuePage />;
    return <PlaceholderPage title={page} onDemo={runDemo} />;
  }, [page, result, visibleEvents, elapsed, running, runDemo]);

  if (landing) return <Landing onLaunch={runDemo} onOpen={openDashboard} />;
  return <div className="app-shell"><Sidebar active={page} onNavigate={setPage} onDemo={runDemo} result={result} /><div className="main-shell"><Header title={page} running={running} onDemo={runDemo} /><main className="dashboard-content">{pageContent}</main></div></div>;
}
