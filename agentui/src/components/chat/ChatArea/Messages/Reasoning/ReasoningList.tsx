import type { FC } from 'react'
import type { ReasoningProps } from '@/types/os'
import ReasoningStep from './ReasoningStep'

const ReasoningList: FC<ReasoningProps> = ({ reasoning }) => (
  <div className="flex flex-col items-start justify-center gap-2">
    {reasoning.map((step, index) => (
      <ReasoningStep
        key={`${step.title}-${step.action}-${index}`}
        stepTitle={step.title}
        index={index}
      />
    ))}
  </div>
)

export default ReasoningList
