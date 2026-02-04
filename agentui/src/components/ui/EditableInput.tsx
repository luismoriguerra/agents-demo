'use client'

import { useState, useEffect, type FC, type ReactNode } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import { Button } from '@/components/ui/button'
import Icon from '@/components/ui/icon'

interface EditableInputProps {
  /** Current value */
  value: string
  /** Callback when value is saved */
  onSave: (value: string) => void
  /** Optional callback when value is cleared */
  onClear?: () => void
  /** Label shown above the input */
  label?: string
  /** Placeholder shown when no value is set */
  placeholder?: string
  /** Text shown when hovering (e.g., "EDIT TOKEN") */
  hoverText?: string
  /** Whether to mask the value with asterisks */
  masked?: boolean
  /** Maximum length for truncation in display mode */
  maxDisplayLength?: number
  /** Optional validation function */
  validate?: (value: string) => boolean
  /** Error message to show when validation fails */
  validationErrorMessage?: string
  /** Show a status indicator dot */
  showStatusIndicator?: boolean
  /** Status indicator active state */
  isStatusActive?: boolean
  /** Show clear button when value exists */
  showClearButton?: boolean
  /** Show refresh button */
  showRefreshButton?: boolean
  /** Callback for refresh button */
  onRefresh?: () => Promise<void>
  /** Custom action button */
  actionButton?: ReactNode
  /** Input type (text or password) */
  inputType?: 'text' | 'password'
  /** Placeholder text for input field */
  inputPlaceholder?: string
}

const EditableInput: FC<EditableInputProps> = ({
  value,
  onSave,
  onClear,
  label,
  placeholder = 'NO VALUE SET',
  hoverText = 'EDIT',
  masked = false,
  maxDisplayLength = 21,
  validate,
  validationErrorMessage,
  showStatusIndicator = false,
  isStatusActive = false,
  showClearButton = false,
  showRefreshButton = false,
  onRefresh,
  actionButton,
  inputType = 'text',
  inputPlaceholder
}) => {
  const [isEditing, setIsEditing] = useState(false)
  const [localValue, setLocalValue] = useState(value)
  const [isMounted, setIsMounted] = useState(false)
  const [isHovering, setIsHovering] = useState(false)
  const [isRotating, setIsRotating] = useState(false)

  useEffect(() => {
    setLocalValue(value)
    setIsMounted(true)
  }, [value])

  const handleSave = () => {
    if (validate && !validate(localValue)) {
      return
    }
    const cleanValue = localValue.trim()
    onSave(cleanValue)
    setIsEditing(false)
    setIsHovering(false)
  }

  const handleCancel = () => {
    setLocalValue(value)
    setIsEditing(false)
    setIsHovering(false)
  }

  const handleKeyDown = (e: React.KeyboardEvent<HTMLInputElement>) => {
    if (e.key === 'Enter') {
      handleSave()
    } else if (e.key === 'Escape') {
      handleCancel()
    }
  }

  const handleRefresh = async () => {
    if (!onRefresh) return
    setIsRotating(true)
    await onRefresh()
    setTimeout(() => setIsRotating(false), 500)
  }

  const handleClear = () => {
    onClear?.()
    setLocalValue('')
  }

  const getDisplayValue = (): string => {
    if (!value) return placeholder

    if (masked) {
      const asterisks = '*'.repeat(Math.min(value.length, 20))
      return value.length > 20 ? `${asterisks}...` : asterisks
    }

    if (value.length > maxDisplayLength) {
      return `${value.slice(0, maxDisplayLength)}...`
    }

    return value
  }

  const getStatusColor = () => (isStatusActive ? 'bg-positive' : 'bg-destructive')

  return (
    <div className="flex flex-col items-start gap-2">
      {label && (
        <div className="text-xs font-medium uppercase text-primary">{label}</div>
      )}
      {isEditing ? (
        <div className="flex w-full items-center gap-1">
          <input
            type={inputType}
            value={localValue}
            onChange={(e) => setLocalValue(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder={inputPlaceholder}
            className="flex h-9 w-full items-center text-ellipsis rounded-xl border border-primary/15 bg-accent p-3 text-xs font-medium text-muted placeholder:text-muted/50"
            autoFocus
          />
          <Button
            variant="ghost"
            size="icon"
            onClick={handleSave}
            className="hover:cursor-pointer hover:bg-transparent"
          >
            <Icon type="save" size="xs" />
          </Button>
        </div>
      ) : (
        <div className="flex w-full items-center gap-1">
          <motion.div
            className="relative flex h-9 w-full cursor-pointer items-center justify-between rounded-xl border border-primary/15 bg-accent p-3 uppercase"
            onMouseEnter={() => setIsHovering(true)}
            onMouseLeave={() => setIsHovering(false)}
            onClick={() => setIsEditing(true)}
            transition={{ type: 'spring', stiffness: 400, damping: 10 }}
          >
            <AnimatePresence mode="wait">
              {isHovering ? (
                <motion.div
                  key="hover-state"
                  className="absolute inset-0 flex items-center justify-center"
                  initial={{ opacity: 0 }}
                  animate={{ opacity: 1 }}
                  exit={{ opacity: 0 }}
                  transition={{ duration: 0.2 }}
                >
                  <p className="flex items-center gap-2 whitespace-nowrap text-xs font-medium text-primary">
                    <Icon type="edit" size="xxs" /> {hoverText}
                  </p>
                </motion.div>
              ) : (
                <motion.div
                  key="display-state"
                  className="absolute inset-0 flex items-center justify-between px-3"
                  initial={{ opacity: 0 }}
                  animate={{ opacity: 1 }}
                  exit={{ opacity: 0 }}
                  transition={{ duration: 0.2 }}
                >
                  <p className="text-xs font-medium text-muted">
                    {isMounted ? getDisplayValue() : placeholder}
                  </p>
                  {showStatusIndicator && (
                    <div
                      className={`size-2 shrink-0 rounded-full ${getStatusColor()}`}
                    />
                  )}
                </motion.div>
              )}
            </AnimatePresence>
          </motion.div>
          {showRefreshButton && onRefresh && (
            <Button
              variant="ghost"
              size="icon"
              onClick={handleRefresh}
              className="hover:cursor-pointer hover:bg-transparent"
            >
              <motion.div
                key={isRotating ? 'rotating' : 'idle'}
                animate={{ rotate: isRotating ? 360 : 0 }}
                transition={{ duration: 0.5, ease: 'easeInOut' }}
              >
                <Icon type="refresh" size="xs" />
              </motion.div>
            </Button>
          )}
          {showClearButton && value && (
            <Button
              variant="ghost"
              size="icon"
              onClick={handleClear}
              className="hover:cursor-pointer hover:bg-transparent"
              title="Clear"
            >
              <Icon type="x" size="xs" />
            </Button>
          )}
          {actionButton}
        </div>
      )}
    </div>
  )
}

export default EditableInput
