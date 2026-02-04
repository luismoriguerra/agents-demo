import type { FC } from 'react'
import type { ReferenceData } from '@/types/os'
import ReferenceItem from './ReferenceItem'

interface ReferenceListProps {
  references: ReferenceData[]
}

const ReferenceList: FC<ReferenceListProps> = ({ references }) => (
  <div className="flex flex-col gap-4">
    {references.map((referenceData, index) => (
      <div
        key={`${referenceData.query}-${index}`}
        className="flex flex-col gap-3"
      >
        <div className="flex flex-wrap gap-3">
          {referenceData.references.map((reference, refIndex) => (
            <ReferenceItem
              key={`${reference.name}-${reference.meta_data.chunk}-${refIndex}`}
              reference={reference}
            />
          ))}
        </div>
      </div>
    ))}
  </div>
)

export default ReferenceList
