import { describe, expect, it, vi } from 'vitest'
import { render, screen } from '@testing-library/react'

// the card only needs Link to produce an href; the real router is not under test
vi.mock('@tanstack/react-router', () => ({
  Link: ({
    to,
    params,
    children,
    ...rest
  }: {
    to: string
    params?: Record<string, string>
    children: React.ReactNode
  }) => {
    const href = Object.entries(params ?? {}).reduce(
      (path, [key, value]) => path.replace(`$${key}`, value),
      to,
    )
    return (
      <a href={href} {...rest}>
        {children}
      </a>
    )
  },
}))
import { ContentCard } from '@/features/library/content-card'
import type { ContentItem } from '@/features/library/library-api'

const item: ContentItem = {
  id: 'a1b2c3d4-0001-4111-8111-111111111111',
  slug: 'reel-101',
  title: 'Snowflake Cortex: AI SQL that just works',
  source_platform: 'instagram',
  source_kind: 'reel',
  source_url: 'https://www.instagram.com/reel/DgZt5KqJM1T/',
  creator_name: '@datawithbaraa',
  caption: null,
  thumbnail_url: 'https://res.cloudinary.com/demo/image/upload/sample.jpg',
  duration_seconds: 42,
  summary: 'Screen demo of natural language to SQL.',
  hook: null,
  stage: 'idea',
  priority: 'high',
  processing: 'done',
  processing_error: null,
  due_at: null,
  scheduled_for: null,
  notes: null,
  why_saved: 'Good 40s demo format',
  created_at: '2026-12-01T10:00:00Z',
  updated_at: '2026-12-01T10:00:00Z',
}

function renderCard(overrides: Partial<ContentItem> = {}) {
  return render(<ContentCard item={{ ...item, ...overrides }} />)
}

describe('ContentCard', () => {
  it('shows the title, creator and duration', () => {
    renderCard()
    expect(screen.getByText(item.title)).toBeInTheDocument()
    expect(screen.getByText('@datawithbaraa')).toBeInTheDocument()
    expect(screen.getByText('0:42')).toBeInTheDocument()
  })

  it('links to the detail page rather than the source', () => {
    renderCard()
    const link = screen.getByRole('link', { name: /Open Snowflake/ })
    expect(link).toHaveAttribute('href', '/library/a1b2c3d4-0001-4111-8111-111111111111')
  })

  it('shows stage and priority badges', () => {
    renderCard()
    expect(screen.getByText('Idea')).toBeInTheDocument()
    expect(screen.getByText('High')).toBeInTheDocument()
  })

  it('flags a failed enrichment', () => {
    renderCard({ processing: 'failed' })
    expect(screen.getByText('Metadata failed')).toBeInTheDocument()
  })

  it('prefers the saved reason over the summary', () => {
    renderCard()
    expect(screen.getByText('Good 40s demo format')).toBeInTheDocument()
  })

  it('falls back to the summary when there is no saved reason', () => {
    renderCard({ why_saved: null })
    expect(screen.getByText('Screen demo of natural language to SQL.')).toBeInTheDocument()
  })

  it('renders without a thumbnail', () => {
    renderCard({ thumbnail_url: null })
    expect(screen.queryByRole('img')).not.toBeInTheDocument()
  })
})
