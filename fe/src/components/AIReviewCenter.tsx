import React, { useState } from "react";
import { 
  ShieldAlert, RefreshCw, Cpu, CheckCircle, 
  XOctagon, AlertCircle, FileText, ArrowRight, CornerDownRight 
} from "lucide-react";
import { Policy, AIReviewFinding } from "../types";

interface AIReviewCenterProps {
  policy: Policy | null;
  onUpdatePolicy: (updated: Policy) => void;
  onNavigate: (tab: string) => void;
}

export default function AIReviewCenter({
  policy,
  onUpdatePolicy,
  onNavigate
}: AIReviewCenterProps) {
  const [loading, setLoading] = useState(false);
  const [findings, setFindings] = useState<AIReviewFinding[]>([]);
  const [targetRisk, setTargetRisk] = useState<number>(0);
  const [hasReviewed, setHasReviewed] = useState(false);

  const currentPolicy = policy;

  React.useEffect(() => {
    if (policy && policy.findings && policy.findings.length > 0) {
      setFindings(policy.findings);
      setHasReviewed(true);
      const activeCount = policy.findings.filter(f => !f.applied).length;
      const calculatedTarget = Math.max(15, policy.riskScore - activeCount * 12);
      setTargetRisk(calculatedTarget);
    } else {
      setFindings([]);
      setHasReviewed(false);
      setTargetRisk(0);
    }
  }, [policy?.id]);

  const handleRunAudit = async () => {
    if (!currentPolicy) return;

    setLoading(true);
    setHasReviewed(false);

    try {
      const response = await fetch("/api/policy/review", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ policy: currentPolicy })
      });
      const data = await response.json();

      const newFindings = data.findings || [];
      setFindings(newFindings);
      setTargetRisk(data.newRiskScore || 20);
      setHasReviewed(true);
      setLoading(false);

      // Save these findings dynamically on the database model
      onUpdatePolicy({
        ...currentPolicy,
        findings: newFindings,
        updatedAt: new Date().toISOString()
      });
    } catch (err) {
      console.error("AI Audit invocation error:", err);
      setLoading(false);
    }
  };

  const handleApplyFix = (findingId: string) => {
    if (!currentPolicy || !findings) return;

    // Resolve the finding
    const updatedFindings = findings.map(f => {
      if (f.id === findingId) {
        return { ...f, applied: true };
      }
      return f;
    });
    setFindings(updatedFindings);

    // Apply exact modifications based on the finding to demonstrate Steps 5 & 6!
    let updatedNodes = [...currentPolicy.nodes];
    let updatedConnections = [...currentPolicy.connections];
    let scoreDrop = Math.max(10, Math.floor((currentPolicy.riskScore - targetRisk) / 2));

    if (findingId === "RVW-001") {
      // Missing Tokenization prior to Quarantine Storage: Inject masking properties
      updatedNodes = currentPolicy.nodes.map(n => {
        if (n.type === "action") {
          return {
            ...n,
            name: "Enforce Masking & Secure Quarantine",
            description: "Tokenizes Citizen CCCD indexes via Secure Vault microservices prior to placing transmission inside Mail-Spool quarantine storage",
            properties: {
              ...n.properties,
              actionType: "Quarantine",
              maskPattern: "CCCD_MASK_SHA256"
            }
          };
        }
        return n;
      });
    } else if (findingId === "RVW-002") {
      // USB Leak Channel Blindspot: Inject USB Trigger node and connect to the policy logic operator
      const usbNodeId = `trig-usb-${Date.now()}`;
      const newTriggerNode = {
        id: usbNodeId,
        type: "trigger" as const,
        name: "Peripheral USB Outbound Channel",
        description: "Monitors outgoing files going to raw removable mass storage devices on active employee laptop endpoints",
        position: { x: 50, y: 290 },
        properties: { channel: "Removable USB Storage" }
      };

      updatedNodes.push(newTriggerNode);

      // Connect USB to the existing AND matching operator node (likely final-op or logic-op if present)
      const opNode = currentPolicy.nodes.find(n => n.type === "operator");
      if (opNode) {
        updatedConnections.push({ fromId: usbNodeId, toId: opNode.id });
      }
    } else if (findingId === "RVW-003" || findingId === "RVW-004") {
      // Over-blocking warning: Optimize regex match rules for Vietnam Citizen IDs
      updatedNodes = currentPolicy.nodes.map(n => {
        if (n.properties?.sensitiveType === "Vietnamese CCCD") {
          return {
            ...n,
            name: "Optimized VN CCCD Cheksum Validator",
            description: "Applies Regex sequence checks combined with exact Modulo-9 citizen database checksum array comparisons to eliminate false positives in internal telemetry streams"
          };
        }
        return n;
      });
    }

    const calculatedRiskScore = Math.max(18, currentPolicy.riskScore - scoreDrop);

    onUpdatePolicy({
      ...currentPolicy,
      nodes: updatedNodes,
      connections: updatedConnections,
      riskScore: calculatedRiskScore,
      findings: updatedFindings,
      updatedAt: new Date().toISOString()
    });
  };

  const handleIgnoreFix = (findingId: string) => {
    if (!currentPolicy) return;
    const updatedFindings = findings.map(f => {
      if (f.id === findingId) {
        return { ...f, ignored: true };
      }
      return f;
    });
    setFindings(updatedFindings);
    onUpdatePolicy({
      ...currentPolicy,
      findings: updatedFindings,
      updatedAt: new Date().toISOString()
    });
  };

  return (
    <div className="space-y-6">
      {/* Title Header */}
      <div className="border-b border-[#27272a] pb-5 flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold font-display tracking-tight text-white flex items-center gap-2">
            <Cpu className="w-6 h-6 text-purple-500" /> AI Compliance & Risk Review Center
          </h1>
          <p className="text-sm text-zinc-400 mt-1">
            Audit policies against PDPL Decree 13/2023, PCI-DSS v4.0, or MAS guidelines. Use generative reasoning to verify blindspots.
          </p>
        </div>

        {currentPolicy && !loading && (
          <button
            onClick={handleRunAudit}
            className="bg-purple-600 hover:bg-purple-500 text-white font-semibold text-xs md:text-sm px-4 py-2 rounded transition flex items-center gap-1.5 self-start cursor-pointer shadow-md"
          >
            <RefreshCw className="w-4 h-4 text-white pointer-events-none" /> Invoke AI Policy Audit (Step 5)
          </button>
        )}
      </div>

      {!currentPolicy ? (
        <div className="bg-[#18181b] border border-[#27272a] p-8 text-center text-zinc-500 space-y-2 rounded-lg">
          <p className="text-base font-semibold text-zinc-300">No active policy under compilation</p>
          <p className="text-xs">Synthesize a custom configuration inside the AI Generator or select a policy inside Dashboard grid.</p>
        </div>
      ) : loading ? (
        /* Neuronic Audit Scanning screen loading state */
        <div className="bg-[#18181b] border border-[#27272a] rounded-lg p-10 flex flex-col items-center justify-center space-y-6">
          <div className="relative">
            <div className="w-16 h-16 rounded-full border-2 border-t-purple-500 border-r-transparent border-l-transparent border-b-purple-500/20 animate-spin"></div>
            <ShieldAlert className="w-6 h-6 text-purple-500 absolute left-5 top-5 pointer-events-none" />
          </div>

          <div className="text-center space-y-2">
            <h3 className="font-display font-medium text-white text-base">Conducting Cyber Auditing Rules</h3>
            <p className="text-xs text-zinc-400 max-w-sm">
              Analyzing connection graphs, checking for data-masking compliance compliance gaps, and evaluating channel leak paths...
            </p>
          </div>
        </div>
      ) : !hasReviewed ? (
        /* Call To Action Audit Welcome Screen */
        <div className="bg-[#18181b] border border-[#27272a] rounded-lg p-10 flex flex-col items-center justify-center text-center space-y-5">
          <div className="p-4 bg-purple-950/15 border border-purple-800/35 text-purple-400 rounded-full shadow-inner">
            <Cpu className="w-8 h-8 pointer-events-none" />
          </div>
          <div className="space-y-11">
            <h3 className="font-semibold text-zinc-300 text-base">Continuous Integration AI Auditor</h3>
            <p className="text-xs text-zinc-450 max-w-md">
              Target policy: <strong className="text-zinc-200">{currentPolicy.name}</strong> currently carries an uninspected risk level of{' '}
              <strong className="text-red-400">{currentPolicy.riskScore}%</strong>. Submit for analysis now.
            </p>
          </div>
          <button
            onClick={handleRunAudit}
            className="bg-purple-600 hover:bg-purple-500 text-white font-semibold py-2 px-5 text-xs rounded transition flex items-center justify-center gap-1.5 cursor-pointer shadow-md"
          >
            Run Cognitive Diagnostics
          </button>
        </div>
      ) : (
        /* Primary Audit Findings Layout, complete and rich */
        <div className="grid grid-cols-1 xl:grid-cols-5 gap-6">
          
          {/* Left panel: Risk rating index metrics, occupies 2 columns */}
          <div className="xl:col-span-2 bg-[#18181b] border border-[#27272a] p-5 rounded-lg space-y-6 h-fit">
            <h3 className="text-sm font-semibold text-slate-300 uppercase tracking-widest font-mono">Governed Risk Profile Metrics</h3>
            
            {/* Risk Index circular visualization */}
            <div className="flex flex-col items-center space-y-4 py-4">
              <div className="relative flex items-center justify-center">
                <svg className="w-40 h-40">
                  <circle
                    cx="80"
                    cy="80"
                    r="70"
                    stroke="#27272a"
                    strokeWidth="10"
                    fill="none"
                  />
                  <circle
                    cx="80"
                    cy="80"
                    r="70"
                    stroke={currentPolicy.riskScore > 60 ? "#ef4444" : currentPolicy.riskScore > 30 ? "#f59e0b" : "#10b981"}
                    strokeWidth="10"
                    fill="none"
                    strokeDasharray={`${2 * Math.PI * 70}`}
                    strokeDashoffset={`${2 * Math.PI * 70 * (1 - currentPolicy.riskScore / 100)}`}
                    transform="rotate(-90 80 80)"
                    strokeLinecap="round"
                    className="transition-all duration-700 ease-out"
                  />
                </svg>
                <div className="absolute text-center">
                  <p className="text-4xl font-extrabold font-display text-white">{currentPolicy.riskScore}%</p>
                  <p className="text-[10px] font-mono text-zinc-500 uppercase tracking-wider mt-0.5">Risk Exposure Index</p>
                </div>
              </div>

              <div className="space-y-1 text-center">
                <p className="text-xs text-zinc-400">
                  Target policy currently evaluated as:{' '}
                  <strong className={currentPolicy.riskScore > 60 ? "text-red-400" : currentPolicy.riskScore > 30 ? "text-amber-400" : "text-emerald-400"}>
                    {currentPolicy.riskScore > 60 ? "HIGH SECURITY RISK" : currentPolicy.riskScore > 30 ? "MODERATE EXPOSURE" : "SECURED COMPLIANT"}
                  </strong>
                </p>
                {currentPolicy.riskScore > targetRisk && (
                  <p className="text-[11px] text-purple-400 font-medium">
                    Applying all suggested security nodes drops index to <strong className="text-emerald-400 font-bold">{targetRisk}%</strong>
                  </p>
                )}
              </div>
            </div>

            {/* Framework coverage checkmarks list */}
            <div className="border-t border-[#27272a] pt-4 space-y-3 font-mono text-xs">
              <span className="text-[10px] font-bold text-zinc-500 uppercase">Coverage Diagnostics Status</span>
              
              <div className="space-y-2">
                <div className="flex items-center justify-between">
                  <span className="text-zinc-300">Vietnamese CCCD Vault Isolation (PDPL Art. 11)</span>
                  {findings.some(f => f.id === "RVW-001" && !f.applied) ? (
                    <span className="text-red-400 flex items-center gap-1"><XOctagon className="w-3.5 h-3.5 shrink-0" /> FAILED</span>
                  ) : (
                    <span className="text-emerald-400 flex items-center gap-1"><CheckCircle className="w-3.5 h-3.5 text-emerald-400 shrink-0" /> PASSED</span>
                  )}
                </div>

                <div className="flex items-center justify-between">
                  <span className="text-zinc-300">Alternative Channel Escape Vectors (USB Peripheral Leak)</span>
                  {findings.some(f => f.id === "RVW-002" && !f.applied) ? (
                    <span className="text-red-400 flex items-center gap-1"><XOctagon className="w-3.5 h-3.5 shrink-0" /> FAILED</span>
                  ) : (
                    <span className="text-emerald-400 flex items-center gap-1"><CheckCircle className="w-3.5 h-3.5 text-emerald-400 shrink-0" /> PASSED</span>
                  )}
                </div>

                <div className="flex items-center justify-between">
                  <span className="text-zinc-300">Over-blocking Regex Validation Tolerances</span>
                  {findings.some(f => (f.id === "RVW-003" || f.id === "RVW-004") && !f.applied) ? (
                    <span className="text-amber-500 flex items-center gap-1"><AlertCircle className="w-3.5 h-3.5 text-amber-500 shrink-0" /> RECOMMENDED</span>
                  ) : (
                    <span className="text-emerald-400 flex items-center gap-1"><CheckCircle className="w-3.5 h-3.5 text-emerald-400 shrink-0" /> PASSED</span>
                  )}
                </div>
              </div>
            </div>
            
            {/* Proceed to export trigger button (Step 7 in journey!) */}
            <div className="border-t border-[#27272a] pt-4">
              <button
                onClick={() => onNavigate("Import / Export")}
                className="w-full bg-blue-900/10 hover:bg-blue-900/20 border border-blue-900/40 hover:border-blue-500 text-blue-400 font-semibold py-2.5 rounded text-xs transition duration-150 cursor-pointer"
              >
                Proceed to Forcepoint Export (Step 7)
              </button>
            </div>
          </div>

          {/* Right panel: Findings & Code Diff block, occupies 3 columns */}
          <div className="xl:col-span-3 space-y-4">
            <h3 className="text-sm font-semibold text-slate-300 uppercase tracking-widest font-mono">DLP Policy Risk Report Findings</h3>

            {findings.map((finding) => (
              <div 
                key={finding.id}
                className={`bg-[#18181b] border rounded-lg p-5 space-y-4 transition ${
                  finding.applied 
                    ? "border-emerald-800 opacity-65" 
                    : finding.ignored 
                    ? "border-zinc-800 opacity-40"
                    : finding.severity === "Critical" || finding.severity === "High"
                    ? "border-red-900/30 hover:border-red-500/50"
                    : "border-amber-900/30 hover:border-amber-500/50"
                }`}
              >
                {/* Findings Header */}
                <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2.5">
                  <div className="flex items-center gap-2">
                    <span className={`text-[10px] font-mono font-bold px-2 py-0.5 rounded ${
                      finding.severity === "Critical" || finding.severity === "High"
                        ? "bg-red-950/20 text-red-400 border border-red-900/40"
                        : "bg-amber-950/20 text-amber-550 border border-amber-900/40"
                    }`}>
                      {finding.severity} Severity
                    </span>
                    <span className="text-xs font-mono text-zinc-400 bg-[#09090b] border border-[#27272a] px-2 py-0.5 rounded scale-95 font-medium">
                      Category: {finding.category}
                    </span>
                  </div>

                  <span className="text-xs font-mono text-zinc-500">{finding.id}</span>
                </div>

                {/* Description details */}
                <div className="space-y-1">
                  <h4 className="text-white font-semibold text-sm tracking-tight">{finding.title}</h4>
                  <p className="text-zinc-400 text-xs md:text-sm leading-relaxed">{finding.description}</p>
                </div>

                {/* VISUAL DIFF Panel requirement */}
                <div className="bg-[#09090b] border border-[#27272a] rounded overflow-hidden">
                  <div className="bg-[#18181b] px-3 py-1.5 border-b border-[#27272a] flex items-center justify-between font-mono text-[9px] text-zinc-500">
                    <span>VISUAL SCHEMATIC DIFFERENTIAL COMPARISON</span>
                    <span>JSON Code Diff preview</span>
                  </div>

                  <div className="grid grid-cols-1 md:grid-cols-2 text-[10px] font-mono divide-y md:divide-y-0 md:divide-x divide-[#27272a]">
                    {/* Original state view */}
                    <div className="p-3 space-y-1.5">
                      <span className="text-[9px] text-red-400 font-bold tracking-wider">- ORIGINAL DRAFT</span>
                      <pre className="text-zinc-650 line-through">
                        {finding.id === "RVW-001" && (
                          `"actionType": "Quarantine",\n"maskPattern": null\n// Risk of cleartext mail leakage`
                        )}
                        {finding.id === "RVW-002" && (
                          `"nodes": [\n  {"id": "trig-1", "channel": "Email"}\n]\n// Peripheral ports blindspot`
                        )}
                        {finding.id === "RVW-003" || finding.id === "RVW-004" && (
                          `"name": "Verify VN CCCD",\n"description": "Checks 12-digit numbers"\n// Strict blocking risk`
                        )}
                      </pre>
                    </div>

                    {/* Remodelled state suggestion */}
                    <div className="p-3 space-y-1.5">
                      <span className="text-[9px] text-emerald-400 font-bold tracking-wider">+ PROPOSED RECOMMENDATION</span>
                      <pre className="text-emerald-400 bg-emerald-990/10 p-1.5 rounded border border-emerald-900/20">
                        {finding.id === "RVW-001" && (
                          `"actionType": "Quarantine",\n"maskPattern": "CCCD_MASK_SHA256"\n// Tokenizes Citizen ID before spool`
                        )}
                        {finding.id === "RVW-002" && (
                          `"nodes": [\n  {"id": "trig-1", "channel": "Email"},\n  {"id": "trig-usb", "channel": "USB"}\n]`
                        )}
                        {finding.id === "RVW-003" || finding.id === "RVW-004" && (
                          `"name": "Optimized Checked VN CCCD",\n"description": "Checksum matches digits"`
                        )}
                      </pre>
                    </div>
                  </div>
                </div>

                {/* Suggestions text & Selective Apply buttons (Step 6 of Journey!) */}
                <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 bg-[#09090b] p-3 rounded border border-[#27272a]">
                  <div className="flex items-start gap-1.5 text-xs text-zinc-350">
                    <CornerDownRight className="w-3.5 h-3.5 text-purple-400 mt-0.5 shrink-0" />
                    <div>
                      <strong className="text-purple-400">Security Suggestion:</strong> {finding.suggestedFix}
                    </div>
                  </div>

                  <div className="flex items-center gap-2 self-end sm:self-center">
                    {finding.applied ? (
                      <span className="text-xs font-semibold text-emerald-400 flex items-center gap-1 bg-emerald-950/20 border border-emerald-800/30 px-2.5 py-1.5 rounded">
                        <CheckCircle className="w-4 h-4 text-emerald-400" /> Applied
                      </span>
                    ) : finding.ignored ? (
                      <span className="text-xs text-zinc-500 italic px-2 py-1">Ignored</span>
                    ) : (
                      <>
                        <button
                          type="button"
                          onClick={() => handleIgnoreFix(finding.id)}
                          className="text-xs text-zinc-500 hover:text-white px-2 py-1 transition cursor-pointer font-medium"
                        >
                          Ignore
                        </button>
                        <button
                          type="button"
                          onClick={() => handleApplyFix(finding.id)}
                          className="bg-purple-600 hover:bg-purple-500 text-white text-xs font-semibold px-3 py-1.5 rounded transition cursor-pointer shadow-sm"
                        >
                          Apply Fix
                        </button>
                      </>
                    )}
                  </div>
                </div>

              </div>
            ))}
          </div>

        </div>
      )}
    </div>
  );
}
