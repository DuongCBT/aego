import { motion } from "motion/react";
import { 
  Shield, AlertTriangle, FileCheck, CheckCircle2, 
  Activity, ArrowUpRight, TrendingUp, Cpu, Server, Lock 
} from "lucide-react";
import { 
  ResponsiveContainer, AreaChart, Area, XAxis, YAxis, 
  CartesianGrid, Tooltip, BarChart, Bar, Legend, PieChart, Pie, Cell 
} from "recharts";
import { Policy } from "../types";

// High-fidelity presentation stats data
const EVENT_TREND_DATA = [
  { name: "00:00", CCCD: 12, CreditCard: 45, SSN: 2 },
  { name: "04:00", CCCD: 8, CreditCard: 30, SSN: 5 },
  { name: "08:00", CCCD: 25, CreditCard: 74, SSN: 14 },
  { name: "12:00", CCCD: 94, CreditCard: 185, SSN: 48 }, // Peak operational hours
  { name: "16:00", CCCD: 60, CreditCard: 120, SSN: 30 },
  { name: "20:00", CCCD: 32, CreditCard: 65, SSN: 12 },
  { name: "24:00", CCCD: 15, CreditCard: 40, SSN: 4 }
];

const DATA_DISTRIBUTION = [
  { name: "Vietnamese CCCD", value: 320, color: "#06b6d4" },
  { name: "Credit Cards (PAN)", value: 580, color: "#8b5cf6" },
  { name: "Tax Identifiers", value: 180, color: "#f59e0b" },
  { name: "National SSNs", value: 140, color: "#ef4444" }
];

const COMPLIANCE_COVERAGE = [
  { name: "PDPL Vietnam", rate: 85, color: "#06b6d4" },
  { name: "PCI-DSS v4.0", rate: 100, color: "#10b981" },
  { name: "PDPA Singapore", rate: 70, color: "#e11d48" },
  { name: "MAS TRM Guidelines", rate: 92, color: "#8b5cf6" }
];

interface ExecutiveDashboardProps {
  policies: Policy[];
  onNavigate: (tab: string) => void;
}

