// init_collections.js
// MongoDB collections, $jsonSchema validators, and indexes for AEGO.
// Source of truth: docs/05-database/06-mongodb-schema.md
//
// Run with:  mongosh "mongodb://localhost:27017/aego" init_collections.js
// Idempotent: creates collections if missing, otherwise updates the validator;
// createIndex() is a no-op when the index already exists.
//
// Conventions (docs/05-database/06-mongodb-schema.md):
//   - collections: snake_case plural; fields: camelCase
//   - every document carries schemaVersion for application-managed evolution
//   - cross-database references to PostgreSQL are UUID strings
//   - published documents are immutable: new versions create new documents

const UUID_PATTERN =
  "^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$";

function ensureCollection(name, validator) {
  const exists = db.getCollectionNames().includes(name);
  if (!exists) {
    db.createCollection(name, {
      validator: validator,
      validationLevel: "moderate", // legacy docs readable during schema evolution
      validationAction: "error",
    });
    print(`created collection: ${name}`);
  } else {
    db.runCommand({ collMod: name, validator: validator, validationLevel: "moderate" });
    print(`updated validator: ${name}`);
  }
}

// ---------------------------------------------------------------------------
// policy_documents - complete, immutable policy snapshot for one PolicyVersion
// ---------------------------------------------------------------------------
ensureCollection("policy_documents", {
  $jsonSchema: {
    bsonType: "object",
    required: ["schemaVersion", "policyVersionId", "workspaceId", "metadata", "rules", "createdAt", "createdBy"],
    properties: {
      schemaVersion: { bsonType: "int", minimum: 1 },
      policyVersionId: { bsonType: "string", pattern: UUID_PATTERN },
      workspaceId: { bsonType: "string", pattern: UUID_PATTERN },
      metadata: {
        bsonType: "object",
        required: ["name", "severity"],
        properties: {
          name: { bsonType: "string", maxLength: 255 },
          severity: { enum: ["LOW", "MEDIUM", "HIGH", "CRITICAL"] },
        },
      },
      rules: { bsonType: "array", items: { bsonType: "object" } },
      actions: { bsonType: "array", items: { bsonType: "object" } },
      exceptions: { bsonType: "array", items: { bsonType: "object" } },
      createdAt: { bsonType: "date" },
      createdBy: { bsonType: "string", pattern: UUID_PATTERN },
    },
  },
});
// One snapshot per policy version.
db.policy_documents.createIndex({ policyVersionId: 1 }, { unique: true, name: "uq_policy_documents_version" });
db.policy_documents.createIndex({ workspaceId: 1 }, { name: "idx_policy_documents_workspace" });
db.policy_documents.createIndex({ createdAt: -1 }, { name: "idx_policy_documents_created" });

// ---------------------------------------------------------------------------
// builder_documents - React Flow canvas (nodes/edges/viewport) per PolicyVersion
// ---------------------------------------------------------------------------
ensureCollection("builder_documents", {
  $jsonSchema: {
    bsonType: "object",
    required: ["schemaVersion", "policyVersionId", "nodes", "edges", "updatedAt"],
    properties: {
      schemaVersion: { bsonType: "int", minimum: 1 },
      policyVersionId: { bsonType: "string", pattern: UUID_PATTERN },
      nodes: { bsonType: "array", items: { bsonType: "object" } },
      edges: { bsonType: "array", items: { bsonType: "object" } },
      viewport: { bsonType: "object" },
      layout: { bsonType: "object" },
      updatedAt: { bsonType: "date" },
    },
  },
});
db.builder_documents.createIndex({ policyVersionId: 1 }, { unique: true, name: "uq_builder_documents_version" });
db.builder_documents.createIndex({ updatedAt: -1 }, { name: "idx_builder_documents_updated" });

// ---------------------------------------------------------------------------
// ai_conversations - one AI chat session
// ---------------------------------------------------------------------------
ensureCollection("ai_conversations", {
  $jsonSchema: {
    bsonType: "object",
    required: ["workspaceId", "userId", "title", "status", "createdAt", "updatedAt"],
    properties: {
      workspaceId: { bsonType: "string", pattern: UUID_PATTERN },
      userId: { bsonType: "string", pattern: UUID_PATTERN },
      title: { bsonType: "string", maxLength: 512 },
      status: { enum: ["ACTIVE", "ARCHIVED"] },
      createdAt: { bsonType: "date" },
      updatedAt: { bsonType: "date" },
    },
  },
});
db.ai_conversations.createIndex({ workspaceId: 1, updatedAt: -1 }, { name: "idx_ai_conversations_workspace" });
db.ai_conversations.createIndex({ userId: 1, updatedAt: -1 }, { name: "idx_ai_conversations_user" });

