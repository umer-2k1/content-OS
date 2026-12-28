import {
  BarChart3,
  Flame,
  Calendar,
  KanbanSquare,
  LayoutDashboard,
  Library,
  Music,
  NotebookPen,
  Settings,
  Sparkles,
  Users,
} from 'lucide-react'

export interface NavItem {
  to: string
  label: string
  icon: React.ComponentType<{ className?: string }>
  /** shown in the mobile bottom bar */
  primary?: boolean
}

export const mainNav: NavItem[] = [
  { to: '/', label: 'Dashboard', icon: LayoutDashboard, primary: true },
  { to: '/library', label: 'Library', icon: Library, primary: true },
  { to: '/pipeline', label: 'Pipeline', icon: KanbanSquare, primary: true },
  { to: '/calendar', label: 'Calendar', icon: Calendar, primary: true },
  { to: '/music', label: 'Music', icon: Music },
  { to: '/creators', label: 'Creators', icon: Users },
  { to: '/notes', label: 'Notes', icon: NotebookPen },
  { to: '/hooks', label: 'Hooks', icon: Flame },
  { to: '/analytics', label: 'Analytics', icon: BarChart3 },
  { to: '/ai', label: 'AI & Models', icon: Sparkles },
  { to: '/settings', label: 'Settings', icon: Settings },
]
