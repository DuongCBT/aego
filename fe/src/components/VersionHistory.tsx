import { GitCommit, Calendar, User, CheckCircle, Database } from "lucide-react";
import { Policy } from "../types";

interface VersionHistoryProps {
  policy: Policy | null;
}

export default function VersionHistory({ policy }: VersionHistoryProps) {
  const currentPolicy = policy;

  return (
    <div className="space-y-6">
      {/* Page Header */}
      <div className="border-b border-[#27272a] pb-5">
        <h1 className="text-2xl font-semibold font-display tracking-tight text-white flex items-center gap-2">
          <GitCommit className="w-6 h-6 text-blue-500" /> Version History & Commits
        </h1>
        <p className="text-sm text-zinc-400 mt-1">
          Trace historic policy compilation cycles. View which security analyst deployed which structure and track rollbacks.
        </p>
      </div>

      {!currentPolicy ? (
        <div className="bg-[#18181b] border border-[#27272a] p-8 text-center text-zinc-550 space-y-2 rounded-lg">
          <p className="text-base font-semibold text-zinc-300">No active policy highlighted</p>
          <p className="text-xs">Navigate to Dashboard to load a compiled security rule matrix.</p>
        </div>
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          
          {/* History stream Timeline */}
          <div className="lg:col-span-2 bg-[#18181b] border border-[#27272a] p-5 rounded-lg space-y-4">
            <h3 className="text-sm font-semibold text-slate-300 uppercase tracking-widest font-mono">DLP Commit Stream Logs</h3>
            
            <div className="relative border-l-2 border-[#27272a] ml-4 pl-6 space-y-8 py-2">
              
              {/* Dynamic Active Version record */}
              <div className="relative">
                {/* Visual marker dot */}
                <span className="absolute -left-10 top-1 p-1 bg-[#18181b] border-2 border-blue-500 text-blue-500 rounded-full z-10 shadow-md">
                  <CheckCircle className="w-3 h-3 pointer-events-none" />
                </span>

                <div className="bg-[#09090b] p-4 rounded border border-blue-900/30 space-y-2">
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-mono font-bold text-blue-400">
                      {currentPolicy.version} (Active Baseline)
                    </span>
                    <span className="text-[10px] text-zinc-500 font-mono">
                      Last edited {new Date(currentPolicy.updatedAt).toLocaleDateString()}
                    </span>
                  </div>
                  <p className="text-sm text-white font-medium">Automatic optimization via Compliance Review Audit</p>
                  <div className="flex items-center gap-4 text-xs font-mono text-zinc-400">
                    <span className="flex items-center gap-1"><User className="w-3.5 h-3.5" /> {currentPolicy.lastModifiedBy}</span>
                    <span>• Nodes committed: {currentPolicy.nodes.length}</span>
                  </div>
                </div>
              </div>

              {/* Historic snap logs if present */}
              {currentPolicy.history.length === 0 ? (
                <div className="text-xs text-zinc-500 italic pl-1 leading-relaxed">
                  No previous historical commits saved for this draft. Commits are logged once policies pass security promotion checklists.
                </div>
              ) : (
                currentPolicy.history.map((log) => (
                  <div key={log.id} className="relative">
                    <span className="absolute -left-10 top-1 p-1 bg-[#09090b] border-2 border-[#27272a] text-zinc-500 rounded-full z-10">
                      <GitCommit className="w-3 h-3 pointer-events-none" />
                    </span>

                    <div className="bg-[#09090b] p-4 rounded border border-[#27272a] space-y-2">
                      <div className="flex items-center justify-between">
                        <span className="text-xs font-mono text-zinc-300 font-semibold">{log.version}</span>
                        <span className="text-[10px] text-zinc-500 font-mono">
                          {new Date(log.createdAt).toLocaleDateString()}
                        </span>
                      </div>
                      <p className="text-xs text-zinc-400">{log.commitMessage}</p>
                      <div className="flex items-center gap-3 text-xs font-mono text-zinc-500 font-medium">
                        <span className="flex items-center gap-1"><User className="w-3.5 h-3.5" /> {log.createdBy}</span>
                        <span>• State: <span className="text-zinc-400 font-semibold">{log.status}</span></span>
                      </div>
                    </div>
                  </div>
                ))
              )}
            </div>
          </div>

          {/* Snapshot Comparison Panel */}
          <div className="bg-[#18181b] border border-[#27272a] p-5 rounded-lg space-y-4">
            <div>
              <h3 className="text-sm font-semibold text-slate-300 uppercase tracking-widest font-mono">Version Rollbacks</h3>
              <p className="text-xs text-zinc-500 mt-1">Audit previous snap configurations. Instantly rollback configurations on-the-fly.</p>
            </div>

            <div className="bg-[#09090b] border border-[#27272a] p-4 rounded-lg space-y-3 font-mono text-xs">
              <div className="flex items-center justify-between border-b border-[#27272a] pb-2 text-zinc-500">
                <span>REVISION REFERENCE</span>
                <span>STATE HASH</span>
              </div>
              <div className="space-y-2">
                <div className="flex items-center justify-between hover:bg-[#18181b] p-1.5 rounded transition">
                  <span className="text-blue-400 font-semibold">{currentPolicy.version}</span>
                  <span className="text-zinc-500 text-[10px]">#H-8982L (Active)</span>
                </div>
                {currentPolicy.history.map((log) => (
                  <div key={log.id} className="flex items-center justify-between hover:bg-[#18181b] p-1.5 rounded transition cursor-pointer">
                    <span className="text-zinc-350">{log.version}</span>
                    <span className="text-zinc-550 text-[10px]">#H-2201C</span>
                  </div>
                ))}
              </div>
            </div>

            <div className="bg-[#09090b] p-3 rounded text-xs space-y-2 border border-[#27272a]">
              <div className="flex items-center gap-1.5 text-amber-500 font-bold">
                <Database className="w-3.5 h-3.5" /> ROLLBACK ADVISORY
              </div>
              <p className="text-zinc-400 text-[11px] leading-relaxed">
                Reverting models will override any in-flight active changes in the visual builder immediately. Export custom XML files to save records.
              </p>
            </div>
          </div>

        </div>
      )}
    </div>
  );
}
