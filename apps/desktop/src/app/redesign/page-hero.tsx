import './page-hero.css'

/** The pages that carry a hero (`page-hero.css` sets each one's size): `tide` the agent page,
 *  `stream` Account & Plan, `veil` Machines. */
export type PageHeroArt = 'stream' | 'tide' | 'veil'

/** The brand stripes in the top corner of a page's stage (assets/brand/BRAND.md › Grafismo): purely
 *  decorative, so it is hidden from assistive tech and takes no pointer. Render it as the first
 *  child of the stage after any page sidebar panel; the content after it paints over it. */
export function PageHero({ art }: { art: PageHeroArt }) {
  return (
    <>
      <div aria-hidden className="portal-page-hero" data-art={art} />
      <div aria-hidden className="portal-page-hero-scrim" />
    </>
  )
}
