import Icon from '@/components/ui/icon'
import { getProviderIcon } from '@/lib/modelProvider'

interface ModelDisplayProps {
  model: string
}

const ModelDisplay = ({ model }: ModelDisplayProps) => (
  <div className="flex h-9 w-full items-center gap-3 rounded-xl border border-primary/15 bg-accent p-3 text-xs font-medium uppercase text-muted">
    {(() => {
      const icon = getProviderIcon(model)
      return icon ? <Icon type={icon} className="shrink-0" size="xs" /> : null
    })()}
    {model}
  </div>
)

export default ModelDisplay
