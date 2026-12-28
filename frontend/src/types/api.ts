export interface Health { status: 'ok'; service: 'trace'; version: string }
export interface Readiness { status: 'ready' | 'unavailable'; database: 'connected' | 'unavailable' }
export interface Summary { active_collaborations?: number; verified_contributions?: number; assessed_work?: number; agents: number; investigations: number; evidence: number; contributions: number; simulations: number }
export interface Collection { items: Record<string, string | null>[]; total: number; capability: 'read_only_foundation' }
export interface RuntimeSettings {
  app_name: string; version: string; synthetic_only: true; database: 'sqlite';
  ollama_enabled: boolean; ollama_model: string; ollama_base_url: string;
  ai_policy: string; autonomous_execution: true; stage: string;
}
export interface Plan {
  capabilities: string[]; reason: string; mode: 'ollama' | 'deterministic';
  fallback_reason: 'disabled' | 'unavailable_or_invalid' | null; executed: false;
}
