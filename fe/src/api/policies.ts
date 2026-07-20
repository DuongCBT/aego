import type { Policy } from "../types";
import { apiClient } from "./client";

// Wire shape from be/api/schemas/policy.py::PolicyResponse.
export type BackendPolicyStatus = "DRAFT" | "IN_REVIEW" | "APPROVED" | "ACTIVE" | "SUSPENDED" | "ARCHIVED";
export type BackendSeverity = "LOW" | "MEDIUM" | "HIGH" | "CRITICAL";

export interface BackendPolicy {
  id: string;
  workspace_id: string;
  name: string;
  description: string | null;
  severity: BackendSeverity;
  status: BackendPolicyStatus;
  current_version: number;
  owner_id: string;
  created_at: string;
  updated_at: string;
}

interface BackendPolicyList {
  items: BackendPolicy[];
  page: number;
  size: number;
  total_elements: number;
  total_pages: number;
}

// The frontend's Policy type still embeds nodes/connections/history/findings
// (see fe/src/types.ts), which the backend exposes through separate
// endpoints (Builder graph, Policy Versions, AI Suggestions). Until each
// consuming component is rewired to fetch its own slice (tracked
// component-by-component), this adapter fills those fields with empty
// placeholders rather than fabricated data - "no mock data" means no fake
// content, not that every field must be populated on day one.
export function toAppPolicy(backend: BackendPolicy): Policy {
  return {
    id: backend.id,
    name: backend.name,
    description: backend.description ?? "",
    status: backendStatusToAppStatus(backend.status),
    version: `v${backend.current_version}.0.0`,
    industry: "Enterprise",
    frameworks: [],
    nodes: [],
    connections: [],
    riskScore: 0,
    lastModifiedBy: backend.owner_id,
    createdAt: backend.created_at,
    updatedAt: backend.updated_at,
    history: [],
    findings: [],
  };
}

// Phase 1 simplification: the frontend's 3-state status union doesn't map
// 1:1 onto the backend's 6-state lifecycle (DRAFT/IN_REVIEW/APPROVED/
// ACTIVE/SUSPENDED/ARCHIVED). IN_REVIEW/APPROVED/SUSPENDED/ARCHIVED all
// collapse to 'Disabled' until PolicyManagement.tsx is rewired with real
// per-status transition actions instead of a single generic status field.
export function backendStatusToAppStatus(status: BackendPolicyStatus): Policy["status"] {
  if (status === "ACTIVE") return "Active";
  if (status === "DRAFT") return "Draft";
  return "Disabled";
}

export interface ListPoliciesParams {
  status?: BackendPolicyStatus;
  search?: string;
  page?: number;
  size?: number;
}

export async function listPolicies(params: ListPoliciesParams = {}): Promise<{ policies: Policy[]; total: number }> {
  const data = await apiClient.get<BackendPolicyList>("/policies", {
    status: params.status,
    search: params.search,
    page: params.page ?? 0,
    size: params.size ?? 100,
  });
  return { policies: data.items.map(toAppPolicy), total: data.total_elements };
}

export async function getPolicy(id: string): Promise<Policy> {
  const data = await apiClient.get<BackendPolicy>(`/policies/${id}`);
  return toAppPolicy(data);
}

export async function createPolicy(
  name: string,
  description: string | null,
  severity: BackendSeverity = "MEDIUM",
): Promise<Policy> {
  const data = await apiClient.post<BackendPolicy>("/policies", { name, description, severity });
  return toAppPolicy(data);
}

export async function deletePolicy(id: string): Promise<void> {
  await apiClient.delete(`/policies/${id}`);
}

export async function clonePolicy(id: string): Promise<Policy> {
  const data = await apiClient.post<BackendPolicy>(`/policies/${id}/clone`);
  return toAppPolicy(data);
}

async function lifecycleAction(id: string, action: string): Promise<Policy> {
  const data = await apiClient.post<BackendPolicy>(`/policies/${id}/${action}`);
  return toAppPolicy(data);
}

export const submitPolicy = (id: string) => lifecycleAction(id, "submit");
export const approvePolicy = (id: string) => lifecycleAction(id, "approve");
export const rejectPolicy = (id: string) => lifecycleAction(id, "reject");
export const activatePolicy = (id: string) => lifecycleAction(id, "activate");
export const suspendPolicy = (id: string) => lifecycleAction(id, "suspend");
export const resumePolicy = (id: string) => lifecycleAction(id, "resume");
export const archivePolicy = (id: string) => lifecycleAction(id, "archive");
