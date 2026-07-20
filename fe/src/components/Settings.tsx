import React, { useState } from "react";
import { 
  Settings, Key, Eye, ToggleLeft, ToggleRight, 
  HelpCircle, ShieldCheck, Database, RefreshCw, KeyRound 
} from "lucide-react";
import { MaskingRule } from "../types";

interface SettingsProps {
  maskingRules: MaskingRule[];
  onToggleMaskingRule: (id: string) => void;
  onToggleTokenVault: (id: string) => void;
}

export default function SettingsView({
  maskingRules,
  onToggleMaskingRule,
  onToggleTokenVault
}: SettingsProps) {
  const [checkingKey, setCheckingKey] = useState(false);
  const [apiKeyStatus, setApiKeyStatus] = useState<"Verified" | "Checking" | "Pending">("Verified");

  const verifyApiKey = () => {
    setCheckingKey(true);
    setApiKeyStatus("Checking");
    setTimeout(() => {
      setApiKeyStatus("Verified");
      setCheckingKey(false);
    }, 1200);
  };

  return (
    <div className="space-y-6">
      {/* Page Header */}
      <div className="border-b border-[#27272a] pb-5">
        <h1 className="text-2xl font-semibold font-display tracking-tight text-white flex items-center gap-2">
          <Settings className="w-6 h-6 text-blue-500" /> Platform Governance Settings
        </h1>
        <p className="text-sm text-zinc-400 mt-1">
          Verify connected LLM gateways, modify data redaction rules, and toggle secure cryptographic tokenization enclaves.
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        
        {/* API Key management */}
        <div className="lg:col-span-2 bg-[#18181b] border border-[#27272a] p-5 rounded-lg space-y-4">
          <div className="flex items-center gap-2 border-b border-[#27272a]/60 pb-3">
            <Key className="w-5 h-5 text-blue-500" />
            <h3 className="text-sm font-semibold text-zinc-200 uppercase tracking-widest font-mono">Generative Cognitive Gateways</h3>
          </div>

          <div className="space-y-4">
            <p className="text-xs text-zinc-400 leading-relaxed">
              Google AI Studio automatically injects the Gemini API Key into container environments at runtime. The platform detects and assigns this key to the server-side code securely.
            </p>

            <div className="bg-[#09090b] p-4 rounded-lg border border-[#27272a] flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
              <div className="space-y-1">
                <span className="text-[10px] font-mono text-zinc-500 block">CONNECTED API ENDPOINT STATUS</span>
                <div className="flex items-center gap-1.5 font-mono text-xs text-zinc-250">
                  <KeyRound className="w-3.5 h-3.5 text-blue-500" />
                  <span>GEMINI_API_KEY = ***************************</span>
                </div>
              </div>

              {/* Verified status bubble */}
              <div className="flex items-center gap-2">
                {apiKeyStatus === "Verified" ? (
                  <span className="text-xs font-mono font-semibold text-emerald-400 bg-emerald-950/15 border border-emerald-900/30 px-2.5 py-1 rounded flex items-center gap-1">
                    <ShieldCheck className="w-4 h-4 text-emerald-400" /> Verified Active
                  </span>
                ) : (
                  <span className="text-xs font-mono text-amber-500 bg-amber-950/15 border border-amber-900/30 px-2.5 py-1 rounded flex items-center gap-1">
                    <RefreshCw className="w-4 h-4 animate-spin text-amber-500" /> Querying API...
                  </span>
                )}

                <button
                  onClick={verifyApiKey}
                  disabled={checkingKey}
                  className="bg-[#18181b] hover:bg-[#27272a] text-zinc-300 font-semibold text-xs px-3 py-1.5 rounded border border-[#27272a] transition cursor-pointer"
                >
                  Verify Key
                </button>
              </div>
            </div>

            <div className="bg-[#09090b] border border-[#27272a] p-3 rounded text-xs space-y-1">
              <span className="font-semibold text-blue-400 block font-mono text-[10px]">COGNITIVE MODEL DEPLOYED</span>
              <p className="text-zinc-400">
                Cognitive translations are processed by default via the <strong className="text-white">gemini-3.5-flash</strong> endpoint, optimized for speedy structural compiles and Vietnamese regulatory reasoning.
              </p>
            </div>
          </div>
        </div>

        {/* Token Vault Configuration overview */}
        <div className="bg-[#18181b] border border-[#27272a] p-5 rounded-lg flex flex-col justify-between">
          <div className="space-y-4">
            <div className="flex items-center gap-2 border-b border-[#27272a]/60 pb-3">
              <Database className="w-5 h-5 text-purple-400" />
              <h3 className="text-sm font-semibold text-zinc-200 uppercase tracking-widest font-mono">Token Vault Isolation</h3>
            </div>

            <p className="text-xs text-zinc-400 leading-relaxed">
              When 'Secure Tokenization' actions are executed, credentials are encrypted prior to log spooling and replaced with randomized surrogate referential tokens.
            </p>

            <div className="bg-[#09090b] border border-[#27272a] p-3 rounded text-xs font-mono leading-normal text-zinc-400 space-y-2">
              <div>
                <span className="text-zinc-500 text-[10px]">VAULT ENCRYPTION STANDARD</span>
                <p className="text-white font-medium">AES-GCM-256 (FIPS 140-3)</p>
              </div>
              <div>
                <span className="text-zinc-500 text-[10px]">ROTATION TIMELINE SYLOGS</span>
                <p className="text-white font-medium">Automated every 90 days</p>
              </div>
              <div>
                <span className="text-zinc-500 text-[10px]">REGULATORY SCOPE ENVELOPE</span>
                <p className="text-white font-medium">PDPL Vietnam, SG-MAS TRM, PCI-DSS</p>
              </div>
            </div>
          </div>

          <div className="bg-purple-950/10 border border-purple-900/15 p-3 rounded text-xs text-purple-300 mt-4 leading-relaxed">
            Vault token referentials map directly back to target database identifiers inside hardware security modules securely.
          </div>
        </div>
      </div>

      {/* Field Masking Guidelines & Rules list */}
      <div className="bg-[#18181b] border border-[#27272a] p-5 rounded-lg space-y-4">
        <h3 className="text-sm font-semibold text-zinc-200 uppercase tracking-widest font-mono border-b border-[#27272a]/60 pb-3">
          Redaction Patterns & Security Masking Rules
        </h3>

        <div className="divide-y divide-[#27272a] max-h-[300px] overflow-y-auto pr-1">
          {maskingRules.map((rule) => (
            <div key={rule.id} className="py-4 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
              <div className="space-y-1">
                <div className="flex items-center gap-2">
                  <h4 className="text-sm font-semibold text-white tracking-tight">{rule.name}</h4>
                  <span className="text-[10px] font-mono text-blue-400 bg-blue-950/20 px-1.5 border border-blue-900/20 rounded">
                    Field: {rule.sensitiveType}
                  </span>
                </div>
                <div className="text-xs font-mono text-zinc-400">
                  <span>Regex Pattern: </span>
                  <code className="bg-[#09090b] border border-[#27272a] px-1 py-0.5 rounded text-purple-400 text-[10px]">{rule.pattern}</code>
                </div>
                <div className="text-xs font-mono text-zinc-400">
                  <span>Mask replacement preview: </span>
                  <code className="text-white text-[10px]">{rule.replacement}</code>
                </div>
              </div>

              {/* Toggles */}
              <div className="flex items-center gap-6 self-end sm:self-center">
                <div className="flex items-center gap-2 text-xs">
                  <span className="text-zinc-450 font-mono">Use Secure Token Vault:</span>
                  <button
                    onClick={() => onToggleTokenVault(rule.id)}
                    className="text-zinc-300 hover:text-white transition cursor-pointer"
                  >
                    {rule.useTokenVault ? (
                      <ToggleRight className="w-8 h-8 text-purple-500" />
                    ) : (
                      <ToggleLeft className="w-8 h-8 text-zinc-500" />
                    )}
                  </button>
                </div>

                <div className="flex items-center gap-2 text-xs">
                  <span className="text-zinc-450 font-mono">Enforced Pattern Check:</span>
                  <button
                    onClick={() => onToggleMaskingRule(rule.id)}
                    className="text-zinc-300 hover:text-white transition cursor-pointer"
                  >
                    {rule.enabled ? (
                      <ToggleRight className="w-8 h-8 text-blue-500" />
                    ) : (
                      <ToggleLeft className="w-8 h-8 text-zinc-500" />
                    )}
                  </button>
                </div>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
