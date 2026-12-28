import { createElement } from 'react'

import { findGroupOfPane } from '@/components/pane-shell/tree/model'
import {
  $layoutTree,
  isNarrowViewport,
  registerPaneCloser,
  removeTreePane,
  revealTreePane,
  setTreeSideCollapsed
} from '@/components/pane-shell/tree/store'
import { registry } from '@/contrib/registry'
import type { PluginWorkspaceOptions } from '@/contrib/types'
import { openOverviewPane, OVERVIEW_PANE_ID } from '@/store/overview-pane'
import { $portalShell } from '@/store/shell-variant'
import {
  prepareRegisteredToolPanel,
  registerToolPanelPane,
  unregisterToolPanelPane
} from '@/store/tool-panel-panes'

/** Classic has no tool panel: a companion pane splits off the chat's right edge, so both stay on
 *  screen. A compact window has no room for two columns and keeps the tab. */
function classicCompanionDock(paneId: string): NonNullable<PluginWorkspaceOptions['dock']> {
  if (isNarrowViewport()) {
    return { pane: 'workspace', pos: 'center' }
  }

  // The saved tree keeps a pane that was open at the last quit, and adoption skips panes it already
  // has: one saved as a tab over the chat would come back there instead of beside it.
  const tree = $layoutTree.get()

  if (tree && findGroupOfPane(tree, paneId)?.panes.includes('workspace')) {
    removeTreePane(paneId)
  }

  return { pane: 'workspace', pos: 'right' }
}

/** Open (or re-front) a plugin-rendered workspace tile. `surface === 'tool-panel'` keeps it beside the
 *  chat: in the redesign's right-hand tool panel (HADESK-194), in a split of its own in Classic. */
export function openPluginWorkspace(id: string, options: PluginWorkspaceOptions): () => void {
  const key = (id ?? '').trim()

  if (!key || typeof options?.render !== 'function') {
    throw new Error('openWorkspace: an id and a render function are required')
  }

  const paneId = `plugin-workspace:${key}`
  const companion = options.surface === 'tool-panel'
  const inToolPanel = companion && $portalShell.get()

  if (inToolPanel) {
    registerToolPanelPane(paneId)
  }

  const dispose = registry.register({
    area: 'panes',
    data: {
      approvalScope: options.approvalScope,
      dock:
        options.dock ??
        (inToolPanel
          ? { pane: OVERVIEW_PANE_ID, pos: 'center' }
          : companion
            ? classicCompanionDock(paneId)
            : { pane: 'workspace', pos: 'center' }),
      headerVeto: options.headerVeto,
      minWidth: options.minWidth ?? '22rem',
      placement: inToolPanel ? 'right' : 'main',
      tabLead: options.tabLead,
      uncloseable: options.uncloseable
    },
    id: paneId,
    render: options.headerVeto
      ? () =>
          createElement(
            'div',
            { className: 'flex h-full min-h-0 w-full flex-col', 'data-plugin-page': '' },
            createElement('div', { className: 'relative flex min-h-0 w-full flex-1 flex-col' }, options.render())
          )
      : options.render,
    title: options.title ?? key
  })

  const close = () => {
    registerPaneCloser(paneId)
    unregisterToolPanelPane(paneId)
    dispose()
    removeTreePane(paneId)
    options.onClose?.()
  }

  registerPaneCloser(paneId, close)

  if (inToolPanel) {
    openOverviewPane()
    setTreeSideCollapsed('right', false)
    prepareRegisteredToolPanel(paneId)
  }

  revealTreePane(paneId)

  return close
}
