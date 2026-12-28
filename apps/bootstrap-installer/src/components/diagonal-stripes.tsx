import { cn } from '../lib/utils'

// Flat 45° stripes rising to the right, with hairlines parallel to them.
// Decoration only: it sits beside the copy, never behind it.
export function DiagonalStripes({ className }: { className?: string }) {
  return (
    <svg
      aria-hidden="true"
      className={cn('pointer-events-none h-full w-64 shrink-0', className)}
      preserveAspectRatio="xMaxYMid slice"
      viewBox="0 0 256 620"
    >
      <path d="M0 620 256 364V474L110 620Z" fill="#3b5584" />
      <path d="M110 620 256 474V620Z" fill="#182d57" />
      <path d="M0 500 256 244V364L0 620Z" fill="#061024" />
      <path d="M0 430 256 174V244L0 500Z" fill="#182d57" />
      <path d="M0 390 256 134M0 370 256 114" fill="none" stroke="#3b5584" strokeWidth="1.5" />
    </svg>
  )
}