export default function ExecutiveDashboard({ policies, onNavigate }: ExecutiveDashboardProps) {
  const activeCount = policies.filter(p => p.status === "Active").length;
  const draftCount = policies.filter(p => p.status === "Draft").length;
  const avgRisk = Math.round(policies.reduce((acc, p) => acc + (p.riskScore || 0), 0) / (policies.length || 1));

  return (
    <div className="space-y-6">
      {/* Title & Status Bar */}
      <div className="flex flex-col md:flex-row md:items-center md:justify-between border-b border-[#27272a] pb-5 gap-4">
        <div>
          <h1 className="text-2xl font-semibold font-display tracking-tight text-white flex items-center gap-2">
            <Shield className="w-6 h-6 text-blue-500" /> Executive Security Dashboard
          </h1>
          <p className="text-sm text-zinc-400 mt-1">
            Real-time compliance status, threat vectors, telemetry counts, and unified DLP policy coverage metrics.
          </p>
        </div>
        
        {/* Connection status ticker */}
        <div className="flex items-center gap-3 bg-[#18181b] border border-[#27272a] px-3 py-1.5 rounded text-xs font-mono">
          <span className="relative flex h-2 w-2">
            <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-blue-500 opacity-75"></span>
            <span className="relative inline-flex rounded-full h-2 w-2 bg-blue-600"></span>
          </span>
          <span className="text-blue-500 font-semibold uppercase tracking-wider">COGNITIVE POLICY SERVICE: LIVE</span>
        </div>
      </div>

      {/* Top Level Metric Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="bg-[#18181b] border border-[#27272a] p-5 rounded-lg flex items-center justify-between glow-cyan">
          <div className="space-y-1">
            <p className="text-xs font-mono text-zinc-400 uppercase tracking-wider">Active DLP Policies</p>
            <p className="text-3xl font-bold font-display text-white">{activeCount}</p>
            <p className="text-xs text-zinc-400 flex items-center gap-0.5">
              Across <span className="text-blue-500 font-semibold">{policies.length} total defined</span> rules
            </p>
          </div>
          <div className="p-2.5 bg-blue-600/10 border border-blue-500/20 rounded text-blue-500">
            <CheckCircle2 className="w-5 h-5 pointer-events-none" />
          </div>
        </div>

        <div className="bg-[#18181b] border border-[#27272a] p-5 rounded-lg flex items-center justify-between">
          <div className="space-y-1">
            <p className="text-xs font-mono text-zinc-400 uppercase tracking-wider">Unresolved Policy Drafts</p>
            <p className="text-3xl font-bold font-display text-amber-500">{draftCount}</p>
            <p className="text-xs text-zinc-400 flex items-center gap-0.5">
              Requires AI code audits
            </p>
          </div>
          <div className="p-2.5 bg-amber-500/10 border border-amber-500/20 rounded text-amber-500">
            <AlertTriangle className="w-5 h-5 pointer-events-none" />
          </div>
        </div>

        <div className="bg-[#18181b] border border-[#27272a] p-5 rounded-lg flex items-center justify-between">
          <div className="space-y-1">
            <p className="text-xs font-mono text-zinc-400 uppercase tracking-wider">Mean Risk Level</p>
            <p className="text-3xl font-bold font-display text-[#ef4444]">{avgRisk}%</p>
            <p className="text-xs text-zinc-400 flex items-center gap-1">
              <TrendingUp className="w-3.5 h-3.5 text-[#ef4444] inline pointer-events-none" />
              Before strict AI optimization
            </p>
          </div>
          <div className="p-2.5 bg-red-500/10 border border-red-500/20 rounded text-[#ef4444]">
            <Activity className="w-5 h-5 pointer-events-none" />
          </div>
        </div>

        <div className="bg-[#18181b] border border-[#27272a] p-5 rounded-lg flex items-center justify-between">
          <div className="space-y-1">
            <p className="text-xs font-mono text-zinc-400 uppercase tracking-wider">GDPR & PDPL Compliance</p>
            <p className="text-3xl font-bold font-display text-emerald-500">92%</p>
            <p className="text-xs text-emerald-500 flex items-center gap-0.5">
              Audit score matches industry benchmarks
            </p>
          </div>
          <div className="p-2.5 bg-emerald-500/10 border border-emerald-500/20 rounded text-emerald-500">
            <FileCheck className="w-5 h-5 pointer-events-none" />
          </div>
        </div>
      </div>

      {/* Main Graph Content */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        
        {/* Violation Area Chart - Occupies 2 columns */}
        <div className="lg:col-span-2 bg-[#18181b] border border-[#27272a] p-5 rounded-lg space-y-4">
          <div className="flex items-center justify-between">
            <div>
              <h3 className="text-lg font-medium font-display text-white">Sensitive Outbound Encounters</h3>
              <p className="text-xs text-zinc-400 mt-0.5">Continuous payload checks matching CCCD (Citizen Card) and Visa/MC card credentials.</p>
            </div>
            <span className="text-xs text-blue-400 bg-blue-900/10 border border-blue-500/20 px-2 py-0.5 rounded font-mono">
              24-Hour Horizon
            </span>
          </div>
          
          <div className="h-[280px] w-full text-zinc-300">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={EVENT_TREND_DATA} margin={{ top: 10, right: 10, left: -20, bottom: 0 }}>
                <defs>
                  <linearGradient id="colorCCCD" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#3b82f6" stopOpacity={0.2}/>
                    <stop offset="95%" stopColor="#3b82f6" stopOpacity={0}/>
                  </linearGradient>
                  <linearGradient id="colorCard" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#8b5cf6" stopOpacity={0.2}/>
                    <stop offset="95%" stopColor="#8b5cf6" stopOpacity={0}/>
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="#27272a" opacity={0.6} />
                <XAxis dataKey="name" stroke="#71717a" fontSize={11} tickLine={false} />
                <YAxis stroke="#71717a" fontSize={11} tickLine={false} />
                <Tooltip 
                  contentStyle={{ backgroundColor: "#18181b", borderColor: "#27272a", borderRadius: "4px" }}
                  labelStyle={{ color: "#a1a1aa", fontSize: "11px", fontWeight: "bold" }}
                />
                <Legend iconType="circle" wrapperStyle={{ fontSize: "11px" }} />
                <Area type="monotone" dataKey="CCCD" name="Vietnamese CCCD" stroke="#3b82f6" strokeWidth={2} fillOpacity={1} fill="url(#colorCCCD)" />
                <Area type="monotone" dataKey="CreditCard" name="Credit Cards" stroke="#8b5cf6" strokeWidth={2} fillOpacity={1} fill="url(#colorCard)" />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Data Distribution Pie */}
        <div className="bg-[#18181b] border border-[#27272a] p-5 rounded-lg flex flex-col justify-between">
          <div>
            <h3 className="text-lg font-medium font-display text-white">Sensitive Asset Classifications</h3>
            <p className="text-xs text-zinc-400 mt-0.5">Matches categorized across structured storage and email payloads.</p>
          </div>

          <div className="h-[180px] flex items-center justify-center">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={DATA_DISTRIBUTION}
                  cx="50%"
                  cy="50%"
                  innerRadius={55}
                  outerRadius={75}
                  paddingAngle={5}
                  dataKey="value"
                >
                  {DATA_DISTRIBUTION.map((entry, index) => (
                    <Cell key={`cell-${index}`} fill={entry.color === "#06b6d4" ? "#3b82f6" : entry.color} />
                  ))}
                </Pie>
                <Tooltip 
                  contentStyle={{ backgroundColor: "#18181b", borderColor: "#27272a", borderRadius: "4px" }}
                />
              </PieChart>
            </ResponsiveContainer>
          </div>

          <div className="space-y-2 mt-4">
            {DATA_DISTRIBUTION.map((item, index) => (
              <div key={index} className="flex items-center justify-between text-xs font-mono">
                <span className="flex items-center gap-2 text-zinc-300">
                  <span className="w-2.5 h-2.5 rounded-full" style={{ backgroundColor: item.color === "#06b6d4" ? "#3b82f6" : item.color }}></span>
                  {item.name}
                </span>
                <span className="text-white font-semibold">{item.value} matches</span>
              </div>
            ))}
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        
        {/* Compliance Coverage Bar Chart */}
        <div className="bg-[#18181b] border border-[#27272a] p-5 rounded-lg space-y-4 lg:col-span-2">
          <div>
            <h3 className="text-lg font-medium font-display text-white">DLP Compliance Audit Index</h3>
            <p className="text-xs text-zinc-400 mt-0.5">Audit checklist progress metrics across key global and regional data laws.</p>
          </div>
          
          <div className="h-[210px]">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={COMPLIANCE_COVERAGE} layout="vertical" margin={{ top: 5, right: 10, left: 30, bottom: 5 }}>
                <CartesianGrid stroke="#27272a" strokeDasharray="3 3" horizontal={false} opacity={0.6} />
                <XAxis type="number" domain={[0, 100]} stroke="#71717a" fontSize={11} tickFormatter={(v) => `${v}%`} />
                <YAxis dataKey="name" type="category" stroke="#a1a1aa" fontSize={11} tickLine={false} width={110} />
                <Tooltip 
                  contentStyle={{ backgroundColor: "#18181b", borderColor: "#27272a" }}
                  formatter={(value) => [`${value}% Audit Coverage`, 'Complied Rate']}
                />
                <Bar dataKey="rate" name="Audit Rate" radius={[0, 4, 4, 0]} barSize={16}>
                  {COMPLIANCE_COVERAGE.map((entry, index) => (
                    <Cell key={`cell-${index}`} fill={entry.color === "#06b6d4" ? "#3b82f6" : entry.color} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Real-time Threat Ticker / Audit Logs */}
        <div className="bg-[#18181b] border border-[#27272a] p-5 rounded-lg flex flex-col justify-between">
          <div className="space-y-4">
            <div>
              <h3 className="text-lg font-medium font-display text-white">Live System Incidents</h3>
              <p className="text-xs text-zinc-400 mt-0.5">Real-time alerts generated across client intercept vectors.</p>
            </div>

            <div className="space-y-3 max-h-[190px] overflow-y-auto pr-1">
              <div className="bg-[#09090b] border-l-2 border-red-500 p-2.5 border border-[#27272a]/30 rounded text-xs">
                <div className="flex items-center justify-between">
                  <span className="font-semibold text-red-500">BLOCK: OUTBOUND SMTP</span>
                  <span className="text-[10px] text-zinc-500 font-mono">09:34 Z</span>
                </div>
                <p className="text-zinc-300 mt-1">Matched 3x credit card numbers in message body</p>
                <div className="text-[10px] text-zinc-500 mt-1 font-mono">Source: user.viet@fintech.vn</div>
              </div>

              <div className="bg-[#09090b] border-l-2 border-blue-500 p-2.5 border border-[#27272a]/30 rounded text-xs">
                <div className="flex items-center justify-between">
                  <span className="font-semibold text-blue-500">MASK: HTTP POST</span>
                  <span className="text-[10px] text-zinc-500 font-mono">09:12 Z</span>
                </div>
                <p className="text-zinc-300 mt-1">Observed Vietnamese CCCD pattern sequence. Successfully tokenized</p>
                <div className="text-[10px] text-zinc-500 mt-1 font-mono">Endpoint: /v1/user/onboarding</div>
              </div>

              <div className="bg-[#09090b] border-l-2 border-amber-500 p-2.5 border border-[#27272a]/30 rounded text-xs">
                <div className="flex items-center justify-between">
                  <span className="font-semibold text-amber-500">QUARANTINE: SFTP EXPORT</span>
                  <span className="text-[10px] text-zinc-500 font-mono">08:45 Z</span>
                </div>
                <p className="text-zinc-300 mt-1">Bulky file transfer containing tax identifiers</p>
                <div className="text-[10px] text-zinc-500 mt-1 font-mono">Target: backup-cloud-external.cf</div>
              </div>
            </div>
          </div>

          <button 
            type="button"
            onClick={() => onNavigate("AI Policy Generator")}
            className="w-full flex items-center justify-center gap-1.5 bg-[#18181b] border border-[#27272a] hover:border-blue-500 hover:text-white text-zinc-300 py-1.5 md:py-2 px-3 text-xs md:text-sm font-medium rounded transition mt-4 cursor-pointer"
          >
            <Cpu className="w-4 h-4 text-blue-500 pointer-events-none" /> Generate Custom Policy with AI
          </button>
        </div>
      </div>
    </div>
  );
}
