import { create } from 'zustand'
import { persist, createJSONStorage } from 'zustand/middleware'

interface EndpointState {
  /** Whether the store has been hydrated from localStorage */
  hydrated: boolean
  /** Selected endpoint URL */
  selectedEndpoint: string
  /** Whether the endpoint is active/reachable */
  isEndpointActive: boolean
  /** Whether the endpoint status is being checked */
  isEndpointLoading: boolean
  /** List of available endpoints (for multi-endpoint support) */
  endpoints: {
    endpoint: string
    id__endpoint: string
  }[]
}

interface EndpointActions {
  setHydrated: () => void
  setSelectedEndpoint: (endpoint: string) => void
  setIsEndpointActive: (isActive: boolean) => void
  setIsEndpointLoading: (isLoading: boolean) => void
  setEndpoints: (endpoints: EndpointState['endpoints']) => void
}

type EndpointStore = EndpointState & EndpointActions

export const useEndpointStore = create<EndpointStore>()(
  persist(
    (set) => ({
      // State
      hydrated: false,
      selectedEndpoint: 'http://localhost:7777',
      isEndpointActive: false,
      isEndpointLoading: true,
      endpoints: [],

      // Actions
      setHydrated: () => set({ hydrated: true }),
      setSelectedEndpoint: (selectedEndpoint) => set({ selectedEndpoint }),
      setIsEndpointActive: (isEndpointActive) => set({ isEndpointActive }),
      setIsEndpointLoading: (isEndpointLoading) => set({ isEndpointLoading }),
      setEndpoints: (endpoints) => set({ endpoints })
    }),
    {
      name: 'endpoint-storage',
      storage: createJSONStorage(() => localStorage),
      partialize: (state) => ({
        selectedEndpoint: state.selectedEndpoint
      }),
      onRehydrateStorage: () => (state) => {
        state?.setHydrated?.()
      }
    }
  )
)
