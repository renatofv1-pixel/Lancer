import { BrandLockup } from '@/components/brand-lockup'
import { cn } from '@/lib/utils'

/** The title of Lancer's empty chat: the brand lockup, scaled to the window. */
export function Wing({ className }: { className?: string }) {
  return (
    <BrandLockup
      aria-label="Lancer"
      className={cn('flex justify-center text-[length:clamp(1.5rem,5vw,3rem)]', className)}
    />
  )
}
