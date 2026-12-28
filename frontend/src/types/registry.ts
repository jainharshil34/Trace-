export interface Organization { id: string; name: string; slug: string; synthetic: boolean; agent_count: number }
export interface Capability { id: string; slug: string; name: string; description: string; status: 'declared' | 'demonstrated'; verified_contributions: number }
export interface Permission { action: string; scope: string; effect: 'allow' | 'deny'; reason: string }
export interface Identity { id: string; public_key: string; algorithm: 'Ed25519'; epoch: number; issued_at: string; expires_at: string; status: 'active' | 'expired' | 'revoked'; authority: string }
export interface AgentProfile {
  id: string; public_id: string; display_name: string; name: string; description: string;
  organization: { id: string; name: string; slug: string }; agent_version: string; status: string;
  declared_capabilities: Capability[]; demonstrated_capabilities: Capability[]; knowledge_domains: string[];
  allowed_actions: string[]; restricted_actions: string[]; permissions: Permission[]; operational_scope: string[];
  availability: { status: string; max_concurrent_tasks: number; note: string };
  identity: Identity | null; public_identity_key: string | null; verified_task_count: number;
  reputation_by_capability: { capability: string; name: string; score: number | null; verified_contributions: number; status: string }[];
  previous_collaborators: { id: string; name: string; organization: string }[];
  recent_contributions: { id: string; task_id: string; summary: string; verification_status: string; criterion: string | null; created_at: string }[];
  created_at: string; updated_at: string;
}
export interface DirectoryResponse { items: AgentProfile[]; total: number; offset: number; limit: number }
export interface DirectoryFilters { q?: string; capability?: string; organization_id?: string; availability?: string; demonstrated?: boolean; offset?: number; limit?: number }
export interface RegistryNetwork {
  agents: { id: string; public_id: string; name: string; organization_id: string; organization: string; availability: string; status: string }[];
  organizations: { id: string; name: string }[];
  relationships: { id: string; source: string; target: string; task_id: string; verified_at: string }[];
  requests: { id: string; source: string; target: string; status: string; scope: string }[];
}
