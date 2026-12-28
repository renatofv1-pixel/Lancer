import { useStore } from '@nanostores/react'
import { Info } from 'lucide-react'
import { Switch, Tooltip } from 'radix-ui'
import { useId } from 'react'

import { DiagonalStripes } from '../components/diagonal-stripes'
import { HackeryButton } from '../components/hackery-button'
import { Lockup } from '../components/lockup'
import { $installGatewayService, startInstall } from '../store'

// Same words as the desktop's `gatewayAutostart` copy (apps/desktop/src/i18n/en_gateway_autostart.ts);
// the desktop this installs opens in the redesigned shell, where the switch lives under System → Startup.
const AUTOSTART_TITLE = 'Run Hermes in the background at login'
const AUTOSTART_TOOLTIP =
  'Routines and phone connections work without opening the app. If this is off, open Hermes after you log in to use them. You can change this anytime in Settings → System → Startup.'

/*
 * Welcome screen.
 *
 * Left-aligned: lockup, then eyebrow → title → one line of copy, with the brand's
 * diagonal stripes on the right, clear of the text.
 *
 * No install-path footer. The default install location is correct for
 * 99% of users; the rest will use the CLI installer with a -HermesHome
 * flag. Showing %LOCALAPPDATA% to grandma is developer-brain.
 *
 * The one option is a single quiet line under Install with its why in an ⓘ tooltip, so the
 * screen stays lockup, sentence, button.
 */
export default function Welcome() {
  const installGatewayService = useStore($installGatewayService)
  const autostartId = useId()

  return (
    <div className="hermes-fade-in flex h-full">
      <div className="flex min-w-0 flex-1 flex-col items-start justify-center px-14 py-10">
        <Lockup className="mb-12" />

        <p className="m-0 mb-3 font-mono text-[0.6875rem] uppercase tracking-[0.08em] text-(--theme-midground)">
          Setup
        </p>
        <h1
          className="m-0 mb-4 text-balance font-['Cinzel',serif] text-[1.75rem] font-semibold uppercase leading-tight tracking-wide text-foreground"
          lang="pt-BR"
        >
          Foco cirúrgico. Execução estratégica.
        </h1>
        <p className="m-0 max-w-md text-pretty text-sm leading-relaxed text-muted-foreground">
          The agent that grows with you. We&rsquo;ll set things up in the background &mdash; takes a few minutes.
        </p>

        <HackeryButton
          className="mt-8 border-primary bg-primary px-8 py-3 text-primary-foreground hover:border-primary hover:bg-primary/90 [&>span:first-child]:text-primary-foreground/55 [&>span:last-child]:text-primary-foreground/55 [&>span:first-child]:group-hover:text-primary-foreground [&>span:last-child]:group-hover:text-primary-foreground"
          label="Install"
          onClick={() => void startInstall()}
        />

        <div className="mt-6 flex items-center gap-2.5" data-slot="gateway-autostart">
          <Switch.Root
            aria-describedby={`${autostartId}-tooltip`}
            aria-labelledby={`${autostartId}-title`}
            checked={installGatewayService}
            className="inline-flex h-4 w-7 shrink-0 cursor-pointer items-center rounded-full bg-foreground/15 p-0.5 ring-1 ring-inset ring-foreground/20 transition-colors focus-visible:outline-hidden focus-visible:ring-2 focus-visible:ring-primary/60 data-[state=checked]:bg-primary/85 data-[state=checked]:ring-transparent"
            id={autostartId}
            onCheckedChange={checked => $installGatewayService.set(checked === true)}
          >
            <Switch.Thumb className="pointer-events-none block size-3 rounded-full bg-background shadow-xs transition-transform data-[state=checked]:translate-x-3 data-[state=checked]:bg-primary-foreground data-[state=unchecked]:translate-x-0" />
          </Switch.Root>
          <label
            className="cursor-pointer select-none text-xs text-muted-foreground"
            htmlFor={autostartId}
            id={`${autostartId}-title`}
          >
            {AUTOSTART_TITLE}
          </label>
          <Tooltip.Provider delayDuration={200}>
            <Tooltip.Root>
              <Tooltip.Trigger asChild>
                <button
                  aria-label="About running Hermes in the background"
                  className="inline-flex size-4 shrink-0 cursor-help items-center justify-center rounded-full text-muted-foreground/70 transition-colors hover:text-foreground focus-visible:text-foreground focus-visible:outline-hidden focus-visible:ring-2 focus-visible:ring-primary/60"
                  type="button"
                >
                  <Info size={14} />
                </button>
              </Tooltip.Trigger>
              <Tooltip.Portal>
                <Tooltip.Content
                  className="z-50 max-w-72 rounded-md bg-foreground px-2.5 py-1.5 text-[0.6875rem] leading-snug text-background shadow-md"
                  collisionPadding={12}
                  side="bottom"
                  sideOffset={6}
                >
                  {AUTOSTART_TOOLTIP}
                  <Tooltip.Arrow className="fill-foreground" height={5} width={10} />
                </Tooltip.Content>
              </Tooltip.Portal>
            </Tooltip.Root>
          </Tooltip.Provider>
          {/* The tooltip text, always in the accessibility tree, so the switch is described without a hover. */}
          <span className="sr-only" id={`${autostartId}-tooltip`}>
            {AUTOSTART_TOOLTIP}
          </span>
        </div>
      </div>
      <DiagonalStripes />
    </div>
  )
}
