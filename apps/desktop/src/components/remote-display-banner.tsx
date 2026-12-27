import { useEffect } from 'react'

import { translateNow } from '@/i18n'
import { notify } from '@/store/notifications'

const DISMISSED_KEY = 'hermes.desktop.remoteDisplayBannerDismissedReason'

// GPU acceleration is disabled under remote display (RDP/VNC/etc) to avoid
// flicker. Surfaces once per launch as a persistent toast through the shared
// notification stack — was a hand-rolled second top-center card at these same
// exact fixed coordinates, which could overlap a real toast. Dismissing it
// remembers that reason so the same notice does not cover the webapp on
// every reload; a different remote-display reason still surfaces.
export function RemoteDisplayBanner() {
  useEffect(() => {
    void window.hermesDesktop?.getRemoteDisplayReason?.().then(reason => {
      if (!reason) {
        return
      }

      try {
        if (window.localStorage.getItem(DISMISSED_KEY) === reason) {
          return
        }
      } catch {
        // Storage unavailable: fall through and show the notice once.
      }

      notify({
        durationMs: 0,
        id: 'remote-display-banner',
        kind: 'info',
        message: translateNow('remoteDisplayBanner.message', reason),
        onDismiss: () => {
          try {
            window.localStorage.setItem(DISMISSED_KEY, reason)
          } catch {
            // Nothing to persist to; dismissal still works for this launch.
          }
        },
        placement: 'default'
      })
    })
  }, [])

  return null
}
