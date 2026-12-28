import { cn } from '@/lib/utils'

/** The lance of assets/brand/lancer-mark-*.svg, inline so it takes the surrounding ink. */
export function LanceMark({ className }: { className?: string }) {
  return (
    <svg aria-hidden="true" className={cn('size-[1em] shrink-0', className)} viewBox="100 101.5 275 275">
      <path
        d="M249 163 367 110 314 228 260 227 307 179 297 170 250 217ZM205 219 220 203 245 233 274 257 259 272 226 250ZM209 254 222 267 127 362 108 368 114 349Z"
        fill="currentColor"
      />
    </svg>
  )
}

/**
 * The horizontal lockup: the lance, then "LANCER AI" in Cinzel. Size it with a
 * text size; the gap is the brand's clear space (a quarter of the mark's height).
 */
export function BrandLockup({ className, ...props }: React.ComponentProps<'div'>) {
  return (
    <div
      aria-label="Lancer AI"
      className={cn('inline-flex max-w-full items-center gap-[0.4em] text-xl leading-none text-foreground', className)}
      role="img"
      {...props}
    >
      <LanceMark className="size-[1.6em]" />
      <span
        className="font-[family-name:Cinzel,var(--dt-font-sans)] font-semibold tracking-[0.06em] whitespace-nowrap uppercase"
        translate="no"
      >
        Lancer AI
      </span>
    </div>
  )
}
