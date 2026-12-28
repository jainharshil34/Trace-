import { useQuery } from '@tanstack/react-query'
import { api } from '@/services/api'

export type Resource = Parameters<typeof api.collection>[0]
const polling = { refetchInterval: 15000, retry: 1 } as const

export function useHealth() {
  return useQuery({ queryKey: ['health'], queryFn: api.health, ...polling })
}
export function useReadiness() {
  return useQuery({ queryKey: ['ready'], queryFn: api.ready, ...polling })
}
export function useSummary() {
  return useQuery({ queryKey: ['summary'], queryFn: api.summary, ...polling })
}

export function useSettings() {
  return useQuery({ queryKey: ['settings'], queryFn: api.settings, ...polling })
}
export function useCollection(resource: Resource) {
  return useQuery({ queryKey: ['collection', resource], queryFn: () => api.collection(resource), ...polling })
}
