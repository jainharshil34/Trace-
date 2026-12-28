import { create } from 'zustand'

export type Theme = 'dark' | 'light'
function readPreference<T>(key: string, fallback: T): T {
  try { const value = localStorage.getItem(key); return value ? JSON.parse(value) as T : fallback }
  catch { return fallback }
}
function remember(key: string, value: unknown) {
  try { localStorage.setItem(key, JSON.stringify(value)) } catch { /* In-memory preferences still work. */ }
}
interface UiState {
  mobileMenuOpen: boolean
  sidebarCollapsed: boolean
  theme: Theme
  commandOpen: boolean
  draftOpen: boolean
  setMobileMenuOpen: (open: boolean) => void
  toggleSidebar: () => void
  setTheme: (theme: Theme) => void
  setCommandOpen: (open: boolean) => void
  setDraftOpen: (open: boolean) => void
}
const storedTheme = readPreference<string>('trace.theme', 'dark')
export const useUiStore = create<UiState>((set) => ({
  mobileMenuOpen: false,
  sidebarCollapsed: readPreference<boolean>('trace.sidebar-collapsed', false) === true,
  theme: storedTheme === 'light' ? 'light' : 'dark',
  commandOpen: false,
  draftOpen: false,
  setMobileMenuOpen: (open) => set({ mobileMenuOpen: open }),
  toggleSidebar: () => set(state => {
    const sidebarCollapsed = !state.sidebarCollapsed
    remember('trace.sidebar-collapsed', sidebarCollapsed)
    return { sidebarCollapsed }
  }),
  setTheme: (theme) => { remember('trace.theme', theme); set({ theme }) },
  setCommandOpen: (open) => set({ commandOpen: open }),
  setDraftOpen: (open) => set({ draftOpen: open }),
}))
