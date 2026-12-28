import { cleanup, render } from '@testing-library/react'
import { createElement } from 'react'
import { afterEach, expect, it } from 'vitest'

import { Wing } from './wing'

afterEach(cleanup)

it('titles the empty chat with the lockup, inked by the theme', () => {
  const { getByRole } = render(createElement(Wing))
  const lockup = getByRole('img', { name: 'Lancer' })

  expect(lockup.textContent).toBe('Lancer AI')
  expect(lockup.querySelector('path')?.getAttribute('fill')).toBe('currentColor')
})
