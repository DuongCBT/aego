import React, { useState } from "react";
import { 
  Download, FileDown, Code, Copy, AlertCircle, FileCode, 
  CheckCircle2, FileText, Table, Archive, Check, FileSpreadsheet,
  Globe, Shield, ChevronRight, Info, AlertTriangle, ShieldCheck, Printer, FileText as PdfIcon
} from "lucide-react";
import { Policy } from "../types";
import JSZip from "jszip";

interface ImportExportProps {
  policy: Policy | null;
}

export default function ImportExport({ policy }: ImportExportProps) {
  const [activeExportTab, setActiveExportTab] = useState<'xml' | 'json' | 'excel' | 'pdf' | 'zip'>('xml');
  const [zipSelectedFile, setZipSelectedFile] = useState<'xml' | 'json' | 'csv' | 'guide'>('xml');
  const [copySuccess, setCopySuccess] = useState<string | null>(null);

  const currentPolicy = policy;

  const triggerCopyNotification = (key: string) => {
    setCopySuccess(key);
    setTimeout(() => setCopySuccess(null), 2000);
  };

  // Generate dynamic, live Forcepoint XML compliant schema representation
  const getForcepointXML = (p: Policy): string => {
    const triggerChannel = p.nodes.find(n => n.type === 'trigger')?.properties.channel || "ANY";
    const actionNode = p.nodes.find(n => n.type === 'action');
    const actionEnforced = actionNode?.properties.actionType || "Block";
    const ruleSeverity = actionNode?.properties.severity || "High";

    return `<?xml version="1.0" encoding="UTF-8"?>
<ForcepointDLPConfig version="8.9.1" exported="${new Date().toISOString()}">
  <!-- Generated dynamically by Sentinel Compliance Engine -->
  <Policy id="${p.id}" name="${p.name.replace(/&/g, '&amp;')}" status="${p.status === 'Active' ? 'Enabled' : 'Disabled'}">
    <Description>${p.description.replace(/&/g, '&amp;')}</Description>
    <Rules>
      <Rule id="RULE-${p.id.toUpperCase()}" name="Enforce ${p.name.replace(/&/g, '&amp;')}" severity="${ruleSeverity.toUpperCase()}">
        
        <!-- Intercept Channels -->
        <Channels>
          <Channel type="OUTBOUND_INTEGRATION" label="${triggerChannel.replace(/&/g, '&amp;')}"/>
        </Channels>

        <!-- Condition Matchers mapping -->
        <Conditions logicalRelation="OR">
          ${p.nodes.filter(n => n.type === 'condition').map(n => `
          <Condition id="COND-${n.id.toUpperCase()}" label="${n.name.replace(/&/g, '&amp;')}">
            <Classifier type="DIGITAL_PATTERN_CLASSIFIER" value="${n.properties.sensitiveType || 'Sensitive Regex Patterns'}"/>
            <Threshold count="${n.properties.matchThreshold || 1}"/>
          </Condition>`).join("")}
        </Conditions>

        <!-- Forcepoint Action enforcement block -->
        <Actions>
          <Action type="${actionEnforced.toUpperCase()}" logIncident="true" notifyAdmin="true">
            <NotificationRecipient email="dlp-audit@enterprise-bank.vn" />
            ${p.nodes.some(n => n.properties.actionType === 'Mask') ? `
            <Masking regex="${p.nodes.find(n => n.properties.actionType === 'Mask')?.properties.maskPattern || 'SHA256'}"/>` : ""}
          </Action>
        </Actions>
      </Rule>
    </Rules>
  </Policy>
</ForcepointDLPConfig>`;
  };

  // Generate dynamic dynamic Excel CSV format representation
  const getExcelCSV = (p: Policy): string => {
    let csv = "Element ID,Node Type,Node Name,Target Channel / Classified Type,Threshold / Action Pattern,Severity,Position X,Position Y,Policy ID,Policy Name\r\n";
    p.nodes.forEach(n => {
      const type = n.type.toUpperCase();
      const name = n.name.replace(/"/g, '""');
      const target = (n.properties.sensitiveType || n.properties.channel || "").replace(/"/g, '""');
      const config = (n.properties.actionType || n.properties.maskPattern || n.properties.matchThreshold || "").toString().replace(/"/g, '""');
      const severity = (n.properties.severity || "").replace(/"/g, '""');
      csv += `"${n.id}","${type}","${name}","${target}","${config}","${severity}",${n.position.x},${n.position.y},"${p.id}","${p.name.replace(/"/g, '""')}"\r\n`;
    });
    return csv;
  };

  // Generate beautiful Integration README Markdown representation
  const getIntegrationGuide = (p: Policy): string => {
    const triggerChannel = p.nodes.find(n => n.type === 'trigger')?.properties.channel || "ANY";
    const actionNode = p.nodes.find(n => n.type === 'action');
    const actionEnforced = actionNode?.properties.actionType || "Block";
    const ruleSeverity = actionNode?.properties.severity || "High";
    
    return `# Forcepoint DLP Rule Integration Guide
### Policy Checklist: ${p.name} (${p.id})

This package was compiled automatically by Sentinel AI DLP Governance under industry baseline rules.

## Packaged Elements
1. **policy-config.xml**: Contains the compliant XML classifiers.
2. **manifest.json**: Describes audit histories, security framework tags and risk score indexes.
3. **compliance-audit.csv**: Lists absolute element variables and node locations.

## Security Controls Implemented
- Status: **${p.status}**
- Compliance Frameworks: **${p.frameworks.join(", ") || "Corporate Internal Standard"}**
- Industry Alignment: **${p.industry}**
- Assessed Risk Level: **${p.riskScore}/100**

## Installation Instructions inside Forcepoint DLP Triton Manager
1. Log into your **Forcepoint Security Manager** web console.
2. Navigate to **Data -> Policy Management -> Policies**.
3. Under the core actions sidebar, select **Import Policy Configuration File**.
4. Upload \`policy-config.xml\` as the rules descriptor.
5. Review matched assets. In this policy, the system is configured to target outbound data on **${triggerChannel}** channels.
6. The rules enforce automated **${actionEnforced}** with **${ruleSeverity}** hazard tags.
7. Click **Deploy / Distribute Policies** to broadcast this to your endpoint agents.
`;
  };

  // Generate dynamic, high-fidelity security dossier audit trail report (PDF string fallback)
  const getReportTextDossier = (p: Policy): string => {
    const triggerChannel = p.nodes.find(n => n.type === 'trigger')?.properties.channel || "ANY";
    const actionNode = p.nodes.find(n => n.type === 'action');
    const actionEnforced = actionNode?.properties.actionType || "BLOCK";
    const ruleSeverity = actionNode?.properties.severity || "HIGH";
    
    let nodesBlock = "";
    p.nodes.forEach((n, index) => {
      nodesBlock += `[Node ${index + 1}] ID: ${n.id}\n  Type: ${n.type.toUpperCase()}\n  Label: ${n.name}\n  Classifier Property: ${n.properties.sensitiveType || n.properties.channel || "Global Pattern"}\n  Operational Limit: ${n.properties.actionType || n.properties.maskPattern || n.properties.matchThreshold || "Standard State"}\n  Description: ${n.description}\n\n`;
    });

    let connectionsBlock = "";
    p.connections.forEach(conn => {
      const from = p.nodes.find(n => n.id === conn.fromId)?.name || conn.fromId;
      const to = p.nodes.find(n => n.id === conn.toId)?.name || conn.toId;
      connectionsBlock += `  -> "${from}" linked to "${to}"\n`;
    });

    return `========================================================================
                      SENTINEL AI DLP GOVERNANCE
               EXECUTIVE POLICY COMPLIANCE REPORT DOSSIER
========================================================================
POLICY IDENTIFIER: ${p.id}             GOVERNANCE STATUS: ${p.status}
DESCRIPTOR TIERS: ${p.name}
VERSION RELEASED: ${p.version}                  ASSESSED HAZARD: ${p.riskScore}/100
TARGET SECTOR: ${p.industry}                  GENERATION TIME: ${new Date().toLocaleString()}
LEGISLATION MATCH: ${p.frameworks.join(", ") || "Corporate Internal Regulations"}
------------------------------------------------------------------------
CORE OVERVIEW:
${p.description}
------------------------------------------------------------------------
GRAPH METRICS & FLOW COMPOSITION:
Nodes Detected: ${p.nodes.length}
Bonds Established: ${p.connections.length}

POLICY TREE NODES LEDGER:
${nodesBlock}
ESTABLISHED LOGICAL PATHWAYS:
${connectionsBlock || "  No physical node paths established."}
------------------------------------------------------------------------
COMPLIANCE SIGN-OFF VERIFICATION:
This policy layout runs bound by official risk and compliance measures.
By endorsing signatures below, compliance and security agents accept
the discovery patterns and block thresholds listed in this report ledger.

Lead Compliance Auditor: _________________________
Date Endorsed: _________________

Chief Information Security Officer: _________________________
Date Endorsed: _________________
========================================================================
`;
  };

  const handleCopy = (text: string, key: string) => {
    navigator.clipboard.writeText(text);
    triggerCopyNotification(key);
  };

  const handleDownloadFile = (filename: string, content: string, contentType: string = "text/plain") => {
    const blob = new Blob([content], { type: contentType });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = filename;
    link.click();
    URL.revokeObjectURL(url);
  };

  // Generate and Download the actual Forcepoint deployment ZIP package on-the-fly!
  const handleDownloadZIPFile = async (p: Policy) => {
    try {
      const zip = new JSZip();
      
      // 1. XML Policy
      zip.file("policy-config.xml", getForcepointXML(p));
      
      // 2. CSV Audit Sheet
      zip.file("compliance-audit.csv", getExcelCSV(p));
      
      // 3. JSON State Dump
      zip.file("manifest.json", JSON.stringify({
        policyId: p.id,
        name: p.name,
        description: p.description,
        status: p.status,
        version: p.version,
        industry: p.industry,
        frameworks: p.frameworks,
        riskScore: p.riskScore,
        exportedAt: new Date().toISOString(),
        nodesCount: p.nodes.length,
        connectionsCount: p.connections.length
      }, null, 2));
      
      // 4. Installer Markdown Guide
      zip.file("INSTALL_GUIDE.md", getIntegrationGuide(p));
      
      // Build the ZIP archive blob
      const content = await zip.generateAsync({ type: "blob" });
      
      // Send down as a dynamic file download
      const url = URL.createObjectURL(content);
      const link = document.createElement("a");
      link.href = url;
      link.download = `forcepoint-compliance-pack-${p.id}.zip`;
      link.click();
      URL.revokeObjectURL(url);
    } catch (err) {
      console.error("ZIP packaging compilation failed:", err);
    }
  };

  const handlePrintReport = () => {
    window.print();
  };

  return (
    <div className="space-y-6">
      {/* Dynamic Alert Banner indicating builder state updates */}
      <div className="bg-zinc-900 border border-zinc-800 p-4 rounded-lg flex flex-col md:flex-row items-start md:items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-lg bg-blue-950/45 border border-blue-900/30 flex items-center justify-center shrink-0">
            <Shield className="w-5 h-5 text-blue-400" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <h2 className="text-sm font-bold text-white uppercase tracking-wider">Dynamic Integration Hub</h2>
              <span className="bg-emerald-950/35 border border-emerald-900 text-emerald-400 font-mono text-[9px] font-bold px-1.5 py-0.5 rounded uppercase blink-slow">
                Active Link Stable
              </span>
            </div>
            <p className="text-xs text-zinc-400 mt-1">
              Active Policy: <span className="font-mono font-semibold text-blue-400">{currentPolicy?.id || "N/A"}</span> &mdash; <span className="text-zinc-200">{currentPolicy?.name || "No Policy Active"}</span>. Changes made in the builder are compiled and sync instantly inside previews.
            </p>
          </div>
        </div>

        {currentPolicy && (
          <div className="flex items-center gap-2">
            <button
              onClick={() => handleDownloadZIPFile(currentPolicy)}
              className="px-3 py-1.5 bg-blue-600 hover:bg-blue-500 rounded text-xs font-semibold text-white flex items-center gap-1.5 transition cursor-pointer"
            >
              <Archive className="w-3.5 h-3.5" /> Download Full Suite ZIP
            </button>
          </div>
        )}
      </div>

      {!currentPolicy ? (
        <div className="bg-[#18181b] border border-[#27272a] p-12 text-center text-zinc-500 space-y-3 rounded-lg max-w-xl mx-auto my-12">
          <AlertCircle className="w-10 h-10 text-zinc-600 mx-auto" />
          <p className="text-base font-semibold text-zinc-300">No active policy highlighted</p>
          <p className="text-xs max-w-sm mx-auto text-zinc-400 leading-relaxed">
            Please navigate to the <strong className="text-white">AI Policy Generator</strong> or <strong className="text-white">Policy Management</strong> to highlight and load a specific security graph policy workspace.
          </p>
        </div>
      ) : (
        <div className="space-y-6">
          {/* Export TABS Bar */}
          <div className="flex flex-wrap border-b border-[#27272a] gap-2">
            <button
              onClick={() => setActiveExportTab('xml')}
              className={`flex items-center gap-2 px-4 py-3 text-xs md:text-sm font-mono font-medium transition border-b-2 cursor-pointer ${
                activeExportTab === 'xml' 
                  ? 'border-blue-500 text-white bg-zinc-900/30' 
                  : 'border-transparent text-zinc-400 hover:text-white'
              }`}
            >
              <FileCode className="w-4 h-4 text-blue-400" /> Forcepoint XML
            </button>
            <button
              onClick={() => setActiveExportTab('json')}
              className={`flex items-center gap-2 px-4 py-3 text-xs md:text-sm font-mono font-medium transition border-b-2 cursor-pointer ${
                activeExportTab === 'json' 
                  ? 'border-[#a855f7] text-white bg-zinc-900/30' 
                  : 'border-transparent text-zinc-400 hover:text-white'
              }`}
            >
              <Code className="w-4 h-4 text-purple-400" /> JSON Config
            </button>
            <button
              onClick={() => setActiveExportTab('excel')}
              className={`flex items-center gap-2 px-4 py-3 text-xs md:text-sm font-mono font-medium transition border-b-2 cursor-pointer ${
                activeExportTab === 'excel' 
                  ? 'border-emerald-500 text-white bg-zinc-900/30' 
                  : 'border-transparent text-zinc-400 hover:text-white'
              }`}
            >
              <FileSpreadsheet className="w-4 h-4 text-emerald-400" /> Excel Spreadsheet
            </button>
            <button
              onClick={() => setActiveExportTab('pdf')}
              className={`flex items-center gap-2 px-4 py-3 text-xs md:text-sm font-mono font-medium transition border-b-2 cursor-pointer ${
                activeExportTab === 'pdf' 
                  ? 'border-amber-500 text-white bg-zinc-900/30' 
                  : 'border-transparent text-zinc-400 hover:text-white'
              }`}
            >
              <PdfIcon className="w-4 h-4 text-amber-400" /> Compliance PDF Report
            </button>
            <button
              onClick={() => setActiveExportTab('zip')}
              className={`flex items-center gap-2 px-4 py-3 text-xs md:text-sm font-mono font-medium transition border-b-2 cursor-pointer ${
                activeExportTab === 'zip' 
                  ? 'border-indigo-500 text-white bg-zinc-900/30' 
                  : 'border-transparent text-zinc-400 hover:text-white'
              }`}
            >
              <Archive className="w-4 h-4 text-indigo-400" /> Forcepoint Deployment ZIP
            </button>
          </div>

          {/* ACTIVE TAB CORE VIEWPORTS */}
          <div className="grid grid-cols-1 gap-6">

            {/* TAB 1: XML Preview */}
            {activeExportTab === 'xml' && (
              <div className="bg-[#18181b] border border-[#27272a] p-6 rounded-lg space-y-4">
                <div className="flex items-center justify-between">
                  <div>
                    <h3 className="text-sm font-semibold text-white">Forcepoint XML Rule Schema</h3>
                    <p className="text-xs text-zinc-400 mt-1">
                      Enterprise-grade compliance configuration optimized for Forcepoint DLP platforms.
                    </p>
                  </div>
                  <div className="flex items-center gap-2">
                    <button
                      onClick={() => handleCopy(getForcepointXML(currentPolicy), 'xml')}
                      className="px-3 py-1.5 bg-zinc-900 hover:bg-zinc-800 border border-zinc-800 rounded text-xs font-semibold text-zinc-300 hover:text-white flex items-center gap-1.5 transition cursor-pointer"
                    >
                      {copySuccess === 'xml' ? (
                        <>
                          <Check className="w-3.5 h-3.5 text-emerald-400" />
                          <span className="text-emerald-400 font-semibold">Copied!</span>
                        </>
                      ) : (
                        <>
                          <Copy className="w-3.5 h-3.5" />
                          <span>Copy XML</span>
                        </>
                      )}
                    </button>
                    <button
                      onClick={() => handleDownloadFile(`forcepoint-${currentPolicy.id}.xml`, getForcepointXML(currentPolicy), "text/xml")}
                      className="px-3 py-1.5 bg-blue-600 hover:bg-blue-500 rounded text-xs font-semibold text-white flex items-center gap-1.5 transition cursor-pointer"
                    >
                      <FileDown className="w-3.5 h-3.5" /> Download XML
                    </button>
                  </div>
                </div>

                <div className="bg-[#09090b] border border-[#27272a] rounded p-4 font-mono text-xs text-blue-400/90 overflow-auto max-h-[450px]">
                  <pre>{getForcepointXML(currentPolicy)}</pre>
                </div>
              </div>
            )}

            {/* TAB 2: JSON Backup */}
            {activeExportTab === 'json' && (
              <div className="bg-[#18181b] border border-[#27272a] p-6 rounded-lg space-y-4">
                <div className="flex items-center justify-between">
                  <div>
                    <h3 className="text-sm font-semibold text-white">Full-Fidelity JSON Document</h3>
                    <p className="text-xs text-zinc-400 mt-1">
                      Contains strict structural definitions, location coordinates, compliance standard matrices, and audit logs.
                    </p>
                  </div>
                  <div className="flex items-center gap-2">
                    <button
                      onClick={() => handleCopy(JSON.stringify(currentPolicy, null, 2), 'json')}
                      className="px-3 py-1.5 bg-zinc-900 hover:bg-zinc-800 border border-zinc-800 rounded text-xs font-semibold text-zinc-300 hover:text-white flex items-center gap-1.5 transition cursor-pointer"
                    >
                      {copySuccess === 'json' ? (
                        <>
                          <Check className="w-3.5 h-3.5 text-emerald-400" />
                          <span className="text-emerald-400 font-semibold">Copied!</span>
                        </>
                      ) : (
                        <>
                          <Copy className="w-3.5 h-3.5" />
                          <span>Copy JSON</span>
                        </>
                      )}
                    </button>
                    <button
                      onClick={() => handleDownloadFile(`dlp-policy-${currentPolicy.id}.json`, JSON.stringify(currentPolicy, null, 2), "application/json")}
                      className="px-3 py-1.5 bg-purple-600 hover:bg-purple-500 rounded text-xs font-semibold text-white flex items-center gap-1.5 transition cursor-pointer"
                    >
                      <FileDown className="w-3.5 h-3.5" /> Download JSON
                    </button>
                  </div>
                </div>

                <div className="bg-[#09090b] border border-[#27272a] rounded p-4 font-mono text-xs text-purple-400/90 overflow-auto max-h-[450px]">
                  <pre>{JSON.stringify(currentPolicy, null, 2)}</pre>
                </div>
              </div>
            )}

            {/* TAB 3: Excel Grid & Download */}
            {activeExportTab === 'excel' && (
              <div className="bg-[#18181b] border border-[#27272a] p-6 rounded-lg space-y-5">
                <div className="flex items-center justify-between">
                  <div>
                    <h3 className="text-sm font-semibold text-white">Interlock Tabular Excel Preview</h3>
                    <p className="text-xs text-zinc-400 mt-1">
                      View policy nodes and security rule variables in a professional datasheet view. CSV structures compile instantly.
                    </p>
                  </div>
                  <div className="flex items-center gap-2">
                    <button
                      onClick={() => handleCopy(getExcelCSV(currentPolicy), 'csv')}
                      className="px-3 py-1.5 bg-zinc-900 hover:bg-zinc-800 border border-zinc-800 rounded text-xs font-semibold text-zinc-300 hover:text-white flex items-center gap-1.5 transition cursor-pointer"
                    >
                      {copySuccess === 'csv' ? (
                        <>
                          <Check className="w-3.5 h-3.5 text-emerald-400" />
                          <span className="text-emerald-400 font-semibold">Copied CSV String!</span>
                        </>
                      ) : (
                        <>
                          <Copy className="w-3.5 h-3.5" />
                          <span>Copy Raw CSV</span>
                        </>
                      )}
                    </button>
                    <button
                      onClick={() => handleDownloadFile(`dlp-policy-ledger-${currentPolicy.id}.csv`, getExcelCSV(currentPolicy), "text/csv")}
                      className="px-3 py-1.5 bg-emerald-600 hover:bg-emerald-500 rounded text-xs font-semibold text-white flex items-center gap-1.5 transition cursor-pointer"
                    >
                      <FileDown className="w-3.5 h-3.5" /> Download Excel CSV File
                    </button>
                  </div>
                </div>

                {/* Styled Interactive Spreadsheet Matrix */}
                <div className="border border-zinc-800 rounded-lg overflow-hidden bg-zinc-950 font-sans">
                  {/* Ledger Banner */}
                  <div className="bg-zinc-900 border-b border-zinc-800 px-4 py-2.5 flex items-center justify-between">
                    <div className="flex items-center gap-2">
                      <Table className="w-4 h-4 text-emerald-400" />
                      <span className="text-xs font-mono font-bold text-zinc-300">workbook_sheet1.csv &mdash; {currentPolicy.id}</span>
                    </div>
                    <span className="text-[10px] bg-zinc-950 px-2 py-0.5 rounded font-mono border border-zinc-805 text-zinc-500 font-bold">
                      {currentPolicy.nodes.length} Rows Listed
                    </span>
                  </div>

                  <div className="overflow-x-auto">
                    <table className="w-full text-left text-xs border-collapse min-w-[700px]">
                      <thead>
                        <tr className="bg-zinc-900/60 border-b border-zinc-800 text-zinc-400 font-mono text-[10px] font-semibold uppercase">
                          <th className="p-3 border-r border-zinc-800 w-12 text-center text-zinc-500">Row</th>
                          <th className="p-3 border-r border-zinc-800">Element ID</th>
                          <th className="p-3 border-r border-zinc-800">Element Type</th>
                          <th className="p-3 border-r border-zinc-800">Node Name</th>
                          <th className="p-3 border-r border-zinc-800">Target Selector / Property</th>
                          <th className="p-3 border-r border-zinc-800 text-zinc-300">Rules Settings &amp; Actions</th>
                          <th className="p-3">Severity</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-zinc-900 font-mono text-[11px]">
                        {currentPolicy.nodes.map((node, index) => {
                          const isTrigger = node.type === 'trigger';
                          const isCondition = node.type === 'condition';
                          const isAction = node.type === 'action';

                          return (
                            <tr key={node.id} className="hover:bg-zinc-900/25 transition">
                              <td className="p-3 border-r border-zinc-800 text-center text-zinc-600 font-bold bg-zinc-900/10">{index + 1}</td>
                              <td className="p-3 border-r border-zinc-800 text-blue-400 font-bold">{node.id}</td>
                              <td className="p-3 border-r border-zinc-800">
                                <span className={`px-2 py-0.5 rounded text-[10px] font-bold ${
                                  isTrigger 
                                    ? 'bg-blue-950/40 border border-blue-900/50 text-blue-400' 
                                    : isCondition 
                                      ? 'bg-purple-950/40 border border-purple-900/50 text-purple-400' 
                                      : 'bg-amber-950/40 border border-amber-900/50 text-amber-400'
                                }`}>
                                  {node.type.toUpperCase()}
                                </span>
                              </td>
                              <td className="p-3 border-r border-zinc-800 text-zinc-200 font-semibold font-sans">{node.name}</td>
                              <td className="p-3 border-r border-zinc-800 max-w-[200px] truncate text-zinc-400">
                                {node.properties.sensitiveType || node.properties.channel || "(Global Target / Enclave)"}
                              </td>
                              <td className="p-3 border-r border-zinc-800 text-zinc-300">
                                {isTrigger && `Outbound Target: ${node.properties.channel || 'All Channels'}`}
                                {isCondition && `Match Threshold: ${node.properties.matchThreshold || 1} hits`}
                                {isAction && `Enforced Action: ${node.properties.actionType || 'Block'}`}
                                {node.properties.maskPattern && ` [Pattern: ${node.properties.maskPattern}]`}
                              </td>
                              <td className="p-3">
                                {node.properties.severity ? (
                                  <span className={`px-1.5 py-0.5 rounded font-bold text-[9px] ${
                                    node.properties.severity === 'Critical' 
                                      ? 'bg-red-950 border border-red-905 text-red-400' 
                                      : node.properties.severity === 'High' 
                                        ? 'bg-amber-950 border border-amber-905 text-amber-400'
                                        : 'bg-zinc-850 text-zinc-300 border border-zinc-700'
                                  }`}>
                                    {node.properties.severity}
                                  </span>
                                ) : (
                                  <span className="text-zinc-600">&mdash;</span>
                                )}
                              </td>
                            </tr>
                          );
                        })}
                      </tbody>
                    </table>
                  </div>
                </div>
              </div>
            )}

            {/* TAB 4: PDF Dossier Report */}
            {activeExportTab === 'pdf' && (
              <div className="bg-[#18181b] border border-[#27272a] p-6 rounded-lg space-y-4">
                <div className="flex items-center justify-between flex-wrap gap-4">
                  <div>
                    <h3 className="text-sm font-semibold text-white">Prism Corporate Compliance PDF Preview</h3>
                    <p className="text-xs text-zinc-400 mt-1">
                      Rendered layout following official corporate regulatory reporting standards. Fully customizable in print layout.
                    </p>
                  </div>
                  <div className="flex items-center gap-2">
                    <button
                      onClick={handlePrintReport}
                      className="px-3 py-1.5 bg-zinc-900 hover:bg-zinc-800 border border-zinc-800 rounded text-xs font-semibold text-zinc-300 hover:text-white flex items-center gap-1.5 transition cursor-pointer"
                    >
                      <Printer className="w-3.5 h-3.5" />
                      <span>Print Document</span>
                    </button>
                    <button
                      onClick={() => handleDownloadFile(`policy-dossier-report-${currentPolicy.id}.pdf`, getReportTextDossier(currentPolicy), "application/pdf")}
                      className="px-3 py-1.5 bg-amber-600 hover:bg-amber-500 rounded text-xs font-semibold text-white flex items-center gap-1.5 transition cursor-pointer"
                    >
                      <Download className="w-3.5 h-3.5" />
                      <span>Download Audit Report (.pdf)</span>
                    </button>
                  </div>
                </div>

                {/* PDF Paper Sheet Layout Mockup */}
                <div className="bg-[#f4f4f5] text-zinc-900 p-8 rounded-lg border border-zinc-300 shadow-xl max-w-[850px] mx-auto min-h-[900px] font-serif space-y-6 text-xs leading-relaxed overflow-x-auto">
                  {/* Frame Border Accent */}
                  <div className="border-[3px] border-zinc-800 p-6 md:p-10 space-y-6 relative">
                    
                    {/* Header Seal */}
                    <div className="text-center space-y-1 select-none">
                      <div className="flex items-center justify-center gap-1.5 text-[15px] font-sans font-bold tracking-[0.25em] text-zinc-900 border-b-2 border-zinc-950 pb-2 w-full max-w-[380px] mx-auto">
                        <ShieldCheck className="w-4 h-4" /> SENTINEL GOVERNANCE
                      </div>
                      <p className="text-[10px] font-sans tracking-[0.15em] text-zinc-500 font-semibold uppercase pt-1">
                        EXECUTIVE SECURITY AUDIT DOSSIER
                      </p>
                    </div>

                    {/* CONFIDENTIAL watermark bar */}
                    <div className="flex items-center justify-between border-t border-b border-zinc-900 py-1.5 font-sans font-bold text-[9px] uppercase tracking-wider text-zinc-800">
                      <span>CLASSIFICATION: CONFIDENTIAL</span>
                      <span>LEGAL RECORD: RESTRICTED DISTRIBUTION</span>
                    </div>

                    {/* Meta Ledger details */}
                    <div className="grid grid-cols-2 gap-x-6 gap-y-2 border-b border-zinc-300 pb-4 text-[11px]">
                      <div>
                        <p className="font-sans font-bold text-[9px] uppercase tracking-wide text-zinc-500">DLP Policy Identifier</p>
                        <p className="font-mono font-bold text-zinc-900 text-xs mt-0.5">{currentPolicy.id}</p>
                      </div>
                      <div>
                        <p className="font-sans font-bold text-[9px] uppercase tracking-wide text-zinc-500">Security Governance Status</p>
                        <p className="font-sans font-bold text-zinc-905 mt-0.5 flex items-center gap-1">
                          <span className={`w-1.5 h-1.5 rounded-full ${currentPolicy.status === 'Active' ? 'bg-green-600' : 'bg-amber-600'}`}></span>
                          {currentPolicy.status}
                        </p>
                      </div>
                      <div>
                        <p className="font-sans font-bold text-[9px] uppercase tracking-wide text-zinc-500">Policy Common Name</p>
                        <p className="font-sans font-bold text-zinc-900 text-xs mt-0.5">{currentPolicy.name}</p>
                      </div>
                      <div>
                        <p className="font-sans font-bold text-[9px] uppercase tracking-wide text-zinc-500">Framework Directives</p>
                        <p className="font-sans font-semibold text-zinc-800 mt-0.5">
                          {currentPolicy.frameworks.join(", ") || "Corporate Internal Standard Operations"}
                        </p>
                      </div>
                      <div>
                        <p className="font-sans font-bold text-[9px] uppercase tracking-wide text-zinc-500">Assessed Sector Industry</p>
                        <p className="font-sans text-zinc-700 mt-0.5">{currentPolicy.industry} Standards</p>
                      </div>
                      <div>
                        <p className="font-sans font-bold text-[9px] uppercase tracking-wide text-zinc-500">Evaluated Base Risk Rate</p>
                        <p className="font-sans font-bold text-zinc-900 mt-0.5 flex items-center gap-1 text-xs">
                          <span className="text-red-700">{currentPolicy.riskScore}/100</span>
                          <span className="text-zinc-400 font-sans font-normal text-[9px]">
                            ({currentPolicy.riskScore > 65 ? "CRITICAL HAZARD" : currentPolicy.riskScore > 35 ? "ELEVATED CONCERN" : "LOW VULNERABILITY"})
                          </span>
                        </p>
                      </div>
                    </div>

                    {/* Executive summary block */}
                    <div className="space-y-1.5">
                      <h4 className="font-sans font-bold uppercase text-[10px] tracking-wide text-zinc-900 border-l-[3px] border-zinc-900 pl-2">
                        I. Executive Intent &amp; Background
                      </h4>
                      <p className="text-justify indent-6 italic font-serif text-[11px] leading-relaxed text-zinc-800 pl-2">
                        {currentPolicy.description}
                      </p>
                    </div>

                    {/* Flow configuration steps table list */}
                    <div className="space-y-3">
                      <h4 className="font-sans font-bold uppercase text-[10px] tracking-wide text-zinc-900 border-l-[3px] border-zinc-900 pl-2">
                        II. Interlock Pipeline Nodes Inventory
                      </h4>
                      
                      <div className="border border-zinc-450 rounded overflow-hidden">
                        <table className="w-full text-left text-[10px] border-collapse">
                          <thead>
                            <tr className="bg-zinc-200 border-b border-zinc-350 text-zinc-800 font-sans font-bold uppercase tracking-wide">
                              <th className="p-2 border-r border-zinc-300">Phase ID</th>
                              <th className="p-2 border-r border-zinc-300">Logic Stage</th>
                              <th className="p-2 border-r border-zinc-300">Variable / Criteria</th>
                              <th className="p-2">Directive Details</th>
                            </tr>
                          </thead>
                          <tbody className="divide-y divide-zinc-200 text-zinc-700 font-sans">
                            {currentPolicy.nodes.map(n => (
                              <tr key={n.id}>
                                <td className="p-2 border-r border-zinc-300 font-mono font-semibold text-zinc-900">{n.id}</td>
                                <td className="p-2 border-r border-zinc-300">
                                  <span className="font-bold text-zinc-800 uppercase text-[9px] tracking-wider">{n.type}</span>
                                </td>
                                <td className="p-2 border-r border-zinc-300 font-semibold text-zinc-805">
                                  {n.properties.sensitiveType || n.properties.channel || "Enclave Target"}
                                </td>
                                <td className="p-2 leading-relaxed text-[10px]">
                                  <strong>{n.name}</strong> &mdash; <span className="text-zinc-650">{n.description}</span>
                                  {n.properties.matchThreshold && ` (Limit: ${n.properties.matchThreshold})`}
                                  {n.properties.actionType && ` (Enforced: ${n.properties.actionType})`}
                                </td>
                              </tr>
                            ))}
                          </tbody>
                        </table>
                      </div>
                    </div>

                    {/* Visual bond layout maps */}
                    <div className="space-y-1.5 bg-zinc-100 p-3 rounded border border-zinc-200">
                      <h4 className="font-sans font-bold uppercase text-[9px] tracking-wide text-zinc-650">
                        Bonding Logistics / Connection Map:
                      </h4>
                      <div className="space-y-1 pl-2">
                        {currentPolicy.connections.length === 0 ? (
                          <p className="text-[10px] italic text-zinc-500 font-sans">No physical connections registered in Policy Graph.</p>
                        ) : (
                          currentPolicy.connections.map((conn, cIdx) => {
                            const fromNode = currentPolicy.nodes.find(n => n.id === conn.fromId);
                            const toNode = currentPolicy.nodes.find(n => n.id === conn.toId);
                            return (
                              <div key={cIdx} className="flex items-center gap-1.5 text-[10px] font-sans">
                                <span className="text-zinc-500 font-mono">{fromNode ? fromNode.name : conn.fromId}</span>
                                <ChevronRight className="w-3 h-3 text-zinc-400" />
                                <span className="text-zinc-905 font-semibold">{toNode ? toNode.name : conn.toId}</span>
                              </div>
                            );
                          })
                        )}
                      </div>
                    </div>

                    {/* Attestation clauses and regulatory fine print */}
                    <div className="space-y-2 mt-8 text-[10px] border-t border-zinc-300 pt-4 text-justify text-zinc-600 font-serif leading-relaxed">
                      <p>
                        <strong>Compliance Certification Act:</strong> Sentinel DLP auditing services hereby attest that the digital classifiers, logical trigger nodes, and automatic action block thresholds configured inside this schema configuration represent direct structured alignments with matched international legislation standardizations. Local compliance officers stand tasked with monitoring logging alarms to avoid false positives inside active communication rails.
                      </p>
                    </div>

                    {/* Signature block */}
                    <div className="grid grid-cols-2 gap-12 pt-8 text-zinc-800 font-sans uppercase tracking-wider text-[9px] font-bold">
                      <div className="space-y-6">
                        <div className="border-b border-zinc-600 h-6"></div>
                        <p>Authorized Lead Auditor Signature &amp; Seal</p>
                        <p className="text-zinc-400 font-normal">Date: ____________________</p>
                      </div>
                      <div className="space-y-6">
                        <div className="border-b border-zinc-600 h-6"></div>
                        <p>Chief Information Security Officer (CISO)</p>
                        <p className="text-zinc-400 font-normal">Date: ____________________</p>
                      </div>
                    </div>

                  </div>
                </div>
              </div>
            )}

            {/* TAB 5: Forcepoint Deployment ZIP package */}
            {activeExportTab === 'zip' && (
              <div className="bg-[#18181b] border border-[#27272a] p-6 rounded-lg space-y-4">
                <div className="flex items-start justify-between flex-wrap gap-4">
                  <div>
                    <h3 className="text-sm font-semibold text-white">Interactive Deployment Archive Package (.ZIP)</h3>
                    <p className="text-xs text-zinc-400 mt-1">
                      Sentinel automatically generates on-the-fly and packs the complete compliance ecosystem (.ZIP) utilizing client-side binary compiler.
                    </p>
                  </div>
                  <button
                    onClick={() => handleDownloadZIPFile(currentPolicy)}
                    className="px-4 py-2 bg-indigo-600 hover:bg-indigo-500 rounded text-xs font-bold text-white flex items-center gap-1.5 transition cursor-pointer shadow-md"
                  >
                    <Download className="w-4 h-4" />
                    <span>Download Deployment ZIP file</span>
                  </button>
                </div>

                {/* Simulated File Explorer and Content side-by-side! */}
                <div className="grid grid-cols-1 lg:grid-cols-12 border border-zinc-800 rounded-lg overflow-hidden bg-[#09090b] min-h-[400px]">
                  
                  {/* File List Side Panel */}
                  <div className="lg:col-span-4 border-r border-zinc-800 bg-[#121214] p-4 space-y-4">
                    <div className="flex items-center gap-2 pb-2 border-b border-zinc-800">
                      <Archive className="w-4 h-4 text-indigo-400" />
                      <span className="text-xs font-mono font-bold text-zinc-300">ZIP File Content Explorer</span>
                    </div>

                    <div className="space-y-1.5">
                      <button
                        onClick={() => setZipSelectedFile('xml')}
                        className={`w-full text-left p-2.5 rounded font-mono text-[11px] flex flex-col transition cursor-pointer ${
                          zipSelectedFile === 'xml' 
                            ? 'bg-zinc-800 text-white border-l-3 border-blue-500' 
                            : 'text-zinc-400 hover:bg-zinc-900 hover:text-zinc-200'
                        }`}
                      >
                        <span className="font-semibold text-zinc-200 flex items-center gap-1.5">
                          <FileCode className="w-3.5 h-3.5 text-blue-400 shrink-0" />
                          policy-config.xml
                        </span>
                        <span className="text-[9px] text-zinc-500 mt-0.5">Forcepoint Schema &mdash; XML Document</span>
                      </button>

                      <button
                        onClick={() => setZipSelectedFile('json')}
                        className={`w-full text-left p-2.5 rounded font-mono text-[11px] flex flex-col transition cursor-pointer ${
                          zipSelectedFile === 'json' 
                            ? 'bg-zinc-800 text-white border-l-3 border-purple-500' 
                            : 'text-zinc-400 hover:bg-zinc-900 hover:text-zinc-200'
                        }`}
                      >
                        <span className="font-semibold text-zinc-200 flex items-center gap-1.5">
                          <Code className="w-3.5 h-3.5 text-purple-400 shrink-0" />
                          manifest.json
                        </span>
                        <span className="text-[9px] text-zinc-500 mt-0.5">Audit Tracker Indexes &mdash; JSON Configuration</span>
                      </button>

                      <button
                        onClick={() => setZipSelectedFile('csv')}
                        className={`w-full text-left p-2.5 rounded font-mono text-[11px] flex flex-col transition cursor-pointer ${
                          zipSelectedFile === 'csv' 
                            ? 'bg-zinc-800 text-white border-l-3 border-emerald-500' 
                            : 'text-zinc-400 hover:bg-zinc-900 hover:text-zinc-200'
                        }`}
                      >
                        <span className="font-semibold text-zinc-200 flex items-center gap-1.5">
                          <FileSpreadsheet className="w-3.5 h-3.5 text-emerald-400 shrink-0" />
                          compliance-audit.csv
                        </span>
                        <span className="text-[9px] text-zinc-500 mt-0.5">Tabular Inventory Variable Grid &mdash; CSV Spreadsheet</span>
                      </button>

                      <button
                        onClick={() => setZipSelectedFile('guide')}
                        className={`w-full text-left p-2.5 rounded font-mono text-[11px] flex flex-col transition cursor-pointer ${
                          zipSelectedFile === 'guide' 
                            ? 'bg-zinc-800 text-white border-l-3 border-amber-500' 
                            : 'text-zinc-400 hover:bg-zinc-900 hover:text-zinc-200'
                        }`}
                      >
                        <span className="font-semibold text-zinc-200 flex items-center gap-1.5">
                          <FileText className="w-3.5 h-3.5 text-amber-400 shrink-0" />
                          INSTALL_GUIDE.md
                        </span>
                        <span className="text-[9px] text-zinc-500 mt-0.5">Instructions Manual &mdash; Markdown Dossier</span>
                      </button>
                    </div>

                    <div className="bg-zinc-900/50 p-2.5 rounded border border-zinc-800 text-[10px] text-zinc-400 space-y-2">
                      <div className="flex items-center gap-1 text-zinc-300 font-bold">
                        <Info className="w-3 h-3 text-indigo-400" />
                        <span>Package Metadata info</span>
                      </div>
                      <p className="leading-normal">
                        This digital package contains binary schemas prepared to import instantly inside Web security panels.
                      </p>
                    </div>
                  </div>

                  {/* Virtual File Content Preview Panel */}
                  <div className="lg:col-span-8 p-4 flex flex-col justify-between space-y-4">
                    <div className="flex items-center justify-between pb-2 border-b border-zinc-900 text-xs font-mono">
                      <span className="text-zinc-550 flex items-center gap-1">
                        <ChevronRight className="w-3 h-3" /> Selected Pre-Packaged file: 
                        <strong className="text-zinc-200 font-bold ml-1">
                          {zipSelectedFile === 'xml' && 'policy-config.xml'}
                          {zipSelectedFile === 'json' && 'manifest.json'}
                          {zipSelectedFile === 'csv' && 'compliance-audit.csv'}
                          {zipSelectedFile === 'guide' && 'INSTALL_GUIDE.md'}
                        </strong>
                      </span>
                      <button
                        onClick={() => {
                          let textToCopy = "";
                          if (zipSelectedFile === 'xml') textToCopy = getForcepointXML(currentPolicy);
                          else if (zipSelectedFile === 'json') textToCopy = JSON.stringify(currentPolicy, null, 2);
                          else if (zipSelectedFile === 'csv') textToCopy = getExcelCSV(currentPolicy);
                          else if (zipSelectedFile === 'guide') textToCopy = getIntegrationGuide(currentPolicy);
                          handleCopy(textToCopy, `zip-${zipSelectedFile}`);
                        }}
                        className="text-[11px] text-zinc-500 hover:text-zinc-300 transition flex items-center gap-1 cursor-pointer"
                      >
                        {copySuccess === `zip-${zipSelectedFile}` ? (
                          <span className="text-emerald-400 font-semibold flex items-center gap-1"><Check className="w-3 h-3" /> Copied!</span>
                        ) : (
                          <><Copy className="w-3 h-3" /> Copy Stream</>
                        )}
                      </button>
                    </div>

                    <div className="flex-1 bg-zinc-950/60 border border-zinc-900 rounded p-4 font-mono text-[10px] leading-relaxed max-h-[350px] overflow-auto">
                      {zipSelectedFile === 'xml' && <pre className="text-blue-400/85">{getForcepointXML(currentPolicy)}</pre>}
                      {zipSelectedFile === 'json' && (
                        <pre className="text-purple-400/85">
                          {JSON.stringify({
                            policyId: currentPolicy.id,
                            name: currentPolicy.name,
                            description: currentPolicy.description,
                            status: currentPolicy.status,
                            version: currentPolicy.version,
                            industry: currentPolicy.industry,
                            frameworks: currentPolicy.frameworks,
                            riskScore: currentPolicy.riskScore,
                            exportedAt: new Date().toISOString()
                          }, null, 2)}
                        </pre>
                      )}
                      {zipSelectedFile === 'csv' && <pre className="text-emerald-400/85">{getExcelCSV(currentPolicy)}</pre>}
                      {zipSelectedFile === 'guide' && <pre className="text-amber-400/85 whitespace-pre-wrap">{getIntegrationGuide(currentPolicy)}</pre>}
                    </div>
                  </div>

                </div>
              </div>
            )}

          </div>
        </div>
      )}
    </div>
  );
}