// ---------------------------------------------------------------------------
// ai_messages - individual turns of a conversation
// ---------------------------------------------------------------------------
ensureCollection("ai_messages", {
  $jsonSchema: {
    bsonType: "object",
    required: ["conversationId", "role", "content", "createdAt"],
    properties: {
      conversationId: { bsonType: "objectId" },
      role: { enum: ["USER", "ASSISTANT", "SYSTEM"] },
      content: { bsonType: "string" },
      tokens: { bsonType: ["int", "null"] },
      createdAt: { bsonType: "date" },
    },
  },
});
db.ai_messages.createIndex({ conversationId: 1, createdAt: 1 }, { name: "idx_ai_messages_conversation" });

// ---------------------------------------------------------------------------
// ai_suggestions - structured AI output linked to a policy version
// ---------------------------------------------------------------------------
ensureCollection("ai_suggestions", {
  $jsonSchema: {
    bsonType: "object",
    required: ["policyVersionId", "type", "content", "createdAt"],
    properties: {
      policyVersionId: { bsonType: "string", pattern: UUID_PATTERN },
      type: { enum: ["POLICY", "RULE", "OPTIMIZATION", "COMPLIANCE", "EXPLANATION", "RECOMMENDATION"] },
      status: { enum: ["GENERATED", "REVIEWED", "ACCEPTED", "REJECTED"] },
      confidence: { bsonType: ["double", "int", "null"], minimum: 0, maximum: 1 },
      content: { bsonType: "object" },
      references: { bsonType: "array", items: { bsonType: "object" } },
      createdAt: { bsonType: "date" },
    },
  },
});
db.ai_suggestions.createIndex({ policyVersionId: 1 }, { name: "idx_ai_suggestions_version" });
db.ai_suggestions.createIndex({ type: 1, createdAt: -1 }, { name: "idx_ai_suggestions_type" });

// ---------------------------------------------------------------------------
// policy_templates - reusable compliance templates (replaces the hardcoded
// COMPLIANCE_TEMPLATES array currently living in the frontend)
// ---------------------------------------------------------------------------
ensureCollection("policy_templates", {
  $jsonSchema: {
    bsonType: "object",
    required: ["schemaVersion", "name", "category", "createdAt"],
    properties: {
      schemaVersion: { bsonType: "int", minimum: 1 },
      name: { bsonType: "string", maxLength: 255 },
      category: { bsonType: "string", maxLength: 128 },
      frameworkCode: { bsonType: ["string", "null"] }, // compliance_frameworks.code
      description: { bsonType: ["string", "null"] },
      builder: { bsonType: "object" },
      policy: { bsonType: "object" },
      createdAt: { bsonType: "date" },
      updatedAt: { bsonType: ["date", "null"] },
    },
  },
});
db.policy_templates.createIndex({ name: 1 }, { unique: true, name: "uq_policy_templates_name" });
db.policy_templates.createIndex({ category: 1 }, { name: "idx_policy_templates_category" });
db.policy_templates.createIndex({ frameworkCode: 1 }, { name: "idx_policy_templates_framework" });

// ---------------------------------------------------------------------------
// prompt_templates - versioned AI prompt library (prompts are governed,
// version-controlled assets per docs/08-ai/02-prompt-strategy.md)
// ---------------------------------------------------------------------------
ensureCollection("prompt_templates", {
  $jsonSchema: {
    bsonType: "object",
    required: ["name", "version", "systemPrompt", "createdAt"],
    properties: {
      name: { bsonType: "string", maxLength: 128 },
      version: { bsonType: "int", minimum: 1 },
      systemPrompt: { bsonType: "string" },
      userPrompt: { bsonType: ["string", "null"] },
      variables: { bsonType: "array", items: { bsonType: "string" } },
      status: { enum: ["ACTIVE", "RETIRED"] },
      createdAt: { bsonType: "date" },
    },
  },
});
// Historical prompt versions are retained for audit - unique per (name, version).
db.prompt_templates.createIndex({ name: 1, version: 1 }, { unique: true, name: "uq_prompt_templates_name_version" });

// ---------------------------------------------------------------------------
// knowledge_cache - temporary AI retrieval cache; TTL-expired automatically.
// Persistent business documents must never use TTL (docs/05-database/03-index-strategy.md).
// ---------------------------------------------------------------------------
ensureCollection("knowledge_cache", {
  $jsonSchema: {
    bsonType: "object",
    required: ["cacheKey", "content", "expiresAt"],
    properties: {
      cacheKey: { bsonType: "string" },
      workspaceId: { bsonType: ["string", "null"], pattern: UUID_PATTERN },
      content: { bsonType: "object" },
      expiresAt: { bsonType: "date" },
    },
  },
});
db.knowledge_cache.createIndex({ cacheKey: 1 }, { unique: true, name: "uq_knowledge_cache_key" });
db.knowledge_cache.createIndex({ expiresAt: 1 }, { expireAfterSeconds: 0, name: "ttl_knowledge_cache" });

print("AEGO MongoDB schema initialization complete.");
