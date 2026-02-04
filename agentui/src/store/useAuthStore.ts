import { create } from 'zustand'
import { persist, createJSONStorage } from 'zustand/middleware'

interface AuthState {
  /** Authentication token */
  authToken: string
}

interface AuthActions {
  setAuthToken: (token: string) => void
  clearAuthToken: () => void
}

type AuthStore = AuthState & AuthActions

export const useAuthStore = create<AuthStore>()(
  persist(
    (set) => ({
      // State
      authToken: '',

      // Actions
      setAuthToken: (authToken) => set({ authToken }),
      clearAuthToken: () => set({ authToken: '' })
    }),
    {
      name: 'auth-storage',
      storage: createJSONStorage(() => localStorage),
      partialize: (state) => ({
        authToken: state.authToken
      })
    }
  )
)
