import React, { useState, useEffect, useRef } from "react";
import { motion, AnimatePresence } from "motion/react";
import {
  Shield, ShieldCheck, Activity, Users, FileLock, Sparkles,
  Settings, GitCommit, LayoutDashboard, Sliders, Menu, X,
  HelpCircle, ChevronDown, Download, Radio, ClipboardCheck,
  Search, Check, Clock, Filter, LogOut, Loader2
} from "lucide-react";

// Module Imports
import { Policy, ComplianceTemplate, MaskingRule, RuleNode } from "./types";
import { INITIAL_MASKING_RULES } from "./mockData";
import * as policiesApi from "./api/policies";
import { useAuth } from "./auth/AuthContext";
import LoginPage from "./components/LoginPage";
import ExecutiveDashboard from "./components/ExecutiveDashboard";
import PolicyManagement from "./components/PolicyManagement";
import AIPolicyGenerator from "./components/AIPolicyGenerator";
import VisualPolicyBuilder from "./components/VisualPolicyBuilder";
import AIReviewCenter from "./components/AIReviewCenter";
import VersionHistory from "./components/VersionHistory";
import ComplianceTemplates from "./components/ComplianceTemplates";
import ImportExport from "./components/ImportExport";
import SettingsView from "./components/Settings";

export default function App() {
  const { user, isLoading: isAuthLoading } = useAuth();

  if (isAuthLoading) {
    return (
      <div className="min-h-screen bg-[#09090b] flex items-center justify-center text-zinc-500">
        <Loader2 className="w-6 h-6 animate-spin" />
      </div>
    );
  }

  if (!user) {
    return <LoginPage />;
  }

  return <AuthenticatedApp />;
}

