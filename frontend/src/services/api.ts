import type { Collection, Health, Plan, Readiness, RuntimeSettings, Summary } from '@/types/api'
import type { AgentProfile, DirectoryFilters, DirectoryResponse, Organization, RegistryNetwork } from '@/types/registry'

const baseUrl = (import.meta.env.VITE_API_BASE_URL || '/api').replace(/\/$/, '')

export class ApiError extends Error {
  readonly status?: number
  constructor(message: string, status?: number) { super(message); this.name = 'ApiError'; this.status = status }
}

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  let response: Response
  try {
    response = await fetch(`${baseUrl}${path}`, { ...options, signal: AbortSignal.timeout(path === '/assist/plan' ? 200000 : 15000) })
  } catch { throw new ApiError('The local backend could not be reached. Check that it is running on port 8000.') }
  if (!response.ok) {
    let detail = `The backend returned HTTP ${response.status}.`
    try { const body = await response.json() as { detail?: unknown }; if (typeof body.detail === 'string') detail = body.detail } catch { /* Keep the HTTP status if no JSON detail is present. */ }
    throw new ApiError(detail, response.status)
  }
  try { return await response.json() as T }
  catch { throw new ApiError('The backend returned an unreadable response.') }
}

export const api = {
  registry: {
    directory: (filters: DirectoryFilters = {}) => {
      const params = new URLSearchParams()
      Object.entries(filters).forEach(([key, value]) => { if (value !== undefined && value !== '') params.set(key, String(value)) })
      return request<DirectoryResponse>(`/registry/agents?${params}`)
    },
    agent: (id: string) => request<AgentProfile>(`/registry/agents/${encodeURIComponent(id)}`),
    organizations: () => request<{ items: Organization[]; total: number }>('/registry/organizations'),
    capabilities: () => request<{ items: { slug: string; name: string; agents: number }[] }>('/registry/capabilities'),
    network: () => request<RegistryNetwork>('/network'),
  },
  health: () => request<Health>('/health'),
  ready: () => request<Readiness>('/ready'),
  summary: () => request<Summary>('/overview'),
  collection: (resource: 'agents' | 'investigations' | 'evidence' | 'trust' | 'simulations') => request<Collection>(`/${resource}`),
  settings: () => request<RuntimeSettings>('/settings'),
  plan: (objective: string) => request<Plan>('/assist/plan', {
    method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ objective }),
  }),
}
