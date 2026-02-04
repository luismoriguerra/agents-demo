import { memo } from 'react'
import type { ToolCallProps } from '@/types/os'

const ToolCallBadge = memo(({ tools }: ToolCallProps) => (
  <div className="cursor-default rounded-full bg-accent px-2 py-1.5 text-xs">
    <p className="font-dmmono uppercase text-primary/80">{tools.tool_name}</p>
  </div>
))

ToolCallBadge.displayName = 'ToolCallBadge'

export default ToolCallBadge
