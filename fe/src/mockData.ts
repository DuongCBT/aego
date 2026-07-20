import { Policy, ComplianceTemplate, MaskingRule } from "./types";

export const INITIAL_POLICIES: Policy[] = [
  {
    id: "POL-2026-001",
    name: "SG-MAS-TRM: Financial Statement Outbound Block",
    description: "Monitors and filters bulk financial spreadsheets and transactional reports transmitted over untrusted networks, matching MAS Technology Risk Management standard guidelines.",
    status: "Active",
    version: "v2.1.2",
    industry: "Banking",
    frameworks: ["PDPA Singapore", "MAS TRM"],
    riskScore: 24,
    lastReviewedAt: "2026-05-28T14:30:11Z",
    lastModifiedBy: "Security Engineer (Alice)",
    createdAt: "2025-10-12T08:00:00Z",
    updatedAt: "2026-05-28T14:30:11Z",
    nodes: [
      {
        id: "trig-mas",
        type: "trigger",
        name: "Enterprise SFTP Channel",
        description: "Monitors outbound SFTP connections",
        position: { x: 80, y: 180 },
        properties: { channel: "SFTP Exfiltration Target" }
      },
      {
        id: "cond-mas-1",
        type: "condition",
        name: "Financial Assets Discovery",
        description: "Matches accounting spreadsheets and ledger logs",
        position: { x: 300, y: 180 },
        properties: { sensitiveType: "Financial Ledger Document", matchThreshold: 1 }
      },
      {
        id: "act-mas",
        type: "action",
        name: "Enforce Quarantine & Log",
        description: "Quarantines the transmission and triggers telemetry alert",
        position: { x: 600, y: 180 },
        properties: { actionType: "Quarantine", severity: "High" }
      }
    ],
    connections: [
      { fromId: "trig-mas", toId: "cond-mas-1" },
      { fromId: "cond-mas-1", toId: "act-mas" }
    ],
    history: [
      {
        id: "h-mas-1",
        version: "v2.1.2",
        createdAt: "2026-05-28T14:30:11Z",
        createdBy: "Security Engineer (Alice)",
        commitMessage: "Updated threshold pattern matching for corporate budget files",
        status: "Active",
        nodesSnapshot: []
      },
      {
        id: "h-mas-2",
        version: "v2.0.0",
        createdAt: "2026-01-15T09:12:00Z",
        createdBy: "Compliance Officer",
        commitMessage: "Upgraded action filter context to fit MAS compliance schema v2026",
        status: "Archived",
        nodesSnapshot: []
      }
    ]
  },
  {
    id: "POL-2026-002",
    name: "PCI-DSS-401: Cardholder Data Enclave Masking Rule",
    description: "Saves and tokenizes primary account numbers (PAN) during client transaction ingestion to satisfy PCI-DSS Requirements 3.2 and 4.1.",
    status: "Active",
    version: "v1.4.0",
    industry: "Financial Services",
    frameworks: ["PCI-DSS"],
    riskScore: 12,
    lastReviewedAt: "2026-04-12T10:15:00Z",
    lastModifiedBy: "System Administrator",
    createdAt: "2026-02-01T09:00:00Z",
    updatedAt: "2026-04-12T10:15:00Z",
    nodes: [
      {
        id: "trig-pci",
        type: "trigger",
        name: "Public API Gateway Inbound",
        description: "Scans payload input on microservices entrypoint",
        position: { x: 80, y: 180 },
        properties: { channel: "Web HTTP Endpoint" }
      },
      {
        id: "cond-pci",
        type: "condition",
        name: "Search 16-Digit PANs",
        description: "Uncovers raw Visa/MasterCard card identifiers",
        position: { x: 300, y: 185 },
        properties: { sensitiveType: "Credit Card Number", matchThreshold: 2 }
      },
      {
        id: "act-pci",
        type: "action",
        name: "Mask credit card digits",
        description: "Encrypts card identifiers before logging using Vault vault",
        position: { x: 600, y: 180 },
        properties: { actionType: "Mask", maskPattern: "CREDIT_CARD_SHA256" }
      }
    ],
    connections: [
      { fromId: "trig-pci", toId: "cond-pci" },
      { fromId: "cond-pci", toId: "act-pci" }
    ],
    history: []
  },
  {
    id: "POL-2026-003",
    name: "CORP-PII-808: Corporate Employee Personal Identifiers",
    description: "Monitors human resources directories, medical records, and salary sheets to prevent unauthorized internal leaks over communication pipelines.",
    status: "Disabled",
    version: "v0.9.0",
    industry: "Enterprise",
    frameworks: [],
    riskScore: 68,
    lastReviewedAt: "2026-05-01T15:00:00Z",
    lastModifiedBy: "Compliance Officer",
    createdAt: "2026-05-01T15:00:00Z",
    updatedAt: "2026-05-01T15:00:00Z",
    nodes: [
      {
        id: "trig-corp",
        type: "trigger",
        name: "Slack Integration Channel",
        description: "Monitors outgoing webhooks and client communications",
        position: { x: 100, y: 180 },
        properties: { channel: "Slack Webhook Outbound" }
      },
      {
        id: "cond-corp-1",
        type: "condition",
        name: "Anonymized identity scans",
        description: "Detects generic Social Security or National identity strings",
        position: { x: 320, y: 180 },
        properties: { sensitiveType: "Social Security Number", matchThreshold: 3 }
      },
      {
        id: "act-corp",
        type: "action",
        name: "Enforce audit alerts",
        description: "Fires syslog alarm only without blocking transmission",
        position: { x: 600, y: 180 },
        properties: { actionType: "Audit", severity: "Medium" }
      }
    ],
    connections: [
      { fromId: "trig-corp", toId: "cond-corp-1" },
      { fromId: "cond-corp-1", toId: "act-corp" }
    ],
    history: []
  }
];

