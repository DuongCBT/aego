import React, { useState } from "react";
import { 
  Search, ShieldAlert, Cpu, Eye, Trash2, 
  ChevronRight, Filter, ChevronLeft, Calendar 
} from "lucide-react";
import { Policy } from "../types";

interface PolicyManagementProps {
  policies: Policy[];
  onSelectPolicy: (p: Policy) => void;
  onNavigate: (tab: string) => void;
  onDeletePolicy: (id: string) => void;
  onChangeStatus: (id: string, status: 'Active' | 'Draft' | 'Disabled') => void;
  activePolicy?: Policy | null;
}

export default function PolicyManagement({
  policies,
  onSelectPolicy,
  onNavigate,
  onDeletePolicy,
  onChangeStatus,
  activePolicy
}: PolicyManagementProps) {
  const [searchTerm, setSearchTerm] = useState("");
  const [industryFilter, setIndustryFilter] = useState<string>("All");
  const [statusFilter, setStatusFilter] = useState<string>("All");
  const [currentPage, setCurrentPage] = useState(1);
  const itemsPerPage = 5;

  // Search and Filter Logic
  const filteredPolicies = policies.filter(policy => {
    const matchesSearch = 
      policy.name.toLowerCase().includes(searchTerm.toLowerCase()) ||
      policy.description.toLowerCase().includes(searchTerm.toLowerCase()) ||
      policy.frameworks.some(f => f.toLowerCase().includes(searchTerm.toLowerCase()));

    const matchesIndustry = industryFilter === "All" || policy.industry === industryFilter;
    const matchesStatus = statusFilter === "All" || policy.status === statusFilter;

    return matchesSearch && matchesIndustry && matchesStatus;
  });

  // Pagination Logic
  const totalPages = Math.max(1, Math.ceil(filteredPolicies.length / itemsPerPage));
  const indexOfLastItem = currentPage * itemsPerPage;
  const indexOfFirstItem = indexOfLastItem - itemsPerPage;
  const currentItems = filteredPolicies.slice(indexOfFirstItem, indexOfLastItem);

  const handleEditPolicy = (policy: Policy) => {
    onSelectPolicy(policy);
    onNavigate("Visual Policy Builder");
  };

  const handleReviewPolicy = (policy: Policy) => {
    onSelectPolicy(policy);
    onNavigate("AI Review Center");
  };

  return (
    <div className="space-y-6">
      {/* Header section */}
      <div className="flex flex-col md:flex-row md:items-center justify-between border-b border-[#27272a] pb-5 gap-4">
        <div>
          <h1 className="text-2xl font-semibold font-display tracking-tight text-white flex items-center gap-2">
            <ShieldAlert className="w-6 h-6 text-blue-500" /> DLP Policy Management
          </h1>
          <p className="text-sm text-zinc-400 mt-1">
            Search, filter, delete, and evaluate compiled security policy trees. Push drafts to cognitive AI inspection.
          </p>
        </div>
        <button
          onClick={() => onNavigate("AI Policy Generator")}
          className="bg-blue-600 hover:bg-blue-500 text-white font-medium px-4 py-2 text-xs md:text-sm rounded transition flex items-center gap-1.5 self-start cursor-pointer shadow-md"
        >
          <Cpu className="w-4 h-4 text-white" /> Express AI Generator
        </button>
      </div>

      {/* Filter and Search Bar */}
      <div className="bg-[#18181b] border border-[#27272a] p-4 rounded-lg flex flex-col md:flex-row gap-3">
        {/* Search input */}
        <div className="relative flex-1">
          <Search className="w-4 h-4 text-zinc-400 absolute left-3 top-3.5" />
          <input
            type="text"
            placeholder="Search policies by designation, rules or compliance scope..."
            value={searchTerm}
            onChange={(e) => { setSearchTerm(e.target.value); setCurrentPage(1); }}
            className="w-full bg-[#09090b] border border-[#27272a] rounded py-2 pl-9 pr-4 text-xs md:text-sm text-white placeholder-zinc-500 focus:outline-none focus:border-blue-500 text-ellipsis"
          />
        </div>

        {/* Industry dropdown */}
        <div className="flex items-center gap-2 bg-[#09090b] border border-[#27272a] rounded px-3 py-1.5">
          <Filter className="w-3.5 h-3.5 text-zinc-500" />
          <select
            value={industryFilter}
            onChange={(e) => { setIndustryFilter(e.target.value); setCurrentPage(1); }}
            className="bg-transparent text-xs text-zinc-300 focus:outline-none cursor-pointer"
          >
            <option value="All" className="bg-[#18181b]">All Sectors</option>
            <option value="Banking" className="bg-[#18181b]">Banking</option>
            <option value="Financial Services" className="bg-[#18181b]">Financial Services</option>
            <option value="Insurance" className="bg-[#18181b]">Insurance</option>
            <option value="Enterprise" className="bg-[#18181b]">Enterprise</option>
          </select>
        </div>

        {/* Status Filter */}
        <div className="flex items-center gap-2 bg-[#09090b] border border-[#27272a] rounded px-3 py-1.5">
          <span className="text-xs text-zinc-500">Status:</span>
          <select
            value={statusFilter}
            onChange={(e) => { setStatusFilter(e.target.value); setCurrentPage(1); }}
            className="bg-transparent text-xs text-zinc-300 focus:outline-none cursor-pointer"
          >
            <option value="All" className="bg-[#18181b]">All States</option>
            <option value="Active" className="bg-[#18181b]">Active</option>
            <option value="Draft" className="bg-[#18181b]">Draft</option>
            <option value="Disabled" className="bg-[#18181b]">Disabled</option>
          </select>
        </div>
      </div>

      {/* Policies Grid Table */}
      <div className="bg-[#18181b] border border-[#27272a] rounded-lg overflow-hidden">
        {currentItems.length === 0 ? (
          <div className="p-8 text-center text-zinc-500 space-y-2">
            <p className="text-base font-semibold text-zinc-300">No security policies located</p>
            <p className="text-xs">Adjust your lookup phrasing or try creating an automated draft file.</p>
          </div>
        ) : (
          <div className="divide-y divide-[#27272a]">
            {currentItems.map((policy) => {
              const isActive = activePolicy && activePolicy.id === policy.id;
              return (
                <div 
                  key={policy.id} 
                  className={`p-5 flex flex-col lg:flex-row lg:items-center justify-between gap-4 transition duration-150 ${
                    isActive 
                      ? "bg-[#1d2433]/45 border-l-4 border-blue-500 shadow-inner" 
                      : "hover:bg-[#18181b]/80"
                  }`}
                >
                  <div className="space-y-2 max-w-3xl">
                    {/* Status Badges */}
                    <div className="flex flex-wrap items-center gap-2">
                      {isActive && (
                        <span className="text-[10px] font-mono font-bold text-blue-400 bg-blue-950 border border-blue-800/60 px-2 py-0.5 rounded-full flex items-center gap-1 uppercase tracking-wider shrink-0 animate-pulse">
                          ● Active Source
                        </span>
                      )}
                      <span className="text-xs font-mono font-medium text-zinc-400 bg-[#09090b] border border-[#27272a] px-2.5 py-0.5 rounded">
                        {policy.version}
                      </span>
                      <span className="text-xs font-mono text-blue-400 bg-blue-950/10 border border-blue-900/30 px-2.5 py-0.5 rounded">
                        {policy.industry}
                      </span>
                      {policy.frameworks.map((fw, i) => (
                        <span key={i} className="text-xs font-mono text-[#a855f7] bg-purple-950/10 border border-purple-900/30 px-2.5 py-0.5 rounded">
                          {fw}
                        </span>
                      ))}
                      {policy.vietnameseRequirement && (
                        <span className="text-xs font-mono text-amber-500 bg-amber-950/10 border border-amber-900/30 px-2.5 py-0.5 rounded flex items-center gap-1.5">
                          🇻🇳 Vietnamese Context
                        </span>
                      )}
                    </div>

                    {/* Title & Description */}
                    <div>
                      <h3 className="text-base font-medium text-white tracking-tight flex items-center gap-2">
                        {policy.name}
                      </h3>
                    <p className="text-xs md:text-sm text-zinc-400 mt-1 line-clamp-2 leading-relaxed">
                      {policy.description}
                    </p>
                  </div>

                  {/* Meta items */}
                  <div className="flex flex-wrap items-center gap-4 text-xs font-mono text-zinc-500">
                    <span className="flex items-center gap-1">
                      <Calendar className="w-3.5 h-3.5 text-zinc-500" />
                      Updated {new Date(policy.updatedAt).toLocaleDateString()}
                    </span>
                    <span>• Mod: {policy.lastModifiedBy}</span>
                    <span>• Nodes: <strong className="text-zinc-200">{policy.nodes.length}</strong></span>
                    <span>• Connections: <strong className="text-zinc-200">{policy.connections.length}</strong></span>
                    <span className="flex items-center gap-1">
                      Risk Rating: 
                      <span className={`font-bold ${policy.riskScore > 60 ? 'text-red-400' : policy.riskScore > 30 ? 'text-amber-400' : 'text-emerald-400'}`}>
                        {policy.riskScore}%
                      </span>
                    </span>
                  </div>
                </div>

                {/* Operations Actions Panel */}
                <div className="flex flex-wrap lg:flex-nowrap items-center gap-2 xl:self-center">
                  {/* Status Toggle option */}
                  <select
                    value={policy.status}
                    onChange={(e) => onChangeStatus(policy.id, e.target.value as any)}
                    className={`text-xs border rounded px-2 py-1.5 focus:outline-none cursor-pointer font-semibold ${
                      policy.status === 'Active' 
                        ? 'bg-emerald-950/40 border-emerald-800/60 text-emerald-400' 
                        : policy.status === 'Draft' 
                        ? 'bg-amber-950/40 border-amber-800/60 text-amber-400' 
                        : 'bg-zinc-900 border-zinc-800 text-zinc-500'
                    }`}
                  >
                    <option value="Active" className="bg-[#18181b]">Active</option>
                    <option value="Draft" className="bg-[#18181b]">Draft</option>
                    <option value="Disabled" className="bg-[#18181b]">Disabled</option>
                  </select>

                  {/* Open in builder */}
                  <button
                    onClick={() => handleEditPolicy(policy)}
                    className="flex items-center gap-1 bg-blue-900/10 hover:bg-blue-900/20 border border-blue-900/40 hover:border-blue-500 text-blue-400 px-3 py-1.5 rounded text-xs font-semibold cursor-pointer transition duration-150"
                  >
                    <Eye className="w-3.5 h-3.5 shrink-0" /> Builder
                  </button>

                  {/* Run review */}
                  <button
                    onClick={() => handleReviewPolicy(policy)}
                    className="flex items-center gap-1 bg-purple-950/10 border border-purple-900/30 hover:border-purple-500 hover:bg-purple-950/20 text-[#a855f7] px-3 py-1.5 rounded text-xs font-semibold cursor-pointer transition duration-150"
                  >
                    <Cpu className="w-3.5 h-3.5 shrink-0" /> AI Audit
                  </button>

                  {/* Trash action */}
                  <button
                    onClick={() => onDeletePolicy(policy.id)}
                    className="flex items-center justify-center p-2 rounded border border-[#27272a] hover:border-red-500 hover:text-red-400 text-zinc-500 transition duration-150 cursor-pointer"
                    title="Delete Policy"
                  >
                    <Trash2 className="w-4 h-4 pointer-events-none" />
                  </button>
                </div>
              </div>
            );
          })}
          </div>
        )}
      </div>

      {/* Pagination component */}
      {totalPages > 1 && (
        <div className="flex items-center justify-between border-t border-[#27272a] pt-4 font-mono text-xs">
          <span className="text-zinc-500">
            Showing <strong className="text-zinc-200">{indexOfFirstItem + 1}</strong> to{" "}
            <strong className="text-zinc-200">{Math.min(indexOfLastItem, filteredPolicies.length)}</strong> of{" "}
            <strong className="text-zinc-200">{filteredPolicies.length}</strong> policies
          </span>
          <div className="flex items-center gap-2">
            <button
              onClick={() => setCurrentPage(p => Math.max(1, p - 1))}
              disabled={currentPage === 1}
              className="p-1 px-2.5 rounded border border-[#27272a] hover:border-blue-500 text-zinc-300 transition disabled:opacity-40 disabled:cursor-not-allowed cursor-pointer"
            >
              <ChevronLeft className="w-4 h-4" />
            </button>
            <span className="text-zinc-500">Page {currentPage} of {totalPages}</span>
            <button
              onClick={() => setCurrentPage(p => Math.min(totalPages, p + 1))}
              disabled={currentPage === totalPages}
              className="p-1 px-2.5 rounded border border-[#27272a] hover:border-blue-500 text-zinc-300 transition disabled:opacity-40 disabled:cursor-not-allowed cursor-pointer"
            >
              <ChevronRight className="w-4 h-4" />
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
