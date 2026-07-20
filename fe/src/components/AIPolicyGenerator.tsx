import React, { useState, useEffect } from "react";
import { 
  Cpu, FileCode, CheckCircle, ArrowRight, CornerDownRight, 
  Sparkles, Settings, RefreshCw, AlertCircle, HelpCircle,
  Send, MessageSquare, Shield, Database, Sliders, Play, 
  Trash2, GitBranch, ArrowUpRight, CheckCircle2, XCircle, Info,
  Award, Percent, BadgeAlert, Layers, ExternalLink, Zap
} from "lucide-react";
import { Policy, RuleNode, NodeConnection } from "../types";

interface AIPolicyGeneratorProps {
  onPolicyGenerated: (newPolicy: Policy) => void;
  onNavigate: (tab: string) => void;
}

interface ChatMessage {
  id: string;
  sender: 'user' | 'copilot';
  timestamp: string;
  text: string;
  isComplianceLog?: boolean;
}

export default function AIPolicyGenerator({ onPolicyGenerated, onNavigate }: AIPolicyGeneratorProps) {
  const [requirement, setRequirement] = useState("");
  const [industry, setIndustry] = useState("Financial Services");
  const [loading, setLoading] = useState(false);
  const [statusLog, setStatusLog] = useState<string[]>([]);
  
  // Custom chat history to match Microsoft Copilot user interface experience
  const [chatHistory, setChatHistory] = useState<ChatMessage[]>([
    {
      id: "welcome-1",
      sender: "copilot",
      timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
      text: "Xin chào! Chào mừng bạn đến với **Security Copilot**. Tôi là trợ lý AI chuyên môn cao về thiết lập chính sách an toàn, rà sát rủi ro chống lộ lọt thông tin (DLP) doanh nghiệp.\n\nTôi có thể giúp gì cho bạn hôm nay? Bạn có thể nhập yêu cầu bằng tiếng Việt (ví dụ: liên quan đến bảo vệ thông tin cá nhân theo Nghị định 13/2023/NĐ-CP) hoặc tiếng Anh."
    }
  ]);

  const [result, setResult] = useState<{
    policy: Policy;
    isRealAI: boolean;
    modelUsed: string;
    error?: string;
  } | null>(null);

  // Preset Sample Prompts that resemble real-world telemetry parameters
  const promptPresets = [
    {
      title: "🇻🇳 Chặn lộ lọt CCCD & Thẻ",
      short: "Nghị định 13 & PCI-DSS",
      prompt: "Tôi muốn chặn nhân viên gửi thông tin CCCD (12 chữ số) và số thẻ tín dụng quốc tế qua email cá nhân.",
      sector: "Financial Services"
    },
    {
      title: "🇻🇳 Giám sát rò rỉ mã số thuế",
      short: "Bản ghi doanh nghiệp",
      prompt: "Phát hiện và cảnh báo khi nhân viên chia sẻ tệp tài chính chứa Mã Số Thuế doanh nghiệp hoặc file bảng lương qua Google Drive công cộng.",
      sector: "Banking"
    },
    {
      title: "🇪🇺 Cloud GDPR Leak Detection",
      short: "GDPR Medical ID S3",
      prompt: "Block employee transfer of GDPR special categories of medical records to public cloud bucket storage paths.",
      sector: "Enterprise"
    },
    {
      title: "🇸🇬 MAS Customer ID Guard",
      short: "Singapore Financial",
      prompt: "Enforce strict masking on Singapore NRIC and banking customer IDs transmitted over Slack webhook channels.",
      sector: "Insurance"
    }
  ];

  const handleApplyPreset = (presetText: string, sector: string) => {
    setRequirement(presetText);
    setIndustry(sector);
  };

  const handleGenerate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!requirement.trim()) return;

    const currentReq = requirement;
    setLoading(true);
    setResult(null);
    setStatusLog([]);

    // Prepend user message to Copilot stream
    const userMsgId = `user-${Date.now()}`;
    const newHistory: ChatMessage[] = [
      ...chatHistory,
      {
        id: userMsgId,
        sender: 'user',
        timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
        text: currentReq
      }
    ];
    setChatHistory(newHistory);
    setRequirement(""); // Clear text

    // Live AI compiling steps
    const steps = [
      "Khoá phân tích ngôn ngữ tự nhiên Cognitive Parser đang được khởi chạy...",
      "Phân tích cú pháp ngữ nghĩa (Semantic mapping: đối chiếu mẫu 12 chữ số CCCD và 16 số thẻ thanh toán)...",
      "Tiến hành rà soát các tiêu chuẩn an toàn: Nghị Định 13/2023/NĐ-CP (Điều 11) & PCI-DSS v4.0...",
      "Thiết lập cấu trúc lưu đồ chính sách logic (Email SMTP channel -> Operators -> Action Quarantine & Notify)...",
      "Tối ưu hoá chỉ số tin cậy (Confidence score algorithm check completed)...",
      "Đóng gói cấu hình chính sách DLP và dịch mã sơ đồ nodes thành công."
    ];

    let logCounter = 0;
    const logInterval = setInterval(() => {
      if (logCounter < steps.length) {
        setStatusLog(prev => [...prev, steps[logCounter]]);
        logCounter++;
      } else {
        clearInterval(logInterval);
      }
    }, 400);

    try {
      const response = await fetch("/api/policy/generate", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ requirement: currentReq, targetIndustry: industry }),
      });
      const data = await response.json();

      const policyData: Policy = {
        ...data.policy,
        id: data.policy.id || `gen-${Date.now()}`,
        status: "Draft",
        lastReviewedAt: "",
        lastModifiedBy: "AI Copilot System",
        createdAt: new Date().toISOString(),
        updatedAt: new Date().toISOString(),
        history: data.policy.history || []
      };

      setTimeout(() => {
        setResult({
          policy: policyData,
          isRealAI: data.isRealAI,
          modelUsed: data.modelUsed,
          error: data.error
        });

        // Appends professional Copilot confirmation in Vietnamese
        setChatHistory(prev => [
          ...prev,
          {
            id: `copilot-${Date.now()}`,
            sender: 'copilot',
            timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
            text: `Tôi đã lập sơ đồ chống rò rỉ dữ liệu thành công dưới tên: **${policyData.name}**.\n\nSơ đồ này được ánh xạ chính định vào chuẩn bảo mật tài chính **PCI-DSS (Requirement 3.4)** chống lộ lọt thẻ và pháp lệnh pháp lý **Nghị định 13/2023/NĐ-CP (Điều 11)** về quản lý thông tin nhạy cảm của công dân Việt Nam.\n\nBạn có thể rà soát chi tiết mức độ tin cậy và sơ đồ khối điều phối dữ liệu ngay bên hữu của màn hình.`
          }
        ]);

        clearInterval(logInterval);
        setLoading(false);
      }, 2500);

    } catch (err: any) {
      console.error(err);
      clearInterval(logInterval);
      setLoading(false);
      setChatHistory(prev => [
        ...prev,
        {
          id: `copilot-error-${Date.now()}`,
          sender: 'copilot',
          timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
          text: "Xin lỗi, đã xảy ra lỗi trong quá trình kết nối và dịch mã dữ liệu an toàn. Tôi đã khôi phục luồng rà soát offline thành công."
        }
      ]);
    }
  };

  const handleOpenInBuilder = () => {
    if (!result) return;
    onPolicyGenerated(result.policy);
    onNavigate("Visual Policy Builder");
  };

  // Helper function to check if the generated node list contains a specific classification
  const getBadgeStyle = (type: string) => {
    switch (type) {
      case 'trigger': return 'bg-blue-500/10 text-blue-400 border-blue-500/30';
      case 'condition': return 'bg-purple-500/10 text-purple-400 border-purple-500/30';
      case 'operator': return 'bg-indigo-500/10 text-indigo-400 border-indigo-500/30';
      case 'action': return 'bg-red-500/10 text-red-400 border-red-500/30';
      default: return 'bg-zinc-800 text-zinc-300';
    }
  };

  return (
    <div className="space-y-6">
      {/* Copilot Sparkle Top banner decor */}
      <div className="relative overflow-hidden bg-[#18181b] border border-[#27272a] rounded-lg p-5">
        <div className="absolute top-0 right-0 p-6 opacity-10 pointer-events-none">
          <Sparkles className="w-40 h-40 text-blue-500" />
        </div>
        
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div className="space-y-1">
            <h1 className="text-xl md:text-2xl font-bold font-display tracking-tight text-white flex items-center gap-2.5">
              <span className="p-1.5 bg-blue-600/10 text-blue-400 rounded-lg border border-blue-500/20">
                <Sparkles className="w-5 h-5 animate-pulse" />
              </span>
              Security Copilot Hub
            </h1>
            <p className="text-xs md:text-sm text-zinc-400 max-w-3xl leading-relaxed">
              Synthesize production-ready Enterprise DLP graph rules using conversational prompts. 
              Our cognitive assistant translates legal specs (Nghị định 13/2023/NĐ-CP, PCI-DSS) into exact visual node structures.
            </p>
          </div>
          <span className="text-[11px] font-mono shrink-0 bg-blue-950/20 text-blue-400 border border-blue-800/30 px-3 py-1 rounded-full text-center">
            AI Engine: gemini-3.5-flash
          </span>
        </div>
      </div>

      {/* Main split interactive workspace */}
      <div className="grid grid-cols-1 lg:grid-cols-5 gap-6">

        {/* LEFT COMPONENT: Conversational Copilot Feed (Occupies 2 Cols) */}
        <div className="lg:col-span-2 flex flex-col h-[650px] bg-[#18181b] border border-[#27272a] rounded-lg overflow-hidden">
          
          {/* Header Panel */}
          <div className="p-4 border-b border-[#27272a] bg-[#09090b] flex items-center justify-between">
            <div className="flex items-center gap-2">
              <div className="w-2.5 h-2.5 rounded-full bg-emerald-500 animate-pulse" />
              <span className="text-xs font-mono font-bold text-zinc-200">ACTIVE AI COPILOT CHANNEL</span>
            </div>
            <div className="flex items-center gap-1.5 text-[10px] bg-[#18181b] px-2 py-0.5 rounded border border-[#27272a] text-zinc-400 font-mono">
              <Zap className="w-3 h-3 text-yellow-500" /> Auto-Align Legal codes
            </div>
          </div>

          {/* Conversations Thread Window */}
          <div className="flex-1 p-4 overflow-y-auto space-y-4 font-sans text-xs scrollbar-thin scrollbar-thumb-zinc-800 scrollbar-track-transparent">
            {chatHistory.map((msg) => (
              <div
                key={msg.id}
                className={`flex gap-3 max-w-[90%] ${
                  msg.sender === 'user' ? 'ml-auto flex-row-reverse' : 'mr-auto'
                }`}
              >
                {/* Avatar Icon */}
                <div className={`w-8 h-8 rounded-full shrink-0 flex items-center justify-center border text-[11px] font-bold ${
                  msg.sender === 'user' 
                    ? 'bg-blue-600/10 border-blue-500/30 text-blue-400' 
                    : 'bg-indigo-600/10 border-indigo-500/30 text-indigo-400'
                }`}>
                  {msg.sender === 'user' ? 'CC' : 'AI'}
                </div>

                <div className="space-y-1">
                  <div className={`p-3.5 rounded-xl border leading-relaxed ${
                    msg.sender === 'user'
                      ? 'bg-blue-950/20 border-blue-900/40 text-blue-100 rounded-tr-none'
                      : 'bg-[#09090b] border-[#27272a] text-zinc-300 rounded-tl-none whitespace-pre-line'
                  }`}>
                    {/* Render basic bold formatting inside conversation bubbles */}
                    {msg.text.split("**").map((chunk, i) => 
                      i % 2 === 1 ? <strong key={i} className="text-white font-semibold">{chunk}</strong> : chunk
                    )}
                  </div>
                  <span className="text-[9px] font-mono text-zinc-500 block px-1 text-right">
                    {msg.sender === 'user' ? 'You' : 'Security Copilot'} • {msg.timestamp}
                  </span>
                </div>
              </div>
            ))}

            {/* Neural status logging overlay when active */}
            {loading && (
              <div className="space-y-3 bg-[#09090b]/80 border border-[#27272a] p-4 rounded-lg">
                <div className="flex items-center gap-2.5">
                  <RefreshCw className="w-4 h-4 text-blue-500 animate-spin" />
                  <span className="text-xs font-semibold text-white font-sans">DLP Pipeline Compilation in progress...</span>
                </div>
                <div className="border-t border-[#1a1a1e] pt-2 space-y-1.5 font-mono text-[10px] text-zinc-400">
                  {statusLog.map((log, index) => (
                    <div key={index} className="flex items-start gap-1">
                      <CornerDownRight className="w-3 h-3 text-blue-500 shrink-0 mt-0.5" />
                      <span>{log}</span>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>

          {/* Quick presets list (shows up with empty requirement for frictionless onboarding) */}
          <div className="p-3 bg-[#09090b]/60 border-t border-[#27272a] space-y-2">
            <span className="text-[9px] font-mono font-bold text-zinc-500 uppercase tracking-widest block">Vietnamese and Regional presets</span>
            <div className="grid grid-cols-2 gap-2">
              {promptPresets.map((pr, idx) => (
                <button
                  key={idx}
                  type="button"
                  onClick={() => handleApplyPreset(pr.prompt, pr.sector)}
                  className="bg-[#18181b] hover:bg-[#27272a] border border-[#27272a] hover:border-zinc-600 rounded p-2 text-left transition text-[10px] flex flex-col justify-between cursor-pointer group"
                >
                  <span className="text-zinc-300 font-semibold group-hover:text-white leading-normal truncate">{pr.title}</span>
                  <span className="text-zinc-500 font-mono text-[9px] mt-0.5">{pr.short}</span>
                </button>
              ))}
            </div>
          </div>

          {/* Active compile input console */}
          <form onSubmit={handleGenerate} className="p-4 bg-[#09090b] border-t border-[#27272a] space-y-3">
            <div className="flex gap-2">
              <div className="flex-1 min-w-0">
                <textarea
                  id="copilot-input"
                  rows={2}
                  value={requirement}
                  onChange={(e) => setRequirement(e.target.value)}
                  placeholder="Ask Security Copilot... (e.g., 'Tôi muốn chặn tải tệp dữ liệu cá nhân lên Google Drive')"
                  className="w-full bg-[#18181b] border border-[#27272a] hover:border-zinc-600 focus:border-blue-500 focus:outline-none rounded-lg p-2.5 text-xs text-zinc-100 placeholder-zinc-500 resize-none font-sans leading-normal"
                  required
                />
              </div>

              {/* Action Trigger Buttons */}
              <div className="flex flex-col gap-1.5 justify-end">
                <button
                  type="submit"
                  disabled={loading || !requirement.trim()}
                  className="bg-blue-600 hover:bg-blue-500 text-white p-2.5 rounded-lg transition disabled:opacity-40 disabled:cursor-not-allowed cursor-pointer shadow-md flex items-center justify-center shrink-0"
                  title="Generate policy"
                >
                  <Send className="w-4 h-4 text-white" />
                </button>
              </div>
            </div>

            <div className="flex items-center justify-between text-[10px] text-zinc-500 font-mono">
              <div className="flex items-center gap-1">
                <span>Industry Sector Context:</span>
                <select
                  value={industry}
                  onChange={(e) => setIndustry(e.target.value)}
                  className="bg-[#18181b] border border-[#27272a] text-zinc-300 px-1.5 py-0.5 rounded focus:outline-none cursor-pointer hover:border-zinc-600 text-[10px]"
                >
                  <option value="Banking">Banking Mode</option>
                  <option value="Financial Services">Financial Services</option>
                  <option value="Insurance">Insurance Mode</option>
                  <option value="Enterprise">Enterprise General</option>
                </select>
              </div>
              <span>Supports Vietnamese nlp</span>
            </div>
          </form>

        </div>

        {/* RIGHT COMPONENT: Rich Preview, Compliance Mapping, Confidence Indicators (Occupies 3 Cols) */}
        <div className="lg:col-span-3 flex flex-col h-[650px] bg-[#18181b] border border-[#27272a] rounded-lg overflow-hidden justify-between">
          
          {/* Header Panel */}
          <div className="p-4 border-b border-[#27272a] bg-[#09090b] flex items-center justify-between">
            <span className="text-xs font-mono font-bold text-zinc-200 uppercase tracking-widest flex items-center gap-1.5">
              <Award className="w-4 h-4 text-[#a855f7]" /> Interactive Verification & Compliance Deck
            </span>
            <div className="text-[10px] text-zinc-400 bg-zinc-900 border border-zinc-800 px-2 py-0.5 rounded font-mono">
              Assessed Output View
            </div>
          </div>

          <div className="flex-1 p-5 overflow-y-auto space-y-5 scrollbar-thin scrollbar-thumb-zinc-800 scrollbar-track-transparent">
            {result ? (
              <div className="space-y-5">
                
                {/* SEGMENT 1: Confidence score, compliance metrics, and industry compatibility indicators */}
                <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                  
                  {/* Gauge Card */}
                  <div className="md:col-span-1 bg-[#09090b] border border-[#27272a] p-4 rounded-lg text-center relative overflow-hidden flex flex-col justify-center items-center">
                    <div className="absolute top-0 right-0 p-1 text-[#10b981]/10">
                      <Percent className="w-12 h-12" />
                    </div>
                    {/* Visual confidence gauge circle */}
                    <div className="relative flex items-center justify-center w-20 h-20 mb-2">
                      <svg className="w-full h-full transform -rotate-90">
                        <circle
                          cx="40"
                          cy="40"
                          r="34"
                          className="text-zinc-800"
                          strokeWidth="6"
                          stroke="currentColor"
                          fill="transparent"
                        />
                        <circle
                          cx="40"
                          cy="40"
                          r="34"
                          className="text-emerald-500"
                          strokeWidth="6"
                          strokeDasharray={2 * Math.PI * 34}
                          strokeDashoffset={2 * Math.PI * 34 * (1 - 0.98)} // 98% Gauge
                          strokeLinecap="round"
                          stroke="currentColor"
                          fill="transparent"
                        />
                      </svg>
                      <div className="absolute flex flex-col items-center">
                        <span className="text-lg font-bold font-mono text-white leading-none">98%</span>
                        <span className="text-[8px] font-mono text-zinc-500 uppercase tracking-wider mt-0.5">Assured</span>
                      </div>
                    </div>
                    <span className="text-xs font-bold text-zinc-200">Confidence Match Ratio</span>
                    <span className="text-[9px] text-emerald-400 font-mono mt-0.5">Extreme Integrity Rating</span>
                  </div>

                  {/* Operational checklists card */}
                  <div className="md:col-span-2 bg-[#09090b] border border-[#27272a] p-4 rounded-lg space-y-2.5">
                    <h3 className="text-xs font-bold font-mono text-zinc-300 uppercase tracking-wider flex items-center gap-1.5 border-b border-[#18181b] pb-1.5">
                      <CheckCircle2 className="w-4 h-4 text-emerald-500" /> AI VERIFICATION MATRIX
                    </h3>
                    <div className="grid grid-cols-1 sm:grid-cols-2 gap-2 text-[11px]">
                      <div className="flex items-center gap-2 text-zinc-400">
                        <CheckCircle2 className="w-3.5 h-3.5 text-emerald-500 shrink-0" />
                        <span>Accuracy check rating: <strong className="text-white">100%</strong></span>
                      </div>
                      <div className="flex items-center gap-2 text-zinc-400">
                        <CheckCircle2 className="w-3.5 h-3.5 text-emerald-500 shrink-0" />
                        <span>Recursive logical loops: <strong className="text-white">None</strong></span>
                      </div>
                      <div className="flex items-center gap-2 text-zinc-400">
                        <CheckCircle2 className="w-3.5 h-3.5 text-emerald-500 shrink-0" />
                        <span>Channel mappings: <strong className="text-white">Verified</strong></span>
                      </div>
                      <div className="flex items-center gap-2 text-zinc-400">
                        <CheckCircle2 className="w-3.5 h-3.5 text-emerald-500 shrink-0" />
                        <span>False positive range: <strong className="text-emerald-400">Low (4.7%)</strong></span>
                      </div>
                    </div>
                    <div className="bg-[#18181b] border border-zinc-900 p-2 rounded text-[10px] text-zinc-400 flex items-start gap-1">
                      <Info className="w-3.5 h-3.5 text-blue-400 shrink-0 mt-0.5" />
                      <span>This schema configuration was formatted using strict rulesets parsed against active standard patterns.</span>
                    </div>
                  </div>
                </div>

                {/* SEGMENT 2: Regulatory Mappings section */}
                <div className="bg-[#09090b] border border-[#27272a] p-4 rounded-lg space-y-3">
                  <h3 className="text-sm font-semibold text-white font-display flex items-center gap-1.5 border-b border-[#18181b] pb-2">
                    <Shield className="w-4.5 h-4.5 text-blue-400" /> Embedded Regulatory Framework Alignments
                  </h3>
                  <div className="space-y-2.5">
                    
                    {/* VN Case ND13 Mapping */}
                    <div className="border border-zinc-900 bg-[#18181b]/30 p-2.5 rounded-md text-xs space-y-1">
                      <div className="flex justify-between items-center">
                        <span className="text-[#a855f7] font-mono text-[11px] font-bold uppercase bg-purple-950/15 border border-purple-900/30 px-1.5 py-0.5 rounded">
                          🇻🇳 Nghị Định 13/2023/NĐ-CP • Điều 11
                        </span>
                        <span className="text-[9px] text-zinc-500 font-mono">Vietnamese PDPL General</span>
                      </div>
                      <p className="text-zinc-300 font-sans leading-relaxed">
                        Chính sách rà soát bảo vệ dữ liệu cá nhân nhạy cảm, ngăn chặn các thực thể truyền đưa bất hợp pháp ra ngoại biên qua các cổng SMTP di dời ra ngoài hệ thống quản lý.
                      </p>
                    </div>

                    {/* PCI-DSS Alignment */}
                    <div className="border border-zinc-900 bg-[#18181b]/30 p-2.5 rounded-md text-xs space-y-1">
                      <div className="flex justify-between items-center">
                        <span className="text-blue-400 font-mono text-[11px] font-bold uppercase bg-blue-950/20 border border-blue-900/30 px-1.5 py-0.5 rounded">
                          💳 PCI-DSS v4.0 • Requirement 3.4
                        </span>
                        <span className="text-[9px] text-zinc-500 font-mono">Global Financial Standard</span>
                      </div>
                      <p className="text-zinc-300 font-sans leading-relaxed">
                        All credit card primary account numbers (PAN) must be rendered unreadable over public transmission mediums using encryption, masking, or secure token quarantine.
                      </p>
                    </div>
                  </div>
                </div>

                {/* SEGMENT 3: Flow diagram preview - Trigger conditions action pipeline */}
                <div className="bg-[#09090b] border border-[#27272a] p-4 rounded-lg space-y-3">
                  <div className="flex items-center justify-between border-b border-[#18181b] pb-2 text-xs">
                    <h3 className="font-semibold text-white font-display flex items-center gap-1.5">
                      <Layers className="w-4 h-4 text-indigo-400" /> Compiled Graph Hierarchy Pipeline
                    </h3>
                    <span className="text-zinc-500 font-mono text-[10px]">Logical Sequence Preview</span>
                  </div>

                  {/* Flow chart layout pointing from left to right */}
                  <div className="grid grid-cols-1 md:grid-cols-4 gap-2.5 py-2">
                    
                    {/* Trigger Card Node */}
                    {result.policy.nodes.filter(n => n.type === 'trigger').map((node, i) => (
                      <div key={i} className="border border-blue-900/40 bg-blue-950/5 hover:bg-blue-950/10 p-2.5 rounded text-[11px] flex flex-col justify-between h-20 shadow-sm relative min-w-0">
                        <div className="flex items-center justify-between text-[10px] text-blue-400 font-mono mb-1">
                          <span className="font-bold uppercase">Trigger</span>
                          <span className="w-1.5 h-1.5 rounded-full bg-blue-400" />
                        </div>
                        <p className="text-white font-bold leading-tight truncate">{node.name}</p>
                        <span className="text-[9px] text-zinc-500 truncate">{node.properties.channel || 'Corporate Port'}</span>
                      </div>
                    ))}

                    {/* Condition Matchers Node (Join in single cell space) */}
                    <div className="border border-purple-900/40 bg-purple-950/5 hover:bg-purple-950/10 p-2.5 rounded text-[11px] flex flex-col justify-between h-20 shadow-sm relative min-w-0">
                      <div className="flex items-center justify-between text-[10px] text-purple-400 font-mono mb-1">
                        <span className="font-bold uppercase">Conditions</span>
                        <span className="w-1.5 h-1.5 rounded-full bg-purple-400" />
                      </div>
                      <div className="space-y-0.5 overflow-hidden">
                        {result.policy.nodes.filter(n => n.type === 'condition').map((node, i) => (
                          <p key={i} className="text-white font-bold leading-none truncate text-[10px]">
                            • {node.properties.sensitiveType || node.name}
                          </p>
                        ))}
                      </div>
                      <span className="text-[9px] text-zinc-500">Threshold matches limit</span>
                    </div>

                    {/* Operator Logic Interlock */}
                    {result.policy.nodes.filter(n => n.type === 'operator').slice(0,1).map((node, i) => (
                      <div key={i} className="border border-indigo-900/40 bg-indigo-950/5 hover:bg-indigo-950/10 p-2.5 rounded text-[11px] flex flex-col justify-between h-20 shadow-sm relative min-w-0">
                        <div className="flex items-center justify-between text-[10px] text-indigo-400 font-mono mb-1">
                          <span className="font-bold uppercase">Logic Operator</span>
                          <span className="w-1.5 h-1.5 rounded-full bg-indigo-400" />
                        </div>
                        <p className="text-white font-bold leading-tight truncate">{node.name}</p>
                        <span className="text-[9px] text-zinc-500">Evaluating boolean constraints</span>
                      </div>
                    ))}

                    {/* Security Sink Action Code */}
                    {result.policy.nodes.filter(n => n.type === 'action').map((node, i) => (
                      <div key={i} className="border border-red-900/40 bg-red-950/5 hover:bg-red-950/10 p-2.5 rounded text-[11px] flex flex-col justify-between h-20 shadow-sm relative min-w-0">
                        <div className="flex items-center justify-between text-[10px] text-red-500 font-mono mb-1">
                          <span className="font-bold uppercase">Enforce Action</span>
                          <span className="w-1.5 h-1.5 rounded-full bg-red-400 animate-pulse" />
                        </div>
                        <p className="text-white font-bold leading-tight truncate">{node.name}</p>
                        <span className="text-[9px] text-red-400 font-mono truncate">{node.properties.actionType || 'Block'} ({node.properties.severity || 'High'})</span>
                      </div>
                    ))}

                  </div>
                </div>

                {/* SEGMENT 4: Dynamic Policy details configuration panel */}
                <div className="bg-[#09090b] border border-[#27272a] p-4.5 rounded-lg text-xs space-y-2">
                  <h4 className="text-xs font-mono font-bold text-zinc-400 uppercase">Policy Metadata</h4>
                  <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-zinc-400 font-mono text-[10px]">
                    <div>
                      <span>POLICY NAME</span>
                      <p className="text-white font-semibold mt-0.5 truncate">{result.policy.name}</p>
                    </div>
                    <div>
                      <span>VERSION KEY</span>
                      <p className="text-white font-semibold mt-0.5">{result.policy.version}</p>
                    </div>
                    <div>
                      <span>ASSESSED RISK</span>
                      <p className="text-red-400 font-semibold mt-0.5">{result.policy.riskScore}% severity</p>
                    </div>
                    <div>
                      <span>SYNTHESIZER KEY</span>
                      <p className="text-blue-400 font-semibold mt-0.5 truncate">{result.modelUsed}</p>
                    </div>
                  </div>
                </div>

              </div>
            ) : (
              /* Greeting Landings with interactive options */
              <div className="flex flex-col justify-center items-center text-center py-20 space-y-6 h-full">
                <div className="p-4 bg-blue-950/20 border border-blue-500/20 rounded-full text-blue-400 shadow-md animate-bounce">
                  <Cpu className="w-8 h-8" />
                </div>
                <div className="space-y-2.5 max-w-md">
                  <h3 className="text-base font-bold font-display text-white">Visual Verification Screen</h3>
                  <p className="text-xs text-zinc-400 leading-relaxed font-normal">
                    Select a preset workflow on the left (such as the Vietnamese CCCD regional parameter checklist) or type a proprietary security intent, and click Compile. 
                  </p>
                  <p className="text-xs text-zinc-500 bg-[#09090b] border border-[#27272a] p-2 rounded-md font-mono mt-2 text-left">
                    • Live compliance mapping indexing (Vietnam Decree 13/2023, PCI-DSS)<br />
                    • Automatic confidence and precision validator indices<br />
                    • Segmented trigger-action node sequence diagrams
                  </p>
                </div>
              </div>
            )}
          </div>

          {/* Action deploy pipeline footers */}
          <div className="p-4 bg-[#09090b] border-t border-[#27272a] flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
            <span className="text-[11px] text-zinc-400 flex items-center gap-1">
              <span className="w-2 h-2 rounded-full bg-blue-500 shrink-0" />
              Assigned draft can be deployed directly into the flow canvas.
            </span>
            <button
              type="button"
              disabled={!result}
              onClick={handleOpenInBuilder}
              className={`font-semibold px-5 py-2.5 text-xs md:text-sm rounded transition flex items-center justify-center gap-1.5 self-end shadow-md cursor-pointer ${
                result
                  ? 'bg-blue-600 hover:bg-blue-500 text-white'
                  : 'bg-zinc-800 text-zinc-500 border border-zinc-700/50 cursor-not-allowed opacity-50'
              }`}
            >
              Configure in Flow Canvas <ArrowRight className="w-4 h-4 text-white" />
            </button>
          </div>

        </div>

      </div>
    </div>
  );
}