function AuthenticatedApp() {
  const { user, logout } = useAuth();
  const [activeTab, setActiveTab] = useState<string>("Executive Dashboard");
  const [policies, setPolicies] = useState<Policy[]>([]);
  const [selectedPolicy, setSelectedPolicy] = useState<Policy | null>(null);
  // Rule Engine's real masking-rule endpoints land in Phase 2 alongside
  // Settings.tsx's rewiring - INITIAL_MASKING_RULES stays as this screen's
  // seed state until then.
  const [maskingRules, setMaskingRules] = useState<MaskingRule[]>(INITIAL_MASKING_RULES);
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  const [isSwitcherOpen, setIsSwitcherOpen] = useState(false);
  const [switcherSearch, setSwitcherSearch] = useState("");
  const [switcherStatusFilter, setSwitcherStatusFilter] = useState<string>("All");
  const [toastMessage, setToastMessage] = useState<string | null>(null);

  const switcherRef = useRef<HTMLDivElement>(null);

  // Close switcher dropdown when clicking outside
  useEffect(() => {
    function handleClickOutside(event: MouseEvent) {
      if (switcherRef.current && !switcherRef.current.contains(event.target as Node)) {
        setIsSwitcherOpen(false);
      }
    }
    document.addEventListener("mousedown", handleClickOutside);
    return () => {
      document.removeEventListener("mousedown", handleClickOutside);
    };
  }, []);

  // Dismiss toast automatically after 3.5s
  useEffect(() => {
    if (toastMessage) {
      const timer = setTimeout(() => {
        setToastMessage(null);
      }, 3500);
      return () => clearTimeout(timer);
    }
  }, [toastMessage]);

  const handleSwitchActivePolicy = (policy: Policy) => {
    setSelectedPolicy(policy);
    setToastMessage(`Switched to "${policy.name}"`);
    setIsSwitcherOpen(false);

    // Dynamic sync of browser url route if currently in visual builder tab
    if (activeTab === "Visual Policy Builder") {
      window.history.pushState({}, "", `/builder/${policy.id}`);
    }
  };

  const getPolicySeverity = (p: Policy) => {
    const actionNode = p.nodes.find(n => n.type === 'action');
    return actionNode?.properties.severity || 'High';
  };

  const getStatusBadge = (status: string) => {
    if (status === "Active") return "bg-emerald-950/40 text-emerald-400 border-emerald-900/40";
    if (status === "Draft") return "bg-amber-950/40 text-amber-500 border-amber-900/40";
    return "bg-zinc-900/50 text-zinc-500 border-zinc-800/60";
  };

  const getSeverityBadge = (severity: string) => {
    switch(severity) {
      case 'Critical': return "bg-red-950/45 text-red-400 border-red-900/30";
      case 'High': return "bg-orange-950/45 text-orange-400 border-orange-900/30";
      case 'Medium': return "bg-yellow-950/45 text-yellow-500 border-yellow-900/30";
      default: return "bg-blue-950/45 text-blue-400 border-blue-900/30";
    }
  };

  // Sync state with the real backend's Policy list (be/api/routers/policies.py).
  const fetchPolicies = async (policyIdToSelect?: string) => {
    try {
      const { policies: data } = await policiesApi.listPolicies();
      setPolicies(data);
      if (data.length > 0) {
        if (policyIdToSelect) {
          const match = data.find((p) => p.id === policyIdToSelect);
          setSelectedPolicy(match || data[0]);
        } else {
          setSelectedPolicy(prev => {
            const stillExists = data.find((p) => p.id === prev?.id);
            return stillExists || data[0];
          });
        }
      } else {
        setSelectedPolicy(null);
      }
    } catch (err) {
      console.error("Error fetching policies:", err);
    }
  };

  useEffect(() => {
    // Initial Route check on load (Visual Policy Builder check)
    const path = window.location.pathname;
    const match = path.match(/^\/builder\/([A-Za-z0-9-]+)$/);
    let initialSelectedId = undefined;
    if (match) {
      initialSelectedId = match[1];
      setActiveTab("Visual Policy Builder");
    }
    
    fetchPolicies(initialSelectedId);

    // Dynamic browser back/forward buttons listening
    const handlePopState = () => {
      const curPath = window.location.pathname;
      const m = curPath.match(/^\/builder\/([A-Za-z0-9-]+)$/);
      if (m) {
        const pId = m[1];
        setActiveTab("Visual Policy Builder");
        fetchPolicies(pId);
      } else {
        // Fallback to Dashboard index
        setActiveTab("Executive Dashboard");
        fetchPolicies();
      }
    };

    window.addEventListener("popstate", handlePopState);
    return () => window.removeEventListener("popstate", handlePopState);
  }, []);

  // Standard custom router browser url update
  const handleNavigate = (tabName: string) => {
    setActiveTab(tabName);
    if (tabName === "Visual Policy Builder" && selectedPolicy) {
      window.history.pushState({}, "", `/builder/${selectedPolicy.id}`);
    } else if (tabName === "Visual Policy Builder") {
      window.history.pushState({}, "", `/builder`);
    } else {
      window.history.pushState({}, "", `/`);
    }
  };

  // Selects an existing policy from the loaded list (no network call - the
  // Policy object already came from the real backend), or, if given a
  // locally-fabricated one that isn't in `policies` yet (AIPolicyGenerator/
  // ComplianceTemplates still build these client-side pending their own
  // Phase 2 rewiring onto /ai/policies/generate and
  // /compliance/templates/{id}/apply), creates a real backend Policy from
  // its name/description. Graph content (nodes/connections) isn't
  // persisted here - there is no generic "save everything" endpoint; that
  // becomes the Builder module's job once VisualPolicyBuilder is rewired.
  const handleSelectPolicy = async (newPolicy: Policy) => {
    const existing = policies.find(p => p.id === newPolicy.id);
    if (existing) {
      setSelectedPolicy(existing);
      return existing;
    }
    try {
      const saved = await policiesApi.createPolicy(newPolicy.name, newPolicy.description || null);
      setSelectedPolicy(saved);
      setPolicies(prev => [saved, ...prev]);
      return saved;
    } catch (err) {
      console.error("Error creating policy:", err);
      return undefined;
    }
  };

  // Handle template deployment inside compliance blueprints tab (Step 3/4)
  const handleLoadTemplate = async (template: ComplianceTemplate) => {
    const deploymentName = `TEMP-${template.framework.replace(/\s+/g, '')}:${template.name.slice(0, 15)}`;
    const newPolicy: Policy = {
      id: `tpl-${Date.now()}`,
      name: `${template.framework}: Automated Baseline Matrix`,
      description: template.description,
      status: "Draft",
      version: "v1.0.0",
      industry: (template.industry.split("/")[0].trim() || "Financial Services") as 'Banking' | 'Financial Services' | 'Insurance' | 'Enterprise' | 'All',
      frameworks: [template.framework],
      nodes: template.suggestedNodes,
      connections: template.suggestedConnections || [],
      riskScore: template.riskScore || 40,
      lastModifiedBy: user.fullName,
      createdAt: new Date().toISOString(),
      updatedAt: new Date().toISOString(),
      history: template.history || [
        {
          id: `hist-temp-${Date.now()}`,
          version: "v1.0.0",
          createdAt: new Date().toISOString(),
          createdBy: user.fullName,
          commitMessage: `Initialized standard baseline complying with ${template.framework} security directives.`,
          status: "Draft",
          nodesSnapshot: template.suggestedNodes
        }
      ],
      findings: template.findings || []
    };

    const saved = await handleSelectPolicy(newPolicy);
    if (saved && saved.id) {
      handleNavigate("Visual Policy Builder");
    }
  };

  // No generic "save everything" endpoint exists on the backend (graph
  // content is owned by the Builder module, metadata edits by dedicated
  // fields) - kept local-only until VisualPolicyBuilder is rewired in
  // Phase 2 to persist through GET/PUT /policies/{id}/versions/{id}/builder.
  const handleUpdatePolicy = async (updatedPolicy: Policy) => {
    setSelectedPolicy(updatedPolicy);
    setPolicies(prev => prev.map(p => p.id === updatedPolicy.id ? updatedPolicy : p));
  };

  const handleDeletePolicy = async (id: string) => {
    try {
      await policiesApi.deletePolicy(id);
      const confirmedDeleted = policies.filter(p => p.id !== id);
      setPolicies(confirmedDeleted);
      if (selectedPolicy?.id === id) {
        setSelectedPolicy(confirmedDeleted[0] || null);
      }
    } catch (err) {
      console.error("Error deleting policy:", err);
    }
  };

  // 'Active'/'Disabled' map onto real backend lifecycle transitions
  // (activate/archive). 'Draft' has no safe real equivalent yet (the
  // backend's only Policy-level path back to Draft is Archived->Draft,
  // which has no exposed endpoint) - full per-status transition UI is
  // Phase 2 work on PolicyManagement.tsx.
  const handleChangeStatus = async (id: string, newStatus: 'Active' | 'Draft' | 'Disabled') => {
    try {
      const updated =
        newStatus === 'Active' ? await policiesApi.activatePolicy(id)
        : newStatus === 'Disabled' ? await policiesApi.archivePolicy(id)
        : undefined;
      if (!updated) {
        console.warn(`No backend transition available yet for status "${newStatus}"`);
        return;
      }
      setSelectedPolicy(prev => (prev?.id === id ? updated : prev));
      setPolicies(prev => prev.map(p => p.id === id ? updated : p));
    } catch (err) {
      console.error("Error changing policy status:", err);
    }
  };

  // Masking settings toggles inside panel
  const handleToggleMaskingRule = (id: string) => {
    setMaskingRules(prev => prev.map(r => r.id === id ? { ...r, enabled: !r.enabled } : r));
  };

  const handleToggleTokenVault = (id: string) => {
    setMaskingRules(prev => prev.map(r => r.id === id ? { ...r, useTokenVault: !r.useTokenVault } : r));
  };

  // Tabs vertical menu configuration
  const tabsList = [
    { name: "Executive Dashboard", icon: LayoutDashboard },
    { name: "Policy Management", icon: ClipboardCheck },
    { name: "AI Policy Generator", icon: Sparkles },
    { name: "Visual Policy Builder", icon: Sliders },
    { name: "AI Review Center", icon: Activity },
    { name: "Version History", icon: GitCommit },
    { name: "Compliance Templates", icon: ShieldCheck },
    { name: "Import / Export", icon: Download },
    { name: "Settings", icon: Settings },
  ];

  return (
    <div className="min-h-screen bg-[#09090b] flex text-zinc-100 selection:bg-blue-600/30 selection:text-white font-sans overflow-x-hidden md:overflow-visible">
      
      {/* LEFT NAVIGATION BAR: Geometric minimal rail */}
      <aside className={`fixed h-full bg-[#09090b] border-r border-[#27272a] w-[240px] z-50 flex flex-col justify-between transition-transform duration-300 md:translate-x-0 ${
        mobileMenuOpen ? "translate-x-0" : "-translate-x-full"
      } md:relative md:flex shrink-0`}>
        
        {/* Brand Header */}
        <div className="p-6 border-b border-[#27272a] bg-[#09090b] flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="w-8 h-8 bg-blue-600 rounded flex items-center justify-center font-bold text-white shrink-0 shadow-lg">
              <Shield className="w-5 h-5 pointer-events-none" />
            </div>
            <div>
              <span className="text-[10px] font-semibold font-mono text-[#71717a] uppercase tracking-widest block leading-none">SENTINEL</span>
              <span className="text-xs font-bold font-display text-white tracking-tight mt-1.5 inline-block">AI DLP GOVERNANCE</span>
            </div>
          </div>
          <button 
            type="button"
            onClick={() => setMobileMenuOpen(false)} 
            className="md:hidden text-zinc-400 hover:text-white"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Sidebar Vertical Tabs Selection */}
        <nav className="flex-1 px-4 py-6 space-y-1 overflow-y-auto">
          <span className="px-3 text-[10px] font-bold font-mono text-[#71717a] uppercase tracking-widest block mb-3">Governance</span>
          {tabsList.map((tab, idx) => {
            const Icon = tab.icon;
            const isSelected = activeTab === tab.name;

            // Extra organizational labels like the Design HTML structure
            const showAISectionLabel = tab.name === "Visual Policy Builder";
            const showComplianceLabel = tab.name === "Version History";

            return (
              <React.Fragment key={tab.name}>
                {showAISectionLabel && (
                  <div className="text-[10px] font-semibold text-[#71717a] uppercase tracking-wider mt-6 mb-2 px-3">AI Engineering</div>
                )}
                {showComplianceLabel && (
                  <div className="text-[10px] font-semibold text-[#71717a] uppercase tracking-wider mt-6 mb-2 px-3">Compliance</div>
                )}
                <button
                  onClick={() => {
                    handleNavigate(tab.name);
                    setMobileMenuOpen(false);
                  }}
                  className={`w-full text-left flex items-center justify-between px-3 py-2 text-xs md:text-sm font-medium rounded-md transition-colors duration-150 cursor-pointer ${
                    isSelected
                      ? "bg-[#18181b] text-white font-semibold"
                      : "text-[#71717a] hover:text-white hover:bg-[#18181b]/40"
                  }`}
                >
                  <div className="flex items-center gap-3">
                    <Icon className={`w-4 h-4 shrink-0 ${isSelected ? 'text-blue-500' : 'text-[#71717a]'}`} />
                    <span className="truncate">{tab.name}</span>
                  </div>
                  {/* Visual counts indicator */}
                  {tab.name === "Policy Management" && policies.length > 0 && (
                    <span className="text-[10px] bg-[#18181b] border border-[#27272a] text-[#71717a] px-1.5 py-0.5 rounded font-mono font-bold">
                      {policies.length}
                    </span>
                  )}
                  {tab.name === "Visual Policy Builder" && selectedPolicy && (
                    <span className="ml-auto bg-blue-900/30 text-blue-400 text-[10px] px-1.5 py-0.5 rounded border border-blue-500/20 font-bold scale-90">
                      Active
                    </span>
                  )}
                </button>
              </React.Fragment>
            );
          })}
        </nav>

        {/* Brand identity badge at footer */}
        <div className="p-4 border-t border-[#27272a] bg-[#09090b]">
          <div className="flex items-center gap-3 p-2 bg-[#18181b] rounded-lg">
            <div className="w-8 h-8 rounded-full bg-gradient-to-tr from-purple-500 to-blue-500 shrink-0"></div>
            <div className="flex flex-col overflow-hidden min-w-0 flex-1">
              <span className="text-[12px] font-medium text-white truncate">{user.fullName}</span>
              <span className="text-[10px] text-[#71717a] truncate font-mono">{user.roles.join(", ") || "No role"}</span>
            </div>
            <button
              onClick={() => void logout()}
              title="Sign out"
              className="text-[#71717a] hover:text-white shrink-0 cursor-pointer p-1"
            >
              <LogOut className="w-4 h-4" />
            </button>
          </div>
        </div>

      </aside>

      {/* Primary Shell Container */}
      <div className="flex-1 flex flex-col min-w-0">
        
        {/* TOP HEADER STATUS PANEL */}
        <header className="bg-[#09090b] border-b border-[#27272a] min-h-16 h-auto py-2 px-6 flex flex-wrap items-center justify-between gap-4 z-40 shrink-0">
          {/* Left: Mobile Toggle button & Breadcrumbs */}
          <div className="flex items-center gap-3">
            <button
              onClick={() => setMobileMenuOpen(true)}
              className="md:hidden text-[#71717a] hover:text-white border border-[#27272a] p-1.5 rounded transition cursor-pointer"
            >
              <Menu className="w-5 h-5" />
            </button>
            
            {/* Context breadcrumb info */}
            <div className="hidden sm:flex items-center gap-2 text-xs font-mono text-[#71717a]">
              <span>Policies</span>
              <ChevronDown className="w-3 h-3 rotate-270 opacity-65" />
              <span className="text-white bg-[#18181b] px-2 py-0.5 rounded border border-[#27272a]">
                {activeTab}
              </span>
            </div>
          </div>

          {/* Center: Global Active Policy HUD Panel (Shows on all pages) */}
          {selectedPolicy ? (
            <div className="relative" ref={switcherRef}>
              <button 
                onClick={() => setIsSwitcherOpen(!isSwitcherOpen)}
                className="flex items-center gap-3 bg-[#111114] hover:bg-[#16161a] border border-[#27272a] hover:border-zinc-700 px-4 py-2 rounded-lg text-xs transition duration-150 shadow-inner max-w-full md:max-w-xl cursor-pointer"
                title="Click to switch active Policy"
              >
                <div className="flex items-center justify-center w-8 h-8 rounded bg-blue-950/45 border border-blue-900/30 text-blue-400 shrink-0">
                  <ShieldCheck className="w-4 h-4 pointer-events-none" />
                </div>
                <div className="flex flex-col text-left leading-normal min-w-0">
                  <div className="flex items-center gap-2.5 flex-wrap">
                    <span className="text-[10px] font-mono font-bold text-zinc-500">Current DLP:</span>
                    <span className="font-mono font-bold text-blue-400 bg-blue-950/20 border border-blue-900/40 px-1.5 py-0.2 rounded text-[10px]">
                      {selectedPolicy.id}
                    </span>
                    <span className="text-zinc-500 font-mono text-[10px] font-semibold">
                      {selectedPolicy.version || "1.0"}
                    </span>
                    <div className="flex items-center gap-1.5">
                      <span className={`text-[9px] px-1.5 py-0.1 border rounded-full font-mono font-bold ${getStatusBadge(selectedPolicy.status)}`}>
                        {selectedPolicy.status}
                      </span>
                      <span className={`text-[9px] px-1.5 py-0.1 border rounded-full font-mono font-bold ${getSeverityBadge(getPolicySeverity(selectedPolicy))}`}>
                        {getPolicySeverity(selectedPolicy)}
                      </span>
                    </div>
                  </div>
                  <div className="flex items-center gap-1.5 mt-0.5 min-w-0">
                    <span className="text-zinc-200 font-bold font-sans text-xs truncate max-w-[160px] sm:max-w-[260px] md:max-w-[320px]">
                      {selectedPolicy.name}
                    </span>
                    <ChevronDown className={`w-3.5 h-3.5 text-zinc-500 transition-transform duration-200 ${isSwitcherOpen ? 'rotate-180 text-blue-400' : ''}`} />
                  </div>
                </div>
              </button>

              <AnimatePresence>
                {isSwitcherOpen && (
                  <motion.div
                    initial={{ opacity: 0, y: 10, scale: 0.95 }}
                    animate={{ opacity: 1, y: 0, scale: 1 }}
                    exit={{ opacity: 0, y: 10, scale: 0.95 }}
                    transition={{ duration: 0.15 }}
                    className="absolute left-1/2 -translate-x-1/2 md:left-0 md:translate-x-0 w-[460px] max-w-[calc(100vw-2rem)] bg-[#0c0c0e] border border-[#27272a] shadow-2xl rounded-xl p-4 z-50 mt-2 flex flex-col gap-3 font-sans shadow-blue-950/10"
                  >
                    {/* Header title */}
                    <div className="flex items-center justify-between border-b border-[#222225] pb-2">
                      <span className="text-xs font-semibold text-zinc-300 uppercase tracking-wider font-mono">DLP Policy Repository</span>
                      <span className="text-[10px] text-zinc-500 font-mono">{policies.length} loaded</span>
                    </div>

                    {/* Search Field */}
                    <div className="relative">
                      <Search className="w-3.5 h-3.5 text-zinc-500 absolute left-3 top-3" />
                      <input 
                        type="text"
                        placeholder="Filter by ID, name, industry or framework..."
                        value={switcherSearch}
                        onChange={(e) => setSwitcherSearch(e.target.value)}
                        className="w-full bg-[#141417] border border-[#27272a] focus:border-blue-500 rounded-lg py-2 pl-9 pr-8 text-xs text-white focus:outline-none placeholder-zinc-500"
                      />
                      {switcherSearch && (
                        <button 
                          onClick={() => setSwitcherSearch("")} 
                          className="absolute right-3 top-2.5 text-zinc-500 hover:text-white"
                        >
                          <X className="w-3.5 h-3.5" />
                        </button>
                      )}
                    </div>

                    {/* Status filtering pills */}
                    <div className="flex items-center justify-between gap-1 border-b border-[#1c1c1f] pb-2 text-[10px] text-zinc-400">
                      <div className="flex items-center gap-1.5">
                        <Filter className="w-3 h-3 text-zinc-500" />
                        <span className="font-mono text-zinc-500 uppercase tracking-wider text-[9px] font-bold">Status Filter:</span>
                      </div>
                      <div className="flex items-center gap-1">
                        {["All", "Active", "Draft", "Disabled"].map((st) => (
                          <button
                            key={st}
                            onClick={() => setSwitcherStatusFilter(st)}
                            className={`px-2 py-0.5 rounded font-mono text-[9px] uppercase font-bold transition cursor-pointer ${
                              switcherStatusFilter === st 
                                ? "bg-blue-600/20 text-blue-400 border border-blue-500/35"
                                : "border border-transparent hover:bg-zinc-850 hover:text-zinc-200 text-zinc-500"
                            }`}
                          >
                            {st}
                          </button>
                        ))}
                      </div>
                    </div>

                    {/* Scrollable List */}
                    <div className="max-h-[290px] overflow-y-auto space-y-1.5 pr-1 select-none">
                      {(() => {
                        const filtered = policies.filter(p => {
                          const matchesSearch = p.name.toLowerCase().includes(switcherSearch.toLowerCase()) || 
                                                p.id.toLowerCase().includes(switcherSearch.toLowerCase()) || 
                                                p.industry.toLowerCase().includes(switcherSearch.toLowerCase()) ||
                                                p.frameworks.some(fw => fw.toLowerCase().includes(switcherSearch.toLowerCase()));
                          
                          const matchesStatus = switcherStatusFilter === "All" || p.status === switcherStatusFilter;
                          return matchesSearch && matchesStatus;
                        });

                        if (filtered.length === 0) {
                          return (
                            <div className="p-6 text-center text-zinc-500 text-xs font-mono">
                              No matching policies found
                            </div>
                          );
                        }

                        return filtered.map((p) => {
                          const isSelected = p.id === selectedPolicy.id;
                          const severity = getPolicySeverity(p);
                          return (
                            <button
                              key={p.id}
                              onClick={() => handleSwitchActivePolicy(p)}
                              className={`w-full text-left p-2.5 rounded-lg border transition duration-150 flex flex-col gap-1.5 cursor-pointer ${
                                isSelected 
                                  ? "bg-[#141c2c] border-blue-500/50 hover:bg-[#18233a]" 
                                  : "bg-[#101012] border-[#222225] hover:border-zinc-700 hover:bg-[#141416]"
                              }`}
                            >
                              <div className="flex items-center justify-between w-full">
                                <div className="flex items-center gap-1.5">
                                  <span className="font-mono font-bold text-blue-400 text-[9px] bg-blue-950/20 border border-blue-900/30 px-1.5 py-0.2 rounded font-mono">
                                    {p.id}
                                  </span>
                                  <span className="text-zinc-500 font-mono text-[9px]">
                                    {p.version}
                                  </span>
                                </div>
                                <div className="flex items-center gap-1">
                                  <span className={`text-[8px] px-1.5 py-0.1 rounded-full font-mono font-bold border ${getStatusBadge(p.status)}`}>
                                    {p.status}
                                  </span>
                                  <span className={`text-[8px] px-1.5 py-0.1 rounded-full font-mono font-bold border ${getSeverityBadge(severity)}`}>
                                    {severity}
                                  </span>
                                </div>
                              </div>
                              
                              <div className="flex items-start justify-between gap-1">
                                <span className={`text-xs font-bold truncate ${isSelected ? 'text-white' : 'text-zinc-200'}`}>
                                  {p.name}
                                </span>
                                {isSelected && (
                                  <Check className="w-3.5 h-3.5 text-blue-400 shrink-0" />
                                )}
                              </div>
                              
                              <div className="flex items-center justify-between font-mono text-[9px] text-zinc-500 border-t border-[#1a1a1c] pt-1">
                                <span>{p.industry}</span>
                                <span className="flex items-center gap-0.5">
                                  <Clock className="w-3 h-3 text-zinc-600 font-bold" />
                                  Updated {new Date(p.updatedAt).toLocaleDateString()}
                                </span>
                              </div>
                            </button>
                          );
                        });
                      })()}
                    </div>
                  </motion.div>
                )}
              </AnimatePresence>
            </div>
          ) : (
            <div className="flex items-center gap-2 text-zinc-500 text-xs bg-[#18181b]/35 border border-[#27272a] px-3.5 py-1.5 rounded-lg">
              <span className="w-1.5 h-1.5 rounded-full bg-amber-500 animate-pulse" />
              <span className="font-medium">No Active Policy Loaded</span>
            </div>
          )}

          {/* Right: real authenticated user's RBAC role(s) - read-only,
              this used to be a "switch role for demo" dropdown, but that
              has no backend meaning: your role comes from who you logged
              in as, not a client-side toggle. */}
          <div className="flex items-center gap-3 ml-auto md:ml-0">
            <div className="flex items-center bg-[#18181b] border border-[#27272a] rounded px-3 py-1">
              <Users className="w-3.5 h-3.5 text-blue-500 mr-2 shrink-0 pointer-events-none" />
              <label className="text-[10px] font-mono text-[#71717a] mr-2 uppercase tracking-wider hidden lg:inline">Role:</label>
              <span className="text-xs text-white font-semibold">{user.roles[0] ?? "No role"}</span>
            </div>

            {/* Simulated Live User badge */}
            <div className="hidden lg:flex items-center gap-2 text-xs bg-[#18181b]/40 px-3 py-1 rounded border border-[#27272a]">
              <span className="w-2 h-2 rounded-full bg-green-500 animate-pulse"></span>
              <span className="font-semibold text-zinc-300 font-mono">LIVE_SEC</span>
            </div>
          </div>
        </header>

        {/* CENTRAL SCREEN WORKSPACE WITH ANIMATED PAGE TRANSITIONS */}
        <main className="flex-1 p-6 md:p-8 max-w-[1500px] w-full mx-auto md:overflow-visible">
          <AnimatePresence mode="wait">
            <motion.div
              key={activeTab}
              initial={{ opacity: 0, y: 8 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -8 }}
              transition={{ duration: 0.15, ease: "easeOut" }}
              className="h-full"
            >
              {activeTab === "Executive Dashboard" && (
                <ExecutiveDashboard 
                  policies={policies} 
                  onNavigate={handleNavigate} 
                />
              )}

              {activeTab === "Policy Management" && (
                <PolicyManagement
                  policies={policies}
                  onSelectPolicy={handleSelectPolicy}
                  onNavigate={handleNavigate}
                  onDeletePolicy={handleDeletePolicy}
                  onChangeStatus={handleChangeStatus}
                  activePolicy={selectedPolicy}
                />
              )}

              {activeTab === "AI Policy Generator" && (
                <AIPolicyGenerator
                  onPolicyGenerated={handleSelectPolicy}
                  onNavigate={handleNavigate}
                />
              )}

              {activeTab === "Visual Policy Builder" && (
                <VisualPolicyBuilder
                  policy={selectedPolicy}
                  onUpdatePolicy={handleUpdatePolicy}
                  onNavigate={handleNavigate}
                />
              )}

              {activeTab === "AI Review Center" && (
                <AIReviewCenter
                  policy={selectedPolicy}
                  onUpdatePolicy={handleUpdatePolicy}
                  onNavigate={handleNavigate}
                />
              )}

              {activeTab === "Version History" && (
                <VersionHistory 
                  policy={selectedPolicy} 
                />
              )}

              {activeTab === "Compliance Templates" && (
                <ComplianceTemplates
                  onLoadTemplate={handleLoadTemplate}
                  onNavigate={handleNavigate}
                />
              )}

              {activeTab === "Import / Export" && (
                <ImportExport 
                  policy={selectedPolicy} 
                />
              )}

              {activeTab === "Settings" && (
                <SettingsView
                  maskingRules={maskingRules}
                  onToggleMaskingRule={handleToggleMaskingRule}
                  onToggleTokenVault={handleToggleTokenVault}
                />
              )}
            </motion.div>
          </AnimatePresence>
        </main>

      </div>

      {/* Toast Notification HUD */}
      <AnimatePresence>
        {toastMessage && (
          <motion.div
            initial={{ opacity: 0, y: 50, scale: 0.9 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            exit={{ opacity: 0, y: 20, scale: 0.9 }}
            transition={{ type: "spring", stiffness: 300, damping: 25 }}
            className="fixed bottom-6 right-6 bg-[#0c0c0e] border border-blue-500/40 text-white rounded-lg p-3.5 flex items-center gap-3 shadow-[0_0_20px_rgba(59,130,246,0.15)] z-50 max-w-sm font-sans"
          >
            <div className="w-6 h-6 rounded bg-blue-950/50 border border-blue-500/35 flex items-center justify-center text-blue-400 shrink-0">
              <ShieldCheck className="w-4 h-4" />
            </div>
            <div className="flex flex-col gap-0.5 min-w-0">
              <span className="text-[10px] font-mono tracking-wider text-blue-400 font-bold uppercase">System Update</span>
              <span className="text-xs text-zinc-100 font-medium font-sans leading-snug break-words font-sans">
                {toastMessage}
              </span>
            </div>
            <button 
              onClick={() => setToastMessage(null)}
              className="text-zinc-500 hover:text-white ml-2 cursor-pointer shrink-0"
            >
              <X className="w-3.5 h-3.5" />
            </button>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}