export const COMPLIANCE_TEMPLATES: ComplianceTemplate[] = [
  {
    id: "t-vn-pdpl",
    name: "Vietnam Personal Data Protection Law (Nghi Dinh 13/2023/ND-CP)",
    framework: "PDPL Vietnam",
    description: "Protects sensitive citizen details (CCCD card numbers, tax cards, banking logs) and mandates strict data localized auditing.",
    industry: "Financial Services / Banking / Enterprise",
    defaultSeverity: "High",
    riskScore: 78,
    suggestedNodes: [
      {
        id: "trig-temp-vn",
        type: "trigger",
        name: "Email and REST Outbound Files",
        description: "Intercepts outbound SMTP, HTTPS upload, and FTP vectors",
        position: { x: 80, y: 180 },
        properties: { channel: "All Outbound Corporate Channels" }
      },
      {
        id: "cond-temp-vnc",
        type: "condition",
        name: "Verify Vietnamese Citizen Identity (CCCD)",
        description: "Checks payload structure for 12-digit Vietnam identity strings",
        position: { x: 300, y: 70 },
        properties: { sensitiveType: "Vietnamese CCCD", matchThreshold: 1 }
      },
      {
        id: "cond-temp-vn-bank",
        type: "condition",
        name: "Check Vietnamese Bank Account Numbers",
        description: "Scans for 10-15 digit Vietnamese bank account patterns",
        position: { x: 300, y: 290 },
        properties: { sensitiveType: "Vietnamese Bank Account", matchThreshold: 1 }
      },
      {
        id: "logic-temp-vn-op",
        type: "operator",
        name: "Compliance Logic Gates (OR)",
        description: "Triggers if either Vietnamese CCCD OR bank account details are identified",
        position: { x: 520, y: 180 },
        properties: { operatorType: "OR" }
      },
      {
        id: "act-temp-vna",
        type: "action",
        name: "Enforce Quarantine & Secure Masking",
        description: "Suspends the transaction and masks Citizen CCCD indexes prior to placing transmission inside Mail-Spool quarantine storage",
        position: { x: 740, y: 180 },
        properties: { actionType: "Quarantine", maskPattern: "CCCD_MASK_SHA256", severity: "High" }
      }
    ],
    suggestedConnections: [
      { fromId: "trig-temp-vn", toId: "cond-temp-vnc" },
      { fromId: "trig-temp-vn", toId: "cond-temp-vn-bank" },
      { fromId: "cond-temp-vnc", toId: "logic-temp-vn-op" },
      { fromId: "cond-temp-vn-bank", toId: "logic-temp-vn-op" },
      { fromId: "logic-temp-vn-op", toId: "act-temp-vna" }
    ],
    history: [
      {
        id: "hist-vn-1",
        version: "v1.0.0",
        createdAt: "2026-06-02T10:00:00Z",
        createdBy: "Compliance Officer",
        commitMessage: "Initial baseline configuration mapping security rules according to Decree 13/2023/ND-CP directives.",
        status: "Draft",
        nodesSnapshot: []
      }
    ],
    findings: [
      {
        id: "RVW-001",
        title: "Missing Tokenization prior to Quarantine Storage",
        description: "While the policy blocks outgoing CCCD, quarantined emails are stored in cleartext inside regional mail spools. This breaks PDPL Vietnam Article 11 (strict storage encryption).",
        severity: "High",
        category: "Compliance Gap",
        suggestedFix: "Inject a 'De-identification' masking node immediately preceding the Quarantine stage to tokenize citizen credentials via Secure Vault.",
        applied: false,
        ignored: false
      },
      {
        id: "RVW-002",
        title: "USB Leak Channel Blindspot",
        description: "Employees blocking emails often transfer CCCD and sensitive Credit Cards to portable USB drives instead. No endpoint peripheral channel monitors this vector.",
        severity: "High",
        category: "Compliance Gap",
        suggestedFix: "Incorporate 'Removable USB Storage' as an additional trigger vector connected to the OR logic gate.",
        applied: false,
        ignored: false
      }
    ],
    metadata: {
      riskControls: ["Continuous Delivery Audit", "Access Token Isolation", "Endpoint Cryptographic Shielding", "Dual-Control Approval Workflow"],
      exceptions: ["Pre-approved partner domain routing", "Authorized regulatory reporting channels", "Internal developer sandbox scopes"],
      classifiers: ["Vietnamese Citizen Identity (CCCD)", "Vietnamese Bank Account"],
      channels: ["SMTP Corporate Mail", "HTTPS User Uploads", "File Transfer Protocol (FTP)"],
      actions: ["Mail Spool Outbound Quarantine", "Dynamic Data Masking (SHA256)"]
    }
  },
  {
    id: "t-pci-dss",
    name: "Payment Card Industry Data Security Standard v4.0",
    framework: "PCI-DSS",
    description: "Focuses on safeguarding cardholder primary account numbers, PIN layouts, magnetic stripe payloads, and security codes.",
    industry: "Banking / Financial Services / Insurance",
    defaultSeverity: "High",
    riskScore: 62,
    suggestedNodes: [
      {
        id: "trig-temp-pci",
        type: "trigger",
        name: "Public API Gateway Inbound",
        description: "Scans payload input on web gateway REST endpoints",
        position: { x: 80, y: 180 },
        properties: { channel: "Web HTTP Endpoint" }
      },
      {
        id: "cond-temp-pci-pan",
        type: "condition",
        name: "Search 16-Digit PANs",
        description: "Analyzes inputs against 16-digit credit card arrays conforming to Luhn checks",
        position: { x: 300, y: 70 },
        properties: { sensitiveType: "Credit Card Number", matchThreshold: 2 }
      },
      {
        id: "cond-temp-pci-cvv",
        type: "condition",
        name: "CVV Security Code Tracker",
        description: "Scans for 3-4 digit CVV/CVC string patterns in payloads",
        position: { x: 300, y: 290 },
        properties: { sensitiveType: "Credit Card CVV", matchThreshold: 1 }
      },
      {
        id: "logic-temp-pci-op",
        type: "operator",
        name: "PCI-DSS Condition Integrator (OR)",
        description: "Triggers if credit card number OR CVV digits are matched",
        position: { x: 520, y: 180 },
        properties: { operatorType: "OR" }
      },
      {
        id: "act-temp-pcia",
        type: "action",
        name: "Tokenize In-Transit Numbers (Mask)",
        description: "Masks values using robust HMAC vault matching standards to satisfy PCI Requirement 3.2",
        position: { x: 740, y: 180 },
        properties: { actionType: "Mask", maskPattern: "CREDIT_CARD_SHA256", severity: "High" }
      }
    ],
    suggestedConnections: [
      { fromId: "trig-temp-pci", toId: "cond-temp-pci-pan" },
      { fromId: "trig-temp-pci", toId: "cond-temp-pci-cvv" },
      { fromId: "cond-temp-pci-pan", toId: "logic-temp-pci-op" },
      { fromId: "cond-temp-pci-cvv", toId: "logic-temp-pci-op" },
      { fromId: "logic-temp-pci-op", toId: "act-temp-pcia" }
    ],
    history: [
      {
        id: "hist-pci-1",
        version: "v1.0.0",
        createdAt: "2026-06-03T11:20:00Z",
        createdBy: "Compliance Officer",
        commitMessage: "Initial baseline configuration protecting credit card details in compliance with PCI-DSS v4.0.",
        status: "Draft",
        nodesSnapshot: []
      }
    ],
    findings: [
      {
        id: "RVW-005",
        title: "Unencrypted Primary Account Numbers (PAN)",
        description: "Cardholder data is transmitted over unsecure legacy REST pipelines, which violates PCI Requirement 4.1.",
        severity: "Critical",
        category: "Compliance Gap",
        suggestedFix: "Enforce TLS 1.3 encryption across all client microservices.",
        applied: false,
        ignored: false
      }
    ],
    metadata: {
      riskControls: ["Merchant API Verification", "Continuous Tokenization Sync", "Vault Access Logging", "PCI-DSS Requirement 3 Assessment"],
      exceptions: ["Pre-approved merchant checkout endpoints", "Whitelisted credit scoring services"],
      classifiers: ["Credit Card Number (PAN)", "Credit Card CVV/CVC Code"],
      channels: ["Public Web API Gateway", "Web HTTP Endpoints"],
      actions: ["Real-time Data Masking (SHA256)", "Secure In-Transit Tokenization"]
    }
  },
  {
    id: "t-mas-trm",
    name: "Singapore MAS Technology Risk Management Guidelines 2026",
    framework: "MAS TRM",
    description: "High-spec tech requirements for financial providers in Singapore. Emphasizes strict access logs, threat mitigations, and bulk leak preventions.",
    industry: "Banking / Financial Services",
    defaultSeverity: "Critical",
    riskScore: 85,
    suggestedNodes: [
      {
        id: "trig-temp-mas",
        type: "trigger",
        name: "Enterprise SFTP Channel",
        description: "Monitors outbound SFTP connections and bulk file transfers",
        position: { x: 80, y: 180 },
        properties: { channel: "SFTP Exfiltration Target" }
      },
      {
        id: "cond-temp-mas-ledger",
        type: "condition",
        name: "Financial Ledger Document Discovery",
        description: "Matches accounting spreadsheets, transaction logs, and ledger folders",
        position: { x: 300, y: 70 },
        properties: { sensitiveType: "Financial Ledger Document", matchThreshold: 1 }
      },
      {
        id: "cond-temp-mas-nric",
        type: "condition",
        name: "Singapore NRIC Identifier",
        description: "Checks for 9-character Singapore National ID Card strings conforming to checksum",
        position: { x: 300, y: 290 },
        properties: { sensitiveType: "Singapore NRIC", matchThreshold: 1 }
      },
      {
        id: "logic-temp-mas-op",
        type: "operator",
        name: "MAS TRM Logic Gateway (OR)",
        description: "Triggers if SFTP upload contains ledger spreadsheets OR personal Singapore NRIC details",
        position: { x: 520, y: 180 },
        properties: { operatorType: "OR" }
      },
      {
        id: "act-temp-masa",
        type: "action",
        name: "Enforce Block & Threat Isolation",
        description: "Immediately aborts SFTP communication pipeline, isolates origin client container, and fires telemetry alarms",
        position: { x: 740, y: 180 },
        properties: { actionType: "Block", severity: "Critical" }
      }
    ],
    suggestedConnections: [
      { fromId: "trig-temp-mas", toId: "cond-temp-mas-ledger" },
      { fromId: "trig-temp-mas", toId: "cond-temp-mas-nric" },
      { fromId: "cond-temp-mas-ledger", toId: "logic-temp-mas-op" },
      { fromId: "cond-temp-mas-nric", toId: "logic-temp-mas-op" },
      { fromId: "logic-temp-mas-op", toId: "act-temp-masa" }
    ],
    history: [
      {
        id: "hist-mas-1",
        version: "v1.0.0",
        createdAt: "2026-06-01T09:15:33Z",
        createdBy: "Security Engineer (Alice)",
        commitMessage: "Establish MAS Technology Risk Management standard baseline rules.",
        status: "Draft",
        nodesSnapshot: []
      }
    ],
    findings: [
      {
        id: "RVW-006",
        title: "Unmonitored SFTP Alternate SSH Ports",
        description: "The SFTP channel trigger fails to scan custom non-standard SSH ports (e.g. port 2222), bypassable by raw client connections under MAS TRM compliance rules.",
        severity: "High",
        category: "Compliance Gap",
        suggestedFix: "Update firewalls to restrict outbound traffic to port 22 or force deep packet firewall inspection across all port pathways.",
        applied: false,
        ignored: false
      }
    ],
    metadata: {
      riskControls: ["Network Threat Termination", "Container Isolation Engine", "Real-time Telemetry Alerting", "MAS Security Standard 6.1 Assessment"],
      exceptions: ["Authorized regulatory reporting channels", "Secured Treasury clearing tunnels"],
      classifiers: ["Financial Ledger Document", "Singapore NRIC Number"],
      channels: ["Enterprise SMTP Channels", "SFTP Data Target", "Raw SSH Protocol"],
      actions: ["Strict SSH Block & Session Tear", "Container Networking Disconnection"]
    }
  },
  {
    id: "t-sg-pdpa",
    name: "Singapore Personal Data Protection Act (PDPA)",
    framework: "PDPA Singapore",
    description: "Governs critical identity details, contact tags, and home locations. Mandates automatic security alerts on system anomalies.",
    industry: "Insurance / Enterprise",
    defaultSeverity: "Medium",
    riskScore: 54,
    suggestedNodes: [
      {
        id: "trig-temp-sg",
        type: "trigger",
        name: "Corporate Chat & Collaborate Channels",
        description: "Webhooks, public chats, messaging webhooks and file exchanges",
        position: { x: 80, y: 180 },
        properties: { channel: "Slack Webhook Outbound" }
      },
      {
        id: "cond-temp-sg-nric",
        type: "condition",
        name: "Singapore Resident NRIC Tracker",
        description: "Scans payloads for Singapore resident identity tags with threshold matching",
        position: { x: 300, y: 70 },
        properties: { sensitiveType: "Singapore NRIC", matchThreshold: 2 }
      },
      {
        id: "cond-temp-sg-phone",
        type: "condition",
        name: "Customer Contact Lists Classifier",
        description: "Detects bulk arrays of phone numbers indicating client sheet exfiltration",
        position: { x: 300, y: 290 },
        properties: { sensitiveType: "Phone Number Table", matchThreshold: 5 }
      },
      {
        id: "logic-temp-sg-op",
        type: "operator",
        name: "PDPA Scope Evaluator (OR)",
        description: "Triggers if NRIC or contact records matches are found",
        position: { x: 520, y: 180 },
        properties: { operatorType: "OR" }
      },
      {
        id: "act-temp-sga",
        type: "action",
        name: "Log Telemetry & Notify (Audit)",
        description: "Permits chat message while recording event, raising severity, and scheduling compliance checks",
        position: { x: 740, y: 180 },
        properties: { actionType: "Audit", severity: "Medium" }
      }
    ],
    suggestedConnections: [
      { fromId: "trig-temp-sg", toId: "cond-temp-sg-nric" },
      { fromId: "trig-temp-sg", toId: "cond-temp-sg-phone" },
      { fromId: "cond-temp-sg-nric", toId: "logic-temp-sg-op" },
      { fromId: "cond-temp-sg-phone", toId: "logic-temp-sg-op" },
      { fromId: "logic-temp-sg-op", toId: "act-temp-sga" }
    ],
    history: [
      {
        id: "hist-sg-1",
        version: "v1.0.0",
        createdAt: "2026-06-03T15:40:12Z",
        createdBy: "Compliance Officer",
        commitMessage: "Configure Singapore NRIC and Phone exfiltration detection rule base.",
        status: "Draft",
        nodesSnapshot: []
      }
    ],
    findings: [
      {
        id: "RVW-007",
        title: "Implicit Slack Channel Sharing Risks",
        description: "PDPA constraints require restriction of personal identifiers. Sending client contact details in unsanitised channels exposes data to external guest accounts.",
        severity: "Medium",
        category: "Compliance Gap",
        suggestedFix: "Enforce a 'Mask' action instead of 'Audit' when external guest addresses are connected to the channel.",
        applied: false,
        ignored: false
      }
    ],
    metadata: {
      riskControls: ["Personal Data Redaction", "Access Delegation Audit", "Unapproved Relay Detection", "Consent Management System Integration"],
      exceptions: ["Pre-cleared customer service queues", "Internal secure directory syncing"],
      classifiers: ["Singapore resident NRIC Number", "Exfiltrated Corporate Contact Sheets"],
      channels: ["Slack Channels", "Microsoft Teams Integrations", "Chat Webhooks"],
      actions: ["Record Telemetry Event", "Trigger Security Warning Notifications"]
    }
  }
];

