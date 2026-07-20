import { apiClient, clearTokens, setTokens } from "./client";

export interface TokenResponse {
  access_token: string;
  refresh_token: string;
  expires_in: number;
  token_type: string;
}

export interface MeResponse {
  id: string;
  workspace_id: string;
  username: string;
  email: string;
  full_name: string;
  status: string;
  last_login: string | null;
  roles: string[];
  permissions: string[];
}

export async function login(email: string, password: string): Promise<MeResponse> {
  const tokens = await apiClient.postSkipAuth<TokenResponse>("/auth/login", { email, password });
  setTokens(tokens.access_token, tokens.refresh_token);
  try {
    return await fetchMe();
  } catch (err) {
    clearTokens();
    throw err;
  }
}

export function fetchMe(): Promise<MeResponse> {
  return apiClient.get<MeResponse>("/auth/me");
}

export async function logout(): Promise<void> {
  try {
    await apiClient.post("/auth/logout", {});
  } finally {
    clearTokens();
  }
}
