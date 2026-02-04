'use client'

import { useStore } from '@/store'
import useChatActions from '@/hooks/useChatActions'
import { useQueryState } from 'nuqs'
import { isValidUrl } from '@/lib/utils'
import { toast } from 'sonner'
import EditableInput from '@/components/ui/EditableInput'

const EndpointInput = () => {
  const {
    selectedEndpoint,
    isEndpointActive,
    setSelectedEndpoint,
    setAgents,
    setSessionsData,
    setMessages
  } = useStore()
  const { initialize } = useChatActions()
  const [, setAgentId] = useQueryState('agent')
  const [, setSessionId] = useQueryState('session')

  const handleSave = (value: string) => {
    if (!isValidUrl(value)) {
      toast.error('Please enter a valid URL')
      return
    }
    const cleanEndpoint = value.replace(/\/$/, '').trim()
    setSelectedEndpoint(cleanEndpoint)
    setAgentId(null)
    setSessionId(null)
    setAgents([])
    setSessionsData([])
    setMessages([])
  }

  const handleRefresh = async () => {
    await initialize()
  }

  return (
    <EditableInput
      value={selectedEndpoint}
      onSave={handleSave}
      label="AgentOS"
      placeholder="NO ENDPOINT ADDED"
      hoverText="EDIT AGENTOS"
      maxDisplayLength={21}
      showStatusIndicator
      isStatusActive={isEndpointActive}
      showRefreshButton
      onRefresh={handleRefresh}
      validate={(value) => isValidUrl(value)}
    />
  )
}

export default EndpointInput