export const INITIAL_MASKING_RULES: MaskingRule[] = [
  {
    id: "mr-cc",
    name: "Luhn-validated Card Masks",
    sensitiveType: "Credit Card Number",
    pattern: "(\\d{4})\\s*(\\d{4})\\s*(\\d{4})\\s*(\\d{4})",
    replacement: "$1-XXXX-XXXX-$4",
    enabled: true,
    useTokenVault: true
  },
  {
    id: "mr-vncccd",
    name: "Vietnam Citizen ID (CCCD) Protection",
    sensitiveType: "Vietnamese CCCD",
    pattern: "(\\d{4})(\\d{4})(\\d{4})",
    replacement: "XXXX-XXXX-$3",
    enabled: true,
    useTokenVault: true
  },
  {
    id: "mr-ssn",
    name: "US SSN Obfuscator",
    sensitiveType: "Social Security Number",
    pattern: "(\\d{3})-(\\d{2})-(\\d{4})",
    replacement: "XXX-XX-$3",
    enabled: false,
    useTokenVault: false
  }
];
export const COMPLIANCE_ITEMS = [
  { name: 'PDPL Vietnam (Decree 13/2023)', type: 'Vietnamese CCCD', icon: 'ShieldCheck', code: 'VN-PDPL' },
  { name: 'PCI-DSS v4.0 (Global)', type: 'Credit Card Number', icon: 'CreditCard', code: 'PCI-DSS' },
  { name: 'Singapore PDPA (Chapter 26)', type: 'Singapore NRIC', icon: 'Lock', code: 'SG-PDPA' },
  { name: 'MAS Tech Risk Management (SFPT)', type: 'Financial Ledger', icon: 'Activity', code: 'MAS-TRM' }
];
