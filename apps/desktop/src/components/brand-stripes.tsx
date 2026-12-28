import { cn } from '@/lib/utils'

// Each band lies between two 45° lines (x + y = from / to) across the corner of a 400 square.
const BANDS = [
  ['#3b5584', 470, 496],
  ['#182d57', 512, 580],
  ['#0b1b3a', 580, 680],
  ['#061024', 680, 800]
] as const

/** The brand's diagonal bands, rising into the bottom-right corner. Decoration only: place it
 *  where no running text sits. */
export function BrandStripes({ className }: { className?: string }) {
  return (
    <svg
      aria-hidden="true"
      className={cn('pointer-events-none absolute right-0 bottom-0 aspect-square', className)}
      viewBox="0 0 400 400"
    >
      {BANDS.map(([fill, from, to]) => (
        <path d={`M${from - 400} 400 400 ${from - 400}V${to - 400}L${to - 400} 400Z`} fill={fill} key={from} />
      ))}
      <path d="M40 400 400 40M56 400 400 56" fill="none" stroke="#3b5584" strokeWidth="1.5" />
    </svg>
  )
}
