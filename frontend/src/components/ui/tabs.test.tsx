import { describe, expect, it } from 'vitest'
import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { Tabs } from '@/components/ui/tabs'

const items = [
  { value: 'all', label: 'All', count: 12 },
  { value: 'technique', label: 'Techniques' },
  { value: 'hook', label: 'Hooks' },
]

describe('Tabs', () => {
  it('marks the active tab for assistive technology', () => {
    render(<Tabs items={items} value="technique" onChange={() => {}} />)
    expect(screen.getByRole('tab', { name: /Techniques/ })).toHaveAttribute('aria-selected', 'true')
    expect(screen.getByRole('tab', { name: /All/ })).toHaveAttribute('aria-selected', 'false')
  })

  it('renders the optional count', () => {
    render(<Tabs items={items} value="all" onChange={() => {}} />)
    expect(screen.getByRole('tab', { name: /All/ })).toHaveTextContent('12')
  })

  it('reports the clicked value', async () => {
    let selected = ''
    render(<Tabs items={items} value="all" onChange={(value) => (selected = value)} />)
    await userEvent.click(screen.getByRole('tab', { name: 'Hooks' }))
    expect(selected).toBe('hook')
  })

  it('exposes a tablist', () => {
    render(<Tabs items={items} value="all" onChange={() => {}} />)
    expect(screen.getByRole('tablist')).toBeInTheDocument()
  })
})
