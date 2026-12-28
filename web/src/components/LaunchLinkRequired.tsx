import type { CSSProperties } from "react";
import { BrandLockup } from "@/components/BrandLockup";

/** What a tab without a launch-link credential shows: the page itself never carries one. */
export function LaunchLinkRequired() {
  // Rendered without ThemeProvider, so the bands get the brand steel-light here.
  return (
    <main
      className="relative flex h-full flex-col justify-center overflow-y-auto px-6 sm:px-16"
      style={{ "--color-ring": "#8fa8d6" } as CSSProperties}
    >
      <div aria-hidden className="lancer-diagonal hidden md:block" />
      <div className="max-w-md leading-relaxed">
        <BrandLockup className="mb-8" />
        <h1 className="lancer-title mb-4 text-2xl font-semibold uppercase">Open Lancer from your terminal</h1>
        {import.meta.env.DEV ? (
          // `hermes dashboard` signs in the backend's origin, not this dev server's.
          <p>
            Restart the dev server and open the one-use dev link printed in its terminal. That link
            signs this browser tab in.
          </p>
        ) : (
          <p>
            Run <code>hermes dashboard</code> on this computer. It prints a one-use link that signs this
            browser tab in.
          </p>
        )}
      </div>
    </main>
  );
}
