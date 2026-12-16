import { useStore } from '@nanostores/react'
import { useMemo } from 'react'

import { Codicon } from '@/components/ui/codicon'
import { $inboxAvailable } from '@/store/inbox'
import { type InterfaceMode, shownInMode } from '@/store/interface-mode'
import { applySidebarNavPrefs } from '@/store/sidebar-nav'

import { ARTIFACTS_ROUTE, CRON_ROUTE } from '../../routes'
import type { AppView } from '../../routes'
import type { SidebarNavItem } from '../../types'

import { INBOX_NAV_ITEM, InboxNavBadge, inboxNavShown } from './inbox-nav-badge'

// Core navigation rows for the GenAI.mil fork (Hermes Market & external messaging removed).
export const SIDEBAR_NAV: SidebarNavItem[] = [
  {
    id: 'new-session',
    label: '',
    icon: props => <Codicon name="robot" {...props} />,
    action: 'new-session',
    keybindActionId: 'session.new'
  },
  INBOX_NAV_ITEM,
  {
    id: 'artifacts',
    label: '',
    icon: props => <Codicon name="files" {...props} />,
    route: ARTIFACTS_ROUTE,
    keybindActionId: 'nav.artifacts'
  },
  {
    id: 'cron',
    label: '',
    icon: props => <Codicon name="watch" {...props} />,
    route: CRON_ROUTE,
    keybindActionId: 'nav.cron'
  }
]

// Built-in rows light up on their own view; contributed rows at their own route.
const NAV_VIEWS: Partial<Record<string, AppView>> = {
  artifacts: 'artifacts',
  cron: 'cron',
  inbox: 'inbox'
}

export function navItemActive(item: SidebarNavItem, currentView: AppView, pathname: string): boolean {
  if (currentView === 'extension') {
    return Boolean(item.route) && pathname === item.route
  }

  return NAV_VIEWS[item.id] === currentView
}

/** The rows the sidebar shows: built-in + contributed, for this mode, under the user's nav prefs. */
export function useSidebarNavItems(
  contributedNav: SidebarNavItem[],
  interfaceMode: InterfaceMode,
  navPrefs: Parameters<typeof applySidebarNavPrefs>[1]
): SidebarNavItem[] {
  const inboxAvailable = useStore($inboxAvailable)

  return useMemo(
    () =>
      applySidebarNavPrefs(
        [...SIDEBAR_NAV, ...contributedNav].filter(shownInMode(interfaceMode)).filter(inboxNavShown(inboxAvailable)),
        navPrefs
      ),
    [contributedNav, inboxAvailable, interfaceMode, navPrefs]
  )
}

/** What a row carries after its label (the Inbox's unread count). */
export function NavItemTrailing({ item }: { item: SidebarNavItem }) {
  return item.id === INBOX_NAV_ITEM.id ? <InboxNavBadge /> : null
}
