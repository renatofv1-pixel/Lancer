import { cn } from '../lib/utils'

// Horizontal Lancer lockup: the lance mark (assets/brand/lancer-mark-*.svg,
// drawn in the surface's ink so it is navy on light and white on dark) beside
// the Cinzel wordmark.
export function Lockup({ className, ...props }: React.ComponentProps<'div'>) {
  return (
    <div
      aria-label="Lancer AI"
      className={cn('flex items-center gap-3 text-foreground', className)}
      role="img"
      {...props}
    >
      <svg aria-hidden="true" className="size-12 shrink-0" fill="currentColor" viewBox="100 101.5 275 275">
        <path d="M249 163 367 110 314 228 260 227 307 179 297 170 250 217ZM205 219 220 203 245 233 274 257 259 272 226 250ZM209 254 222 267 127 362 108 368 114 349Z" />
      </svg>
      <span className="font-['Cinzel',serif] text-2xl font-bold uppercase tracking-[0.08em] whitespace-nowrap">
        Lancer AI
      </span>
    </div>
  )
}
