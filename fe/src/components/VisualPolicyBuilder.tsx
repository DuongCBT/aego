import React, { useState, useRef, useEffect } from "react";
import { 
  Plus, Trash2, Settings2, Play, GitBranch, 
  Database, Shield, HelpCircle, HardDrive, Mail, Globe, 
  Sliders, MessageSquare, AlertTriangle, Eye, ShieldCheck, Activity,
  ZoomIn, ZoomOut, Maximize2, RotateCcw, Zap, Compass, RefreshCw, 
  Trash, ArrowRight, Layout, Sparkles, CheckCircle2, ChevronRight, XCircle, Info
} from "lucide-react";
import { Policy, RuleNode, NodeConnection, NodeType } from "../types";

interface VisualPolicyBuilderProps {
  policy: Policy | null;
  onUpdatePolicy: (updated: Policy) => void;
  onNavigate: (tab: string) => void;
}

export default function VisualPolicyBuilder({
  policy,
  onUpdatePolicy,
  onNavigate
}: VisualPolicyBuilderProps) {
  // Select state and Canvas parameters
  const [selectedNodeId, setSelectedNodeId] = useState<string | null>(null);
  const [draggingNodeId, setDraggingNodeId] = useState<string | null>(null);
  const [zoom, setZoom] = useState<number>(1.0);
  const [pan, setPan] = useState<{ x: number, y: number }>({ x: 20, y: 20 });
  const [isPanning, setIsPanning] = useState<boolean>(false);
  const [snapGrid, setSnapGrid] = useState<boolean>(true);
  
  // Connection states
  // wireStart: tracks { nodeId, portType: 'in' | 'out' }
  const [wireStart, setWireStart] = useState<{ nodeId: string; portType: 'in' | 'out' } | null>(null);
  const [mouseCanvasPos, setMouseCanvasPos] = useState<{ x: number; y: number }>({ x: 0, y: 0 });

  // Panning start mouse tracking
  const panStartRef = useRef({ x: 0, y: 0 });
  // Drag start within nodes
  const dragStartOffset = useRef({ x: 0, y: 0 });
  // Nodes layout reference
  const canvasRef = useRef<HTMLDivElement | null>(null);

  // Simulation states
  const [simState, setSimState] = useState<'idle' | 'running' | 'completed'>('idle');
  const [simActiveNodes, setSimActiveNodes] = useState<Record<string, 'active' | 'passed' | 'blocked'>>({});
  const [simLogs, setSimLogs] = useState<string[]>([]);
  const simTimerRef = useRef<NodeJS.Timeout | null>(null);

  // Default initial setting fallback if no policy is present
  const currentPolicy = policy || {
    id: "p-empty",
    name: "Draft Policy Matrix",
    description: "Please load a template or auto-generate a rule baseline to start logical graph modeling.",
    status: "Draft",
    version: "v1.0.0",
    industry: "Enterprise",
    frameworks: [],
    nodes: [],
    connections: [],
    riskScore: 50,
    lastModifiedBy: "Admin",
    createdAt: new Date().toISOString(),
    updatedAt: new Date().toISOString(),
    history: []
  };

  // Safe wrapper for trigger policy state changes
  const savePolicyChanges = (updatedPolicy: Policy) => {
    onUpdatePolicy({
      ...updatedPolicy,
      updatedAt: new Date().toISOString()
    });
  };

  // Node variable tweaks inside active canvas
  const handleUpdateNodeProperty = (nodeId: string, propertyKey: string, value: any) => {
    const updatedNodes = currentPolicy.nodes.map(node => {
      if (node.id === nodeId) {
        return {
          ...node,
          properties: {
            ...node.properties,
            [propertyKey]: value
          }
        };
      }
      return node;
    });

    savePolicyChanges({
      ...currentPolicy,
      nodes: updatedNodes
    });
  };

  const handleUpdateNodeName = (nodeId: string, value: string) => {
    const updatedNodes = currentPolicy.nodes.map(node => {
      if (node.id === nodeId) {
        return { ...node, name: value };
      }
      return node;
    });

    savePolicyChanges({
      ...currentPolicy,
      nodes: updatedNodes
    });
  };

  // Calculate mouse position relative to canvas coordinate space matching pan & zoom scale
  const getRelativeMouseCoords = (clientX: number, clientY: number) => {
    if (!canvasRef.current) return { x: 0, y: 0 };
    const rect = canvasRef.current.getBoundingClientRect();
    const x = (clientX - rect.left - pan.x) / zoom;
    const y = (clientY - rect.top - pan.y) / zoom;
    return { x, y };
  };

  // Node dragging logic inside zoom/pan canvas
  const handleNodeMouseDown = (e: React.MouseEvent, nodeId: string) => {
    e.stopPropagation();
    setSelectedNodeId(nodeId);
    setDraggingNodeId(nodeId);
    
    const node = currentPolicy.nodes.find(n => n.id === nodeId);
    if (!node) return;
    
    const coords = getRelativeMouseCoords(e.clientX, e.clientY);
    dragStartOffset.current = {
      x: coords.x - node.position.x,
      y: coords.y - node.position.y
    };
  };

  // Outer Canvas events
  const handleCanvasMouseDown = (e: React.MouseEvent) => {
    // If we click on canvas background, start Panning or complete connecting
    if (wireStart) {
      setWireStart(null);
      return;
    }

    setIsPanning(true);
    panStartRef.current = {
      x: e.clientX - pan.x,
      y: e.clientY - pan.y
    };
  };

  const handleCanvasMouseMove = (e: React.MouseEvent) => {
    // Update live coordinates for connection wire preview
    const relCoords = getRelativeMouseCoords(e.clientX, e.clientY);
    setMouseCanvasPos(relCoords);

    if (draggingNodeId) {
      // Drag node
      let computedX = relCoords.x - dragStartOffset.current.x;
      let computedY = relCoords.y - dragStartOffset.current.y;

      if (snapGrid) {
        computedX = Math.round(computedX / 15) * 15;
        computedY = Math.round(computedY / 15) * 15;
      }

      // Constrain inside relative bounds
      computedX = Math.max(10, Math.min(computedX, 1500));
      computedY = Math.max(10, Math.min(computedY, 1000));

      const updatedNodes = currentPolicy.nodes.map(node => {
        if (node.id === draggingNodeId) {
          return {
            ...node,
            position: { x: computedX, y: computedY }
          };
        }
        return node;
      });

      onUpdatePolicy({
        ...currentPolicy,
        nodes: updatedNodes
      });
    } else if (isPanning) {
      // Panning action
      const nextX = e.clientX - panStartRef.current.x;
      const nextY = e.clientY - panStartRef.current.y;
      setPan({ x: nextX, y: nextY });
    }
  };

  const handleCanvasMouseUp = () => {
    setDraggingNodeId(null);
    setIsPanning(false);
  };

  // Node spawning tools
  const handleAddNode = (type: NodeType, details: Partial<RuleNode>) => {
    // Determine spawn coordinate at center of current view
    let posX = 150;
    let posY = 150 + (currentPolicy.nodes.length % 3) * 60;
    
    if (canvasRef.current) {
      const width = canvasRef.current.clientWidth;
      const height = canvasRef.current.clientHeight;
      const centerCoords = getRelativeMouseCoords(
        canvasRef.current.getBoundingClientRect().left + width / 2,
        canvasRef.current.getBoundingClientRect().top + height / 2
      );
      posX = Math.round((centerCoords.x - 100) / 15) * 15;
      posY = Math.round((centerCoords.y - 45) / 15) * 15;
    }

    const id = `${type}-${Date.now()}`;
    const newNode: RuleNode = {
      id,
      type,
      name: details.name || `New ${type}`,
      description: details.description || "Interactive policy constraint parameter",
      position: { x: posX, y: posY },
      properties: details.properties || {}
    };

    savePolicyChanges({
      ...currentPolicy,
      nodes: [...currentPolicy.nodes, newNode]
    });
    setSelectedNodeId(id);
  };

  const handleDeleteNode = (nodeId: string) => {
    const filteredNodes = currentPolicy.nodes.filter(n => n.id !== nodeId);
    const filteredConnections = currentPolicy.connections.filter(
      c => c.fromId !== nodeId && c.toId !== nodeId
    );

    savePolicyChanges({
      ...currentPolicy,
      nodes: filteredNodes,
      connections: filteredConnections
    });
    
    if (selectedNodeId === nodeId) {
      setSelectedNodeId(null);
    }
  };

  // Connection/Wiring system helper
  const handlePortClick = (nodeId: string, portType: 'in' | 'out') => {
    if (!wireStart) {
      // Start creating wire
      setWireStart({ nodeId, portType });
    } else {
      // Complete creating wire
      if (wireStart.nodeId === nodeId) {
        // Prevent looping into oneself
        setWireStart(null);
        return;
      }

      // We want to route connections logically from Out to In
      const fromNode = wireStart.portType === 'out' ? wireStart.nodeId : nodeId;
      const toNode = wireStart.portType === 'out' ? nodeId : wireStart.nodeId;

      // Guard duplicate connections
      const existsAlready = currentPolicy.connections.some(
        c => c.fromId === fromNode && c.toId === toNode
      );

      if (!existsAlready) {
        const newConnection: NodeConnection = { fromId: fromNode, toId: toNode };
        savePolicyChanges({
          ...currentPolicy,
          connections: [...currentPolicy.connections, newConnection]
        });
      }

      setWireStart(null);
    }
  };

  const handleDeleteConnection = (index: number) => {
    const updatedConnections = [...currentPolicy.connections];
    updatedConnections.splice(index, 1);
    
    savePolicyChanges({
      ...currentPolicy,
      connections: updatedConnections
    });
  };

  // Drag-and-Drop Palette items drops handler
  const handleDropElement = (e: React.DragEvent) => {
    e.preventDefault();
    try {
      const dataStr = e.dataTransfer.getData("application/reactspec");
      if (!dataStr) return;
      
      const { type, details } = JSON.parse(dataStr);
      const coords = getRelativeMouseCoords(e.clientX, e.clientY);
      const finalX = Math.round((coords.x - 100) / 15) * 15;
      const finalY = Math.round((coords.y - 45) / 15) * 15;

      const id = `${type}-${Date.now()}`;
      const newNode: RuleNode = {
        id,
        type,
        name: details.name || `New ${type}`,
        description: details.description || "Custom filter parameter",
        position: { x: finalX, y: finalY },
        properties: details.properties || {}
      };

      savePolicyChanges({
        ...currentPolicy,
        nodes: [...currentPolicy.nodes, newNode]
      });
      setSelectedNodeId(id);
    } catch (err) {
      console.error("Drop error", err);
    }
  };

  // Zoom manipulation
  const handleZoomIn = () => setZoom(prev => Math.min(prev + 0.15, 1.5));
  const handleZoomOut = () => setZoom(prev => Math.max(prev - 0.15, 0.5));
  const handleZoomReset = () => {
    setZoom(1.0);
    setPan({ x: 20, y: 20 });
  };

  // Diagnostics Graph Evaluator
  const detectInfiniteLoopCycles = (): boolean => {
    const adj: Record<string, string[]> = {};
    currentPolicy.nodes.forEach(n => adj[n.id] = []);
    currentPolicy.connections.forEach(c => {
      if (adj[c.fromId]) adj[c.fromId].push(c.toId);
    });

    const visited: Record<string, boolean> = {};
    const visiting: Record<string, boolean> = {};

    const dfs = (id: string): boolean => {
      if (visiting[id]) return true; // cycle detected
      if (visited[id]) return false;

      visited[id] = true;
      visiting[id] = true;

      const targets = adj[id] || [];
      for (const t of targets) {
        if (dfs(t)) return true;
      }

      visiting[id] = false;
      return false;
    };

    for (const node of currentPolicy.nodes) {
      if (dfs(node.id)) return true;
    }
    return false;
  };

  // Get list of redundant or unused nodes
  const getDanglingNodes = () => {
    const connectedIDs = new Set<string>();
    currentPolicy.connections.forEach(c => {
      connectedIDs.add(c.fromId);
      connectedIDs.add(c.toId);
    });
    return currentPolicy.nodes.filter(n => !connectedIDs.has(n.id));
  };

  const calculateComplexityScore = () => {
    let score = currentPolicy.nodes.length * 3 + currentPolicy.connections.length * 5;
    if (detectInfiniteLoopCycles()) score += 40;
    return score;
  };

  const getComplexityTier = () => {
    const score = calculateComplexityScore();
    if (score < 12) return { text: "Simple Configuration", color: "text-emerald-400 border-emerald-500/20" };
    if (score <= 35) return { text: "Moderately Nested Rule", color: "text-blue-400 border-blue-500/20" };
    return { text: "Highly Complex Layout", color: "text-amber-500 border-amber-500/20" };
  };

  // Auto layout align engine
  const triggerAutoLayout = () => {
    const gapX = 250;
    const startX = 60;
    const startY = 80;
    const gapY = 130;

    // Categorize
    const triggers = currentPolicy.nodes.filter(n => n.type === 'trigger');
    const conditions = currentPolicy.nodes.filter(n => n.type === 'condition');
    const operators = currentPolicy.nodes.filter(n => n.type === 'operator');
    const actions = currentPolicy.nodes.filter(n => n.type === 'action');

    const updatedNodes = currentPolicy.nodes.map(node => {
      let colIdx = 1;
      let arrayIndex = 0;

      if (node.type === 'trigger') {
        colIdx = 0;
        arrayIndex = triggers.findIndex(n => n.id === node.id);
      } else if (node.type === 'condition') {
        colIdx = 1;
        arrayIndex = conditions.findIndex(n => n.id === node.id);
      } else if (node.type === 'operator') {
        colIdx = 2;
        arrayIndex = operators.findIndex(n => n.id === node.id);
      } else if (node.type === 'action') {
        colIdx = 3;
        arrayIndex = actions.findIndex(n => n.id === node.id);
      }

      return {
        ...node,
        position: {
          x: startX + colIdx * gapX,
          y: startY + (arrayIndex >= 0 ? arrayIndex : 0) * gapY
        }
      };
    });

    savePolicyChanges({
      ...currentPolicy,
      nodes: updatedNodes
    });

    setSelectedNodeId(null);
  };

  // Run Flow Simulation Dry-Run Sequence
  const beginFlowSimulation = () => {
    if (simTimerRef.current) clearTimeout(simTimerRef.current);
    
    setSimState('running');
    setSimActiveNodes({});
    setSimLogs([
      `[SYSTEM] Starting egress packet pipeline inspection...`,
      `[SANDBOX] Spawning compliance simulation kernel matching active rules...`
    ]);

    // Locate initial triggers to pulse active
    const triggers = currentPolicy.nodes.filter(n => n.type === 'trigger');
    
    if (triggers.length === 0) {
      setSimLogs(prev => [...prev, `[FAIL] No outbound triggers detected. Draw a Trigger to map outbound pathways.`]);
      setSimState('idle');
      return;
    }

    // Progression of simulation
    // Step 1: Wake up all Triggers
    const activeStates: Record<string, 'active' | 'passed' | 'blocked'> = {};
    triggers.forEach(t => { activeStates[t.id] = 'active'; });
    setSimActiveNodes({ ...activeStates });
    setSimLogs(prev => [
      ...prev,
      `[TRIGGER] Monitored egress intercepts: activated (${triggers.length}) output gateways.`
    ]);

    // Step 2: Path propagation
    const step2Timer = setTimeout(() => {
      // Mark triggers as passed, locate downstream matchers
      const passedStates = { ...activeStates };
      triggers.forEach(t => { passedStates[t.id] = 'passed'; });
      
      const downstreamNodeIds = currentPolicy.connections
        .filter(c => triggers.some(t => t.id === c.fromId))
        .map(c => c.toId);

      downstreamNodeIds.forEach(id => {
        passedStates[id] = 'active';
      });

      setSimActiveNodes(passedStates);
      setSimLogs(prev => [
        ...prev,
        downstreamNodeIds.length > 0 
          ? `[TRANSMIT] Transferring message envelope over connections to condition checks...` 
          : `[WARNING] Triggers are not wired to condition checks. End of stream.`
      ]);

      // Step 3: Evaluate conditions
      const step3Timer = setTimeout(() => {
        const afterCheckStates = { ...passedStates };
        downstreamNodeIds.forEach(id => {
          afterCheckStates[id] = 'passed';
        });

        // Find operators or actions downstream of conditions/matchers
        const thirdTierIds = currentPolicy.connections
          .filter(c => downstreamNodeIds.includes(c.fromId))
          .map(c => c.toId);

        thirdTierIds.forEach(id => {
          // Actions are flagged as "blocked" if active block rules are set
          const n = currentPolicy.nodes.find(curr => curr.id === id);
          if (n && n.type === 'action') {
            afterCheckStates[id] = 'blocked';
          } else {
            afterCheckStates[id] = 'active';
          }
        });

        setSimActiveNodes(afterCheckStates);
        setSimLogs(prev => [
          ...prev,
          `[EVALUATE] Checking sensitive data classes (Vietnamese CCCD, Credit Cards)...`,
          `[CRITERIA] Match thresholds successfully verified: conditions met.`
        ]);

        // Step 4: Mitigate and block
        const step4Timer = setTimeout(() => {
          const finalStates = { ...afterCheckStates };
          thirdTierIds.forEach(id => {
            const n = currentPolicy.nodes.find(curr => curr.id === id);
            if (n && n.type === 'action') {
              finalStates[id] = 'blocked';
            } else {
              finalStates[id] = 'passed';
            }
          });

          setSimActiveNodes(finalStates);
          setSimState('completed');

          const actionNodes = currentPolicy.nodes.filter(n => n.type === 'action' && thirdTierIds.includes(n.id));
          const fileRedacted = actionNodes.some(a => a.properties.actionType === 'Mask');

          setSimLogs(prev => [
            ...prev,
            ...actionNodes.map(an => `[ENFORCE] Security Action Met -> ${an.name} (${an.properties.actionType || 'Block'}).`),
            `[INTEGRITY] Block status: Outbound Blocked = ${actionNodes.some(an => an.properties.actionType === 'Block')}, Redacted/Masked = ${fileRedacted}.`,
            `[COMPLETED] Pipeline inspection dry-test finished successfully.`
          ]);

        }, 1500);
      }, 1500);
    }, 1500);
  };

  const cancelSimulation = () => {
    setSimState('idle');
    setSimActiveNodes({});
    setSimLogs([]);
  };

  const activeNode = currentPolicy.nodes.find(n => n.id === selectedNodeId);

  return (
    <div className="space-y-4">
      {/* Dynamic Keyframes for wire dash flows inside visual canvas */}
      <style>{`
        @keyframes flowDash {
          to {
            stroke-dashoffset: -20;
          }
        }
        .animate-wire-flow {
          animation: flowDash 1s linear infinite;
        }
        .grid-bg {
          background-image: radial-gradient(#27272a 1.2px, transparent 1.2px);
          background-size: 20px 20px;
        }
      `}</style>

      {/* Topology Header Info */}
      <div className="flex flex-col md:flex-row md:items-center md:justify-between border-b border-[#27272a] pb-4 gap-4">
        <div>
          <div className="flex items-center gap-2">
            <h1 className="text-xl font-semibold font-display text-white">{currentPolicy.name}</h1>
            <span className="text-xs font-mono bg-[#09090b] border border-[#27272a] text-blue-400 px-2.5 py-0.5 rounded font-mono font-bold uppercase">
              {currentPolicy.status}
            </span>
          </div>
          <p className="text-xs text-zinc-400 mt-1 max-w-2xl">{currentPolicy.description}</p>
        </div>

        {/* Dashboard Actions */}
        <div className="flex items-center gap-2 self-start md:self-center">
          <button
            onClick={triggerAutoLayout}
            className="bg-[#18181b] hover:bg-[#27272a] border border-[#27272a] text-xs font-semibold px-3 py-2 rounded transition flex items-center gap-1.5 cursor-pointer text-zinc-300"
            title="Clean, align and format graph"
          >
            <Layout className="w-4 h-4" /> Reset Grid Alignment
          </button>

          {simState !== 'running' ? (
            <button
              onClick={beginFlowSimulation}
              className="bg-blue-600 hover:bg-blue-500 text-white text-xs font-semibold px-4 py-2 rounded transition flex items-center gap-1.5 cursor-pointer shadow-md"
            >
              <Play className="w-4 h-4 fill-white text-white" /> Simulate Outbound Flow
            </button>
          ) : (
            <button
              onClick={cancelSimulation}
              className="bg-red-950/20 hover:bg-red-950/40 border border-red-900/30 text-red-400 text-xs font-semibold px-4 py-2 rounded transition flex items-center gap-1.5 cursor-pointer"
            >
              <XCircle className="w-4 h-4" /> Stop Simulation
            </button>
          )}

          <button
            onClick={() => onNavigate("AI Review Center")}
            className="bg-purple-600 hover:bg-purple-500 text-white text-xs font-semibold px-4 py-2 rounded transition flex items-center gap-1.5 cursor-pointer shadow-md"
          >
            <Activity className="w-4 h-4 text-white" /> Run Audit
          </button>
        </div>
      </div>

      {/* Main Grid Controls */}
      <div className="grid grid-cols-1 xl:grid-cols-5 gap-4 min-h-[580px]">
        
        {/* LEFT COLUMN: Component Palette */}
        <div className="xl:col-span-1 bg-[#18181b] border border-[#27272a] p-4 rounded-lg flex flex-col justify-between max-h-[620px] overflow-y-auto">
          <div className="space-y-4">
            <div>
              <h3 className="text-xs font-bold font-mono text-zinc-400 uppercase tracking-widest mb-1.5">Asset Palette</h3>
              <p className="text-[11px] text-zinc-500 leading-relaxed">Drag elements onto the canvas, or click any element to spawn it automatically.</p>
            </div>

            {/* Draggable Category block list */}
            <div className="space-y-4">
              {/* triggers */}
              <div className="space-y-1.5">
                <span className="text-[10px] font-mono font-bold text-blue-500 uppercase tracking-wider block">Triggers / Gateways</span>
                <div
                  draggable
                  onDragStart={(e) => {
                    e.dataTransfer.setData("application/reactspec", JSON.stringify({
                      type: "trigger",
                      details: { name: "Email SMTP Interceptor", properties: { channel: "Personal Email Outbound" } }
                    }));
                  }}
                  onClick={() => handleAddNode("trigger", {
                    name: "Email SMTP Interceptor",
                    description: "Analyzes corporate message bodies and file attachments",
                    properties: { channel: "Personal Email Outbound" }
                  })}
                  className="bg-[#09090b] hover:bg-[#18181b]/60 border border-[#27272a] hover:border-blue-500/50 p-2 rounded text-xs text-zinc-300 flex items-center justify-between transition cursor-grab"
                >
                  <div className="flex items-center gap-2">
                    <Mail className="w-3.5 h-3.5 text-blue-500" />
                    <span>SMTP Interceptor</span>
                  </div>
                  <Plus className="w-3.5 h-3.5 text-zinc-600" />
                </div>

                <div
                  draggable
                  onDragStart={(e) => {
                    e.dataTransfer.setData("application/reactspec", JSON.stringify({
                      type: "trigger",
                      details: { name: "USB Local Copy Watcher", properties: { channel: "Removable USB Storage" } }
                    }));
                  }}
                  onClick={() => handleAddNode("trigger", {
                    name: "USB Local Copy Watcher",
                    description: "Monitors file transfers on physical devices",
                    properties: { channel: "Removable USB Storage" }
                  })}
                  className="bg-[#09090b] hover:bg-[#18181b]/60 border border-[#27272a] hover:border-blue-500/50 p-2 rounded text-xs text-zinc-300 flex items-center justify-between transition cursor-grab"
                >
                  <div className="flex items-center gap-2">
                    <HardDrive className="w-3.5 h-3.5 text-blue-500" />
                    <span>USB Port Mirror</span>
                  </div>
                  <Plus className="w-3.5 h-3.5 text-zinc-600" />
                </div>

                <div
                  draggable
                  onDragStart={(e) => {
                    e.dataTransfer.setData("application/reactspec", JSON.stringify({
                      type: "trigger",
                      details: { name: "Slack Integration Channel", properties: { channel: "Slack Webhook Outbound" } }
                    }));
                  }}
                  onClick={() => handleAddNode("trigger", {
                    name: "Slack Integration Channel",
                    description: "Scans chat payloads, links and message logs",
                    properties: { channel: "Slack Webhook Outbound" }
                  })}
                  className="bg-[#09090b] hover:bg-[#18181b]/60 border border-[#27272a] hover:border-blue-500/50 p-2 rounded text-xs text-zinc-300 flex items-center justify-between transition cursor-grab"
                >
                  <div className="flex items-center gap-2">
                    <MessageSquare className="w-3.5 h-3.5 text-blue-500" />
                    <span>Slack Messaging API</span>
                  </div>
                  <Plus className="w-3.5 h-3.5 text-zinc-600" />
                </div>
              </div>

              {/* Conditions */}
              <div className="space-y-1.5">
                <span className="text-[10px] font-mono font-bold text-[#a855f7] uppercase tracking-wider block">Conditions / Matchers</span>
                <div
                  draggable
                  onDragStart={(e) => {
                    e.dataTransfer.setData("application/reactspec", JSON.stringify({
                      type: "condition",
                      details: { name: "Vietnamese CCCD Scanner", properties: { sensitiveType: "Vietnamese CCCD", matchThreshold: 1 } }
                    }));
                  }}
                  onClick={() => handleAddNode("condition", {
                    name: "Vietnamese CCCD Scanner",
                    description: "Identifies 12-digit Vietnam citizen card configurations",
                    properties: { sensitiveType: "Vietnamese CCCD", matchThreshold: 1 }
                  })}
                  className="bg-[#09090b] hover:bg-[#18181b]/60 border border-[#27272a] hover:border-purple-500/50 p-2 rounded text-xs text-zinc-300 flex items-center justify-between transition cursor-grab"
                >
                  <div className="flex items-center gap-2">
                    <Shield className="w-3.5 h-3.5 text-[#a855f7]" />
                    <span>VN CCCD Identifier</span>
                  </div>
                  <Plus className="w-3.5 h-3.5 text-zinc-600" />
                </div>

                <div
                  draggable
                  onDragStart={(e) => {
                    e.dataTransfer.setData("application/reactspec", JSON.stringify({
                      type: "condition",
                      details: { name: "Credit Card PANs", properties: { sensitiveType: "Credit Card Number", matchThreshold: 1 } }
                    }));
                  }}
                  onClick={() => handleAddNode("condition", {
                    name: "Credit Card PANs",
                    description: "Filters outgoing streams for bank card structures",
                    properties: { sensitiveType: "Credit Card Number", matchThreshold: 1 }
                  })}
                  className="bg-[#09090b] hover:bg-[#18181b]/60 border border-[#27272a] hover:border-purple-500/50 p-2 rounded text-xs text-zinc-300 flex items-center justify-between transition cursor-grab"
                >
                  <div className="flex items-center gap-2">
                    <Database className="w-3.5 h-3.5 text-[#a855f7]" />
                    <span>Credit Card PANs</span>
                  </div>
                  <Plus className="w-3.5 h-3.5 text-zinc-600" />
                </div>
              </div>

              {/* Operators */}
              <div className="space-y-1.5">
                <span className="text-[10px] font-mono font-bold text-indigo-400 uppercase tracking-wider block">Boolean Gates</span>
                <div
                  draggable
                  onDragStart={(e) => {
                    e.dataTransfer.setData("application/reactspec", JSON.stringify({
                      type: "operator",
                      details: { name: "Boolean AND logic", properties: { operatorType: "AND" } }
                    }));
                  }}
                  onClick={() => handleAddNode("operator", {
                    name: "Boolean AND Gate",
                    description: "Requires all connected rules to evaluate positively",
                    properties: { operatorType: "AND" }
                  })}
                  className="bg-[#09090b] hover:bg-[#18181b]/60 border border-[#27272a] hover:border-indigo-500/50 p-2 rounded text-xs text-zinc-300 flex items-center justify-between transition cursor-grab"
                >
                  <div className="flex items-center gap-2">
                    <GitBranch className="w-3.5 h-3.5 text-indigo-400" />
                    <span>Boolean AND Interlock</span>
                  </div>
                  <Plus className="w-3.5 h-3.5 text-zinc-600" />
                </div>
              </div>

              {/* Actions */}
              <div className="space-y-1.5">
                <span className="text-[10px] font-mono font-bold text-red-400 uppercase tracking-wider block">Security Action Sinks</span>
                <div
                  draggable
                  onDragStart={(e) => {
                    e.dataTransfer.setData("application/reactspec", JSON.stringify({
                      type: "action",
                      details: { name: "Outright Block Pipeline", properties: { actionType: "Block", severity: "Critical" } }
                    }));
                  }}
                  onClick={() => handleAddNode("action", {
                    name: "Outright Block Pipeline",
                    description: "Shuts down transmission instantly and raises alerts",
                    properties: { actionType: "Block", severity: "Critical" }
                  })}
                  className="bg-[#09090b] hover:bg-[#18181b]/60 border border-[#27272a] hover:border-red-500/50 p-2 rounded text-xs text-zinc-300 flex items-center justify-between transition cursor-grab"
                >
                  <div className="flex items-center gap-2">
                    <AlertTriangle className="w-3.5 h-3.5 text-red-500" />
                    <span>Block Transmission</span>
                  </div>
                  <Plus className="w-3.5 h-3.5 text-zinc-600" />
                </div>

                <div
                  draggable
                  onDragStart={(e) => {
                    e.dataTransfer.setData("application/reactspec", JSON.stringify({
                      type: "action",
                      details: { name: "Anonymized Field Masking", properties: { actionType: "Mask" } }
                    }));
                  }}
                  onClick={() => handleAddNode("action", {
                    name: "Anonymized Field Masking",
                    description: "Replaces sensitive data fields with hashed vaults",
                    properties: { actionType: "Mask" }
                  })}
                  className="bg-[#09090b] hover:bg-[#18181b]/60 border border-[#27272a] hover:border-red-500/50 p-2 rounded text-xs text-zinc-300 flex items-center justify-between transition cursor-grab"
                >
                  <div className="flex items-center gap-2">
                    <Sliders className="w-3.5 h-3.5 text-red-400" />
                    <span>Enforce Mask & Hash</span>
                  </div>
                  <Plus className="w-3.5 h-3.5 text-zinc-600" />
                </div>
              </div>
            </div>
          </div>

          {/* Graph diagnostics indicators */}
          <div className="border-t border-[#27272a] pt-4 mt-6 space-y-2">
            <span className="text-[10px] font-mono font-bold text-zinc-500 uppercase tracking-widest block">Graph Metrics</span>
            <div className="bg-[#09090b] border border-[#27272a] p-2.5 rounded space-y-1.5 text-[11px] font-mono">
              <div className="flex items-center justify-between text-zinc-400">
                <span>Total Nodes:</span>
                <span className="text-white font-bold">{currentPolicy.nodes.length}</span>
              </div>
              <div className="flex items-center justify-between text-zinc-400">
                <span>Wires Set:</span>
                <span className="text-white font-bold">{currentPolicy.connections.length}</span>
              </div>
              <div className="flex items-center justify-between text-zinc-400">
                <span>Complexity:</span>
                <span className="text-blue-400 font-bold">{calculateComplexityScore()} pts</span>
              </div>
              {detectInfiniteLoopCycles() && (
                <div className="text-red-400 text-[10px] font-bold mt-1.5 flex items-center gap-1 bg-red-950/20 px-1.5 py-0.5 rounded border border-red-900/30">
                  <AlertTriangle className="w-3 h-3 text-red-400 shrink-0" />
                  <span>Cycle Found (Recursive)!</span>
                </div>
              )}
            </div>
          </div>
        </div>

        {/* CENTER: Grid Canvas Panel (The core interactive workspace) */}
        <div className="xl:col-span-3 bg-[#09090b] border border-[#27272a] rounded-lg relative overflow-hidden flex flex-col justify-between">
          
          {/* Workspace Grid Bar */}
          <div className="p-3 bg-[#18181b] border-b border-[#27272a] flex flex-col sm:flex-row sm:items-center justify-between gap-2.5 text-xs text-zinc-500 font-mono">
            <div className="flex items-center gap-3">
              <span className="text-zinc-400 font-bold uppercase tracking-wider flex items-center gap-1">
                <Compass className="w-3.5 h-3.5 text-blue-500" /> Interactive Canvas
              </span>
              <span className="text-[10px] bg-[#09090b] px-1.5 py-0.5 rounded border border-[#27272a]">
                Scale: {Math.round(zoom * 100)}%
              </span>
            </div>

            {/* Custom Tools Bar */}
            <div className="flex items-center gap-4">
              <label className="flex items-center gap-1.5 text-zinc-400 text-[11px] select-none cursor-pointer">
                <input
                  type="checkbox"
                  checked={snapGrid}
                  onChange={(e) => setSnapGrid(e.target.checked)}
                  className="rounded bg-[#09090b] border-[#27272a] text-blue-600 focus:ring-0 cursor-pointer"
                />
                <span>Snap to Grid (15px)</span>
              </label>

              <div className="flex items-center bg-[#09090b] border border-[#27272a] rounded p-0.5">
                <button
                  onClick={handleZoomIn}
                  className="p-1 hover:text-white transition cursor-pointer"
                  title="Zoom In"
                >
                  <ZoomIn className="w-3.5 h-3.5" />
                </button>
                <div className="w-[1px] h-3 bg-[#27272a]" />
                <button
                  onClick={handleZoomOut}
                  className="p-1 hover:text-white transition cursor-pointer"
                  title="Zoom Out"
                >
                  <ZoomOut className="w-3.5 h-3.5" />
                </button>
                <div className="w-[1px] h-3 bg-[#27272a]" />
                <button
                  onClick={handleZoomReset}
                  className="p-1 hover:text-white transition cursor-pointer text-blue-500"
                  title="Reset viewport metrics"
                >
                  <RotateCcw className="w-3.5 h-3.5" />
                </button>
              </div>
            </div>
          </div>

          {/* VIEWPORT CONTROLLER */}
          <div
            ref={canvasRef}
            onMouseDown={handleCanvasMouseDown}
            onMouseMove={handleCanvasMouseMove}
            onMouseUp={handleCanvasMouseUp}
            onDragOver={(e) => e.preventDefault()}
            onDrop={handleDropElement}
            className={`flex-1 grid-bg h-[490px] relative overflow-hidden select-none cursor-grab ${
              isPanning ? "cursor-grabbing" : ""
            }`}
          >
            {/* ZOOMED & PANNED LAYERING CONTAINER */}
            <div
              style={{
                transform: `translate(${pan.x}px, ${pan.y}px) scale(${zoom})`,
                transformOrigin: "0 0",
                position: "absolute",
                width: "2500px",
                height: "2000px"
              }}
              className="absolute inset-0 pointer-events-none"
            >
              {/* Dynamic connection path renderer wire links */}
              <svg className="absolute inset-0 w-full h-full pointer-events-none z-0">
                <defs>
                  <marker id="custom-arrow" viewBox="0 0 10 10" refX="15" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
                    <path d="M 0 0 L 10 5 L 0 10 z" fill="#3b82f6" />
                  </marker>
                </defs>

                {/* Drawn established lines */}
                {currentPolicy.connections.map((connection, idx) => {
                  const nodeFrom = currentPolicy.nodes.find(n => n.id === connection.fromId);
                  const nodeTo = currentPolicy.nodes.find(n => n.id === connection.toId);
                  if (!nodeFrom || !nodeTo) return null;

                  // Pin locations exactly to ports
                  const startX = nodeFrom.position.x + 200;
                  const startY = nodeFrom.position.y + 44;
                  const endX = nodeTo.position.x;
                  const endY = nodeTo.position.y + 44;

                  const dx = endX - startX;
                  const path = `M ${startX} ${startY} C ${startX + dx * 0.4} ${startY}, ${endX - dx * 0.4} ${endY}, ${endX} ${endY}`;
                  
                  const isSimRunning = simState === 'running';
                  const isSrcSimPassing = simActiveNodes[nodeFrom.id] === 'passed';
                  const isFlowingWire = isSimRunning && isSrcSimPassing;

                  return (
                    <g key={idx} className="pointer-events-auto">
                      {/* background wire shadow for accessibility */}
                      <path
                        d={path}
                        stroke="#18181b"
                        strokeWidth="5"
                        fill="none"
                        opacity="0.9"
                      />
                      {/* Interactive base link curve */}
                      <path
                        d={path}
                        stroke={isFlowingWire ? "#3b82f6" : "#27272a"}
                        strokeWidth="2.5"
                        fill="none"
                        markerEnd="url(#custom-arrow)"
                        className="transition-colors duration-350 cursor-pointer"
                        style={{ stroke: isFlowingWire ? "#3b82f6" : "#27272a" }}
                      />
                      {/* Animated dashed stream overlay matching simulation active wave */}
                      {isFlowingWire && (
                        <path
                          d={path}
                          stroke="#60a5fa"
                          strokeWidth="3.5"
                          strokeDasharray="6 6"
                          fill="none"
                          className="animate-wire-flow"
                          opacity="0.9"
                        />
                      )}
                      
                      {/* Delete node link wire bubble */}
                      <foreignObject
                        x={(startX + endX) / 2 - 10}
                        y={(startY + endY) / 2 - 10}
                        width="20"
                        height="20"
                        className="pointer-events-auto"
                      >
                        <button
                          type="button"
                          onClick={(e) => { e.stopPropagation(); handleDeleteConnection(idx); }}
                          className="w-4 h-4 bg-zinc-950 border border-zinc-800 text-zinc-400 hover:bg-red-950 hover:text-red-400 hover:border-red-900 rounded-full flex items-center justify-center text-[8px] font-mono transition cursor-pointer"
                          title="Delete link"
                        >
                          ×
                        </button>
                      </foreignObject>
                    </g>
                  );
                })}

                {/* TEMPORARY preview wire being currently drafted by active port drag */}
                {wireStart && (
                  (() => {
                    const originNode = currentPolicy.nodes.find(n => n.id === wireStart.nodeId);
                    if (!originNode) return null;

                    const sx = wireStart.portType === 'out' ? originNode.position.x + 200 : originNode.position.x;
                    const sy = originNode.position.y + 44;
                    const ex = mouseCanvasPos.x;
                    const ey = mouseCanvasPos.y;
                    const dx = ex - sx;
                    const tempPath = `M ${sx} ${sy} C ${sx + dx * 0.4} ${sy}, ${ex - dx * 0.4} ${ey}, ${ex} ${ey}`;

                    return (
                      <path
                        d={tempPath}
                        stroke="#a855f7"
                        strokeWidth="2"
                        strokeDasharray="4 4"
                        fill="none"
                        opacity="0.8"
                      />
                    );
                  })()
                )}
              </svg>

              {/* DRAW NODES */}
              {currentPolicy.nodes.map((node) => {
                const isSelected = selectedNodeId === node.id;
                const activeSimStatus = simActiveNodes[node.id];
                
                // Color formatting matching role categories
                let borderTheme = "border-[#27272a] text-zinc-300";
                let badgeHeader = "bg-zinc-800 border-zinc-700 text-zinc-300";
                
                if (node.type === 'trigger') {
                  borderTheme = "border-blue-900/40 hover:border-blue-500/30";
                  badgeHeader = "bg-blue-950/25 border-blue-900/30 text-blue-400";
                } else if (node.type === 'condition') {
                  borderTheme = "border-[#a855f7]/20 hover:border-[#a855f7]/40";
                  badgeHeader = "bg-purple-950/15 border-purple-900/20 text-[#a855f7]";
                } else if (node.type === 'operator') {
                  borderTheme = "border-indigo-900/40 hover:border-indigo-500/30";
                  badgeHeader = "bg-indigo-950/20 border-indigo-900/20 text-indigo-400";
                } else if (node.type === 'action') {
                  borderTheme = "border-red-900/40 hover:border-red-500/30";
                  badgeHeader = "bg-red-950/15 border-red-900/20 text-red-400";
                }

                // If currently processed inside Simulation Wave
                if (activeSimStatus === 'active') {
                  borderTheme = "border-yellow-500 ring-2 ring-yellow-500/20 shadow-lg shadow-yellow-500/5 animate-pulse bg-zinc-950";
                } else if (activeSimStatus === 'passed') {
                  borderTheme = "border-emerald-500 ring-2 ring-emerald-500/25 shadow-lg shadow-emerald-500/5 bg-zinc-950";
                } else if (activeSimStatus === 'blocked') {
                  borderTheme = "border-red-600 ring-2 ring-red-600/30 shadow-lg shadow-red-500/10 bg-zinc-950";
                } else if (isSelected) {
                  borderTheme = "border-blue-500 shadow-md shadow-blue-500/10 bg-zinc-950";
                }

                return (
                  <div
                    key={node.id}
                    onMouseDown={(e) => handleNodeMouseDown(e, node.id)}
                    style={{
                      left: `${node.position.x}px`,
                      top: `${node.position.y}px`,
                      width: "200px",
                      height: "88px",
                      position: "absolute"
                    }}
                    className={`rounded-lg bg-[#09090b] border-2 flex flex-col justify-between p-2.5 transition-all duration-200 pointer-events-auto select-none ${borderTheme}`}
                  >
                    {/* Handles Input / Output connector buttons */}
                    <div className="absolute inset-y-0 -left-1.5 flex items-center">
                      <button
                        type="button"
                        onClick={(e) => { e.stopPropagation(); handlePortClick(node.id, 'in'); }}
                        className={`w-3 h-3 rounded-full border bg-zinc-900 hover:bg-purple-600 transition cursor-pointer ${
                          wireStart && wireStart.nodeId !== node.id && wireStart.portType === 'out'
                            ? "bg-purple-500 animate-ping border-purple-400"
                            : "border-zinc-700"
                        }`}
                        title="Wire in link"
                      />
                    </div>

                    <div className="absolute inset-y-0 -right-1.5 flex items-center">
                      <button
                        type="button"
                        onClick={(e) => { e.stopPropagation(); handlePortClick(node.id, 'out'); }}
                        className={`w-3 h-3 rounded-full border bg-zinc-900 hover:bg-blue-600 transition cursor-pointer ${
                          wireStart && wireStart.nodeId === node.id && wireStart.portType === 'out'
                            ? "bg-blue-500 border-blue-400"
                            : "border-zinc-700"
                        }`}
                        title="Wire out link"
                      />
                    </div>

                    {/* Node Header Info */}
                    <div className="flex items-center justify-between border-b border-[#18181b] pb-1.5 mb-1 text-[9px] font-mono leading-none">
                      <div className={`px-1.5 py-0.5 rounded uppercase font-bold text-[8px] ${badgeHeader}`}>
                        {node.type}
                      </div>
                      
                      {/* Tiny simulation diagnostics status ticker */}
                      <div className="flex items-center gap-1">
                        {activeSimStatus === 'active' && <span className="w-1.5 h-1.5 rounded-full bg-yellow-400 animate-ping" />}
                        {activeSimStatus === 'passed' && <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400" />}
                        {activeSimStatus === 'blocked' && <XCircle className="w-3.5 h-3.5 text-red-500 animate-pulse" />}
                        <span className="text-zinc-650 font-semibold uppercase">{node.id.split("-")[1]?.slice(-4) || node.id}</span>
                      </div>
                    </div>

                    {/* Node Title & Direct values tweaks inside card */}
                    <div className="flex-1 flex flex-col justify-between">
                      <p className="text-white text-xs font-bold leading-tight line-clamp-1 truncate">{node.name}</p>
                      
                      {/* Dynamic quick controls inside nodes */}
                      <div className="text-[10px] text-zinc-500 font-mono mt-0.5 leading-none">
                        {node.type === 'trigger' && (
                          <div className="text-blue-400 leading-normal font-semibold">
                            {node.properties.channel || "Corporate Dispatcher"}
                          </div>
                        )}
                        {node.type === 'condition' && (
                          <div className="flex items-center justify-between">
                            <span className="text-purple-400 truncate max-w-[110px] inline-block font-semibold">
                              {node.properties.sensitiveType || "Any CCCD"}
                            </span>
                            <span className="bg-zinc-900 border border-zinc-800 text-zinc-400 px-1 rounded text-[8px] font-bold">
                              {node.properties.matchThreshold || 1} hits
                            </span>
                          </div>
                        )}
                        {node.type === 'operator' && (
                          <div className="flex items-center gap-1.5">
                            <span className="text-zinc-400">Logic:</span>
                            <select
                              value={node.properties.operatorType || "AND"}
                              onChange={(e) => handleUpdateNodeProperty(node.id, "operatorType", e.target.value)}
                              className="bg-[#09090b] border border-zinc-800 text-indigo-400 text-[9px] font-bold px-1 rounded focus:outline-none pointer-events-auto cursor-pointer"
                            >
                              <option value="AND">AND</option>
                              <option value="OR">OR</option>
                            </select>
                          </div>
                        )}
                        {node.type === 'action' && (
                          <div className="flex items-center justify-between text-red-400 font-semibold leading-normal">
                            <span>{node.properties.actionType || "Block"}</span>
                            <span className="text-[8px] bg-red-950/25 border border-red-900/30 text-red-400 px-1 py-0.2 rounded font-mono uppercase font-bold scale-90">
                              {node.properties.severity || "Risk High"}
                            </span>
                          </div>
                        )}
                      </div>
                    </div>
                  </div>
                );
              })}
            </div>

            {/* Simulated Dry run logs overlay terminal */}
            {simLogs.length > 0 && (
              <div className="absolute bottom-3 left-3 right-3 bg-zinc-950/95 border border-zinc-900 rounded shadow-2xl p-3 z-20 max-h-[140px] overflow-y-auto font-mono text-[10px] space-y-1 select-text">
                <div className="flex items-center justify-between border-b border-zinc-900 pb-1.5 mb-1.5 text-zinc-500 uppercase font-bold tracking-wider">
                  <span className="flex items-center gap-1.5"><Play className="w-3 h-3 fill-blue-500 text-blue-500" /> DLP Egress Simulation Stream logs</span>
                  <div className="flex items-center gap-3">
                    <span className="text-blue-400 font-bold uppercase">{simState}</span>
                    <button
                      onClick={cancelSimulation}
                      className="text-zinc-500 hover:text-white transition cursor-pointer"
                    >
                      Clear Logs
                    </button>
                  </div>
                </div>
                {simLogs.map((log, idx) => {
                  let textCol = "text-zinc-400";
                  if (log.includes("[FAIL]") || log.includes("Blocked = true")) textCol = "text-red-400 font-bold";
                  else if (log.includes("[ENFORCE]") || log.includes("[MITIGATION]")) textCol = "text-amber-500";
                  else if (log.includes("[TRIGGER]")) textCol = "text-blue-400";
                  else if (log.includes("[COMPLETED]")) textCol = "text-emerald-400 font-semibold";
                  
                  return <p key={idx} className={`${textCol} whitespace-pre-wrap`}>{log}</p>;
                })}
              </div>
            )}

            {/* MINIMAP VIEWPORT OVERLAY CORNER */}
            {currentPolicy.nodes.length > 0 && (
              <div className="absolute bottom-3 right-3 w-[150px] h-[95px] bg-[#09090b]/90 backdrop-blur-md border border-zinc-800 rounded p-2 z-10 select-none flex flex-col justify-between hidden sm:flex shadow-2xl">
                <span className="text-[8px] font-mono font-bold uppercase tracking-widest text-zinc-500">Live Minimap</span>
                <div className="relative w-full h-[70px] bg-[#18181b]/30 border border-zinc-900 rounded overflow-hidden">
                  
                  {/* Miniature representations of nodes */}
                  {currentPolicy.nodes.map(node => {
                    let mapColor = "bg-blue-500/50";
                    if (node.type === 'condition') mapColor = "bg-purple-500/50";
                    if (node.type === 'operator') mapColor = "bg-indigo-500/50";
                    if (node.type === 'action') mapColor = "bg-red-500/50";

                    // Scale node positions to fit mini bounding container
                    // Scale factor: 0.08
                    const mx = node.position.x * 0.07;
                    const my = node.position.y * 0.07;

                    return (
                      <div
                        key={node.id}
                        style={{
                          left: `${Math.min(mx, 130)}px`,
                          top: `${Math.min(my, 55)}px`,
                          width: "14px",
                          height: "6px"
                        }}
                        className={`absolute rounded-sm ${mapColor}`}
                      />
                    );
                  })}
                  
                  {/* Miniature representations of current zoom/pan window bounding box */}
                  <div
                    style={{
                      left: `${Math.max(0, -pan.x * 0.07 / zoom)}px`,
                      top: `${Math.max(0, -pan.y * 0.07 / zoom)}px`,
                      width: `${Math.min(130, 150 / zoom)}px`,
                      height: `${Math.min(55, 95 / zoom)}px`
                    }}
                    className="absolute border border-blue-500/30 bg-blue-500/5"
                  />
                </div>
              </div>
            )}

            {/* Instructions Overlay if canvas gets completely drained */}
            {currentPolicy.nodes.length === 0 && (
              <div className="absolute inset-0 flex flex-col items-center justify-center text-zinc-500 p-8 text-center bg-zinc-950/20 backdrop-blur-[1px]">
                <Sparkles className="w-8 h-8 text-blue-500/60 animate-pulse mb-3" />
                <h4 className="text-white font-bold text-sm">Visual Canvas is Empty</h4>
                <p className="text-xs text-zinc-400 mt-1 max-w-sm leading-relaxed">
                  Drag items from the left palette, click on them to spawn directly, or go to <strong className="text-zinc-200">Compliance Templates</strong> to deploy pre-configured policy matrices.
                </p>
                <button
                  onClick={() => handleAddNode("trigger", { name: "Email SMTP Channel", properties: { channel: "Personal Email Outbound" } })}
                  className="mt-4 px-3.5 py-1.5 bg-[#18181b] border border-[#27272a] hover:border-blue-500/30 text-white rounded font-semibold font-mono text-[11px] transition cursor-pointer"
                >
                  Quickstart with Email Trigger Node
                </button>
              </div>
            )}
          </div>
        </div>

        {/* RIGHT COLUMN: Settings Tweak Panel */}
        <div className="xl:col-span-1 bg-[#18181b] border border-[#27272a] p-4 rounded-lg flex flex-col justify-between max-h-[620px] overflow-y-auto">
          {activeNode ? (
            <div className="space-y-4 flex-1 flex flex-col justify-between h-full">
              <div className="space-y-4">
                <div className="border-b border-[#27272a] pb-3">
                  <h3 className="text-xs font-bold font-mono text-zinc-400 uppercase tracking-widest flex items-center gap-1.5">
                    <Settings2 className="w-4 h-4 text-blue-500" /> Attributes
                  </h3>
                  <p className="text-[10px] text-zinc-500 mt-1">Configure parameters for node ID <strong className="text-zinc-400 font-mono">{activeNode.id}</strong></p>
                </div>

                {/* Properties adjustments form */}
                <div className="space-y-3.5">
                  <div className="space-y-1">
                    <label className="text-[10px] font-mono font-bold text-zinc-400 uppercase">Variable Name</label>
                    <input
                      type="text"
                      value={activeNode.name}
                      onChange={(e) => handleUpdateNodeName(activeNode.id, e.target.value)}
                      className="w-full bg-[#09090b] border border-[#27272a] rounded p-1.5 text-xs text-white focus:outline-none focus:border-blue-500"
                    />
                  </div>

                  <div className="space-y-1">
                    <label className="text-[10px] font-mono font-bold text-zinc-400 uppercase leading-none">Description Line</label>
                    <textarea
                      value={activeNode.description}
                      onChange={(e) => {
                        const updatedNodes = currentPolicy.nodes.map(n => n.id === activeNode.id ? { ...n, description: e.target.value } : n);
                        onUpdatePolicy({ ...currentPolicy, nodes: updatedNodes });
                      }}
                      rows={2}
                      className="w-full bg-[#09090b] border border-[#27272a] rounded p-1.5 text-xs text-white focus:outline-none focus:border-blue-500 resize-none"
                    />
                  </div>

                  {/* Contextual Properties dependent on types */}
                  {activeNode.type === 'trigger' && (
                    <div className="space-y-1.5">
                      <label className="text-[10px] font-mono font-bold text-zinc-400 uppercase">Channel Intercept</label>
                      <select
                        value={activeNode.properties.channel || ""}
                        onChange={(e) => handleUpdateNodeProperty(activeNode.id, "channel", e.target.value)}
                        className="w-full bg-[#09090b] border border-[#27272a] rounded p-1.5 text-xs text-white focus:outline-none focus:border-blue-500 cursor-pointer"
                      >
                        <option value="Personal Email Outbound">Outbound Personal Email</option>
                        <option value="Removable USB Storage">USB Device copy watcher</option>
                        <option value="Slack Webhook Outbound">Slack Webhook out</option>
                        <option value="SFTP Exfiltration Target">SFTP Exfiltration target</option>
                      </select>
                    </div>
                  )}

                  {activeNode.type === 'condition' && (
                    <div className="space-y-3">
                      <div className="space-y-1.5">
                        <label className="text-[10px] font-mono font-bold text-zinc-400 uppercase">Class Pattern</label>
                        <select
                          value={activeNode.properties.sensitiveType || ""}
                          onChange={(e) => handleUpdateNodeProperty(activeNode.id, "sensitiveType", e.target.value)}
                          className="w-full bg-[#09090b] border border-[#27272a] rounded p-1.5 text-xs text-white focus:outline-none focus:border-blue-500 cursor-pointer"
                        >
                          <option value="Vietnamese CCCD">Vietnamese Citizen ID (CCCD)</option>
                          <option value="Credit Card Number">Credit Card Number (PANs)</option>
                          <option value="Social Security Number">Social Security Number (SSN)</option>
                          <option value="Financial Ledger Document">Financial Ledger spreadsheet</option>
                        </select>
                      </div>

                      <div className="space-y-1.5">
                        <label className="text-[10px] font-mono font-bold text-zinc-400 uppercase flex justify-between">
                          <span>Threshold Hits</span>
                          <span className="text-blue-400">{activeNode.properties.matchThreshold || 1} hits</span>
                        </label>
                        <input
                          type="range"
                          min="1"
                          max="10"
                          value={activeNode.properties.matchThreshold || 1}
                          onChange={(e) => handleUpdateNodeProperty(activeNode.id, "matchThreshold", parseInt(e.target.value))}
                          className="w-full accent-blue-500 rounded cursor-pointer"
                        />
                      </div>
                    </div>
                  )}

                  {activeNode.type === 'operator' && (
                    <div className="space-y-1.5">
                      <label className="text-[10px] font-mono font-bold text-zinc-400 uppercase">Combination Logic</label>
                      <select
                        value={activeNode.properties.operatorType || "AND"}
                        onChange={(e) => handleUpdateNodeProperty(activeNode.id, "operatorType", e.target.value as any)}
                        className="w-full bg-[#09090b] border border-[#27272a] rounded p-1.5 text-xs text-white focus:outline-none focus:border-blue-500 cursor-pointer"
                      >
                        <option value="AND">AND (Evaluate ALL wires)</option>
                        <option value="OR">OR (Evaluate ANY wire)</option>
                      </select>
                    </div>
                  )}

                  {activeNode.type === 'action' && (
                    <div className="space-y-3">
                      <div className="space-y-1.5">
                        <label className="text-[10px] font-mono font-bold text-zinc-400 uppercase">Rule Enforcement</label>
                        <select
                          value={activeNode.properties.actionType || "Block"}
                          onChange={(e) => handleUpdateNodeProperty(activeNode.id, "actionType", e.target.value as any)}
                          className="w-full bg-[#09090b] border border-[#27272a] rounded p-1.5 text-xs text-white focus:outline-none focus:border-blue-500 cursor-pointer"
                        >
                          <option value="Block">Block connection egress</option>
                          <option value="Mask">Mask/Anonymize string characters</option>
                          <option value="Quarantine">Store in secure isolation archive</option>
                          <option value="Audit">Silent audit run only</option>
                        </select>
                      </div>

                      <div className="space-y-1.5">
                        <label className="text-[10px] font-mono font-bold text-zinc-400 uppercase">Alert Severity</label>
                        <select
                          value={activeNode.properties.severity || "High"}
                          onChange={(e) => handleUpdateNodeProperty(activeNode.id, "severity", e.target.value as any)}
                          className="w-full bg-[#09090b] border border-[#27272a] rounded p-1.5 text-xs text-white focus:outline-none focus:border-blue-500 cursor-pointer"
                        >
                          <option value="Low">Low risk</option>
                          <option value="Medium">Medium priority</option>
                          <option value="High">High severity</option>
                          <option value="Critical">Immediate Critical incident</option>
                        </select>
                      </div>
                    </div>
                  )}
                </div>
              </div>

              {/* Utility shortcuts and delete box */}
              <div className="border-t border-[#27272a] pt-4 mt-6">
                <button
                  type="button"
                  onClick={() => handleDeleteNode(activeNode.id)}
                  className="w-full bg-red-950/20 hover:bg-red-950/40 border border-red-900/30 text-red-400 hover:text-red-300 py-2.5 rounded font-bold text-xs transition flex items-center justify-center gap-1.5 cursor-pointer shadow-sm"
                >
                  <Trash2 className="w-3.5 h-3.5 pointer-events-none" /> Dismount Node
                </button>
              </div>
            </div>
          ) : (
            <div className="flex-1 flex flex-col justify-center items-center text-zinc-500 text-center py-12 space-y-3 h-full select-none">
              <Sliders className="w-8 h-8 text-zinc-750 pointer-events-none" />
              <p className="font-semibold text-zinc-300 text-xs">No Node Focus Selected</p>
              <p className="text-[10px] leading-relaxed max-w-[200px] text-zinc-500">
                Click on any node, port connector, or connection line to change attributes.
              </p>
            </div>
          )}
        </div>

      </div>
    </div>
  );
}
