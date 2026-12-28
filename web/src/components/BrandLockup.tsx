import { cn } from "@/lib/utils";

/** Lance mark, paths copied from `assets/brand/lancer-mark-*.svg`. Painted with
 *  `currentColor` so it is white on the dark brand canvas and follows the text
 *  colour of any other theme. */
function LancerMark({ className }: { className?: string }) {
  return (
    <svg
      aria-hidden
      viewBox="100 101.5 275 275"
      className={className}
      fill="currentColor"
    >
      <path d="M249 163 367 110 314 228 260 227 307 179 297 170 250 217ZM205 219 220 203 245 233 274 257 259 272 226 250ZM209 254 222 267 127 362 108 368 114 349Z" />
    </svg>
  );
}

/** Horizontal lockup: mark + wordmark. */
export function BrandLockup({ className }: { className?: string }) {
  return (
    <div
      className={cn("flex min-w-0 items-center gap-2.5 text-midground", className)}
    >
      <LancerMark className="h-6 w-6 shrink-0" />
      <span className="lancer-wordmark whitespace-nowrap">Lancer AI</span>
    </div>
  );
}
