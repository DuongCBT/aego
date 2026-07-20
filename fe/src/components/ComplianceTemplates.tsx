import { ShieldCheck, Plus, CheckCircle, Database } from "lucide-react";
import { COMPLIANCE_TEMPLATES } from "../mockData";
import { Policy, ComplianceTemplate } from "../types";

interface ComplianceTemplatesProps {
  onLoadTemplate: (template: ComplianceTemplate) => void;
  onNavigate: (tab: string) => void;
}

export default function ComplianceTemplates({ onLoadTemplate, onNavigate }: ComplianceTemplatesProps) {
  
  const handleDeploy = (temp: ComplianceTemplate) => {
    // Deploying selected templates
    onLoadTemplate(temp);
    onNavigate("Visual Policy Builder");
  };

  return (
    <div className="space-y-6">
      {/* Page Header */}
      <div className="border-b border-[#27272a] pb-5">
        <h1 className="text-2xl font-semibold font-display tracking-tight text-white flex items-center gap-2">
          <ShieldCheck className="w-6 h-6 text-blue-500" /> Compliance Blueprints Catalog
        </h1>
        <p className="text-sm text-zinc-400 mt-1">
          Deploy pre-configured, schema-valid policy graphs mapped to international standard and Southeast Asian data regulations.
        </p>
      </div>

      {/* Templates Grid array */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {COMPLIANCE_TEMPLATES.map((temp) => (
          <div 
            key={temp.id} 
            className="bg-[#18181b] border border-[#27272a] hover:border-blue-500/40 p-5 rounded-lg flex flex-col justify-between space-y-4 transition group"
          >
            <div className="space-y-2">
              <div className="flex items-center justify-between">
                <span className="text-xs font-mono font-bold text-blue-400 bg-blue-950/20 border border-blue-900/30 px-2 py-0.5 rounded">
                  {temp.framework}
                </span>
                <span className="text-[10px] text-zinc-500 font-mono">ID: {temp.id}</span>
              </div>

              <h3 className="text-base font-semibold font-display text-white group-hover:text-blue-400 transition tracking-tight">
                {temp.name}
              </h3>
              
              <p className="text-xs md:text-sm text-zinc-400 leading-relaxed">
                {temp.description}
              </p>

              <div className="text-xs font-mono text-zinc-500 pt-1">
                <strong>Target Domain alignment:</strong> {temp.industry}
              </div>
            </div>

            {/* Logical nodes list preview details */}
            <div className="bg-[#09090b] border border-[#27272a] p-3 rounded text-xs space-y-1 font-mono">
              <span className="text-[10px] text-zinc-500">MAPPED TARGET NODES:</span>
              <div className="flex flex-wrap gap-1.5 mt-1">
                {temp.suggestedNodes.length === 0 ? (
                  <span className="text-[10px] text-zinc-500 italic">Available via AI Generator mapping</span>
                ) : (
                  temp.suggestedNodes.map((n, idx) => (
                    <span key={idx} className="text-[10px] bg-[#18181b] border border-[#27272a] text-zinc-350 px-1.5 py-0.5 rounded">
                      {n.name}
                    </span>
                  ))
                )}
              </div>
            </div>

            <button
              onClick={() => handleDeploy(temp)}
              className="w-full flex items-center justify-center gap-1.5 bg-[#09090b] hover:bg-blue-600 hover:text-white border border-blue-900/40 hover:border-blue-500 py-2.5 px-4 text-xs font-semibold rounded transition font-mono cursor-pointer shadow-sm"
            >
              <Plus className="w-4 h-4 pointer-events-none" /> DEPLOY PROTO COMPILER TEMPLATE
            </button>
          </div>
        ))}
      </div>
    </div>
  );
}
