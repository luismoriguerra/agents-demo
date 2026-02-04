'use client'

import { useStore } from '@/store'
import { useEffect } from 'react'
import EditableInput from '@/components/ui/EditableInput'

interface AuthTokenProps {
  hasEnvToken?: boolean
  envToken?: string
}

const AuthToken = ({ hasEnvToken, envToken }: AuthTokenProps) => {
  const { authToken, setAuthToken } = useStore()

  useEffect(() => {
    // Initialize with environment variable if available and no token is set
    if (hasEnvToken && envToken && !authToken) {
      setAuthToken(envToken)
    }
  }, [authToken, setAuthToken, hasEnvToken, envToken])

  const handleSave = (value: string) => {
    setAuthToken(value.trim())
  }

  const handleClear = () => {
    setAuthToken('')
  }

  return (
    <EditableInput
      value={authToken}
      onSave={handleSave}
      onClear={handleClear}
      label="Auth Token"
      placeholder="NO TOKEN SET"
      hoverText="EDIT TOKEN"
      masked
      showClearButton
      inputType="password"
      inputPlaceholder="Enter authentication token..."
    />
  )
}

export default AuthToken
