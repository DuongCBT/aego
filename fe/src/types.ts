/**
 * AI DLP Policy Governance Platform
 * Shared TypeScript Definitions
 */

export interface Position {
  x: number;
  y: number;
}

export type NodeType = 'trigger' | 'condition' | 'action' | 'operator';

export interface RuleNode {
  id: string;
  type: NodeType;
  name: string;
  description: string;
  position: Position;
  properties: {
    operatorType?: 'AND' | 'OR';
    channel?: string; // 'Personal Email Outbound', 'HTTP Inbound', 'S3 Upload'
    sensitiveType?: string; // 'Vietnamese CCCD', 'Credit Card Number', 'Social Security Number'
    matchThreshold?: number; // threshold count of matches
    actionType?: 'Block' | 'Mask' | 'Quarantine' | 'Audit' | 'Request Approval';
    maskPattern?: string; // e.g. 'CCCD_MASK_VAULT'
    severity?: 'Low' | 'Medium' | 'High' | 'Critical';
  };
}

export interface NodeConnection {
  fromId: string;
  toId: string;
}

export interface VersionHistoryEntry {
  id: string;
  version: string;
  createdAt: string;
  createdBy: string;
  commitMessage: string;
  status: 'Active' | 'Draft' | 'Archived';
  nodesSnapshot: RuleNode[];
}

export interface AIReviewFinding {
  id: string;
  title: string;
  description: string;
  severity: 'Critical' | 'High' | 'Medium' | 'Low';
  category: 'Compliance Gap' | 'Over-blocking' | 'Performance Risk' | 'Policy Typo';
  suggestedFix: string;
  applied: boolean;
  ignored: boolean;
}

export interface Policy {
  id: string;
  name: string;
  description: string;
  status: 'Active' | 'Draft' | 'Disabled';
  version: string;
  industry: 'Banking' | 'Financial Services' | 'Insurance' | 'Enterprise' | 'All';
  frameworks: string[]; // e.g. ['PDPL Vietnam', 'PCI-DSS', 'PDPA Singapore', 'MAS TRM']
  vietnameseRequirement?: string;
  nodes: RuleNode[];
  connections: NodeConnection[];
  riskScore: number; // 0-100, where 100 is max risk
  lastReviewedAt?: string;
  lastModifiedBy: string;
  createdAt: string;
  updatedAt: string;
  history: VersionHistoryEntry[];
  findings?: AIReviewFinding[];
}

export interface ComplianceTemplate {
  id: string;
  name: string;
  framework: string;
  description: string;
  industry: string;
  suggestedNodes: RuleNode[];
  suggestedConnections: NodeConnection[];
  defaultSeverity?: 'Low' | 'Medium' | 'High' | 'Critical';
  riskScore?: number;
  findings?: AIReviewFinding[];
  history?: VersionHistoryEntry[];
  metadata?: {
    exceptions?: string[];
    riskControls?: string[];
    classifiers?: string[];
    channels?: string[];
    actions?: string[];
  };
}

export interface MaskingRule {
  id: string;
  name: string;
  sensitiveType: string;
  pattern: string;
  replacement: string;
  enabled: boolean;
  useTokenVault: boolean;
}
