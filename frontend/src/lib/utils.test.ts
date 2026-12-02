import { describe, expect, it } from 'vitest'
import { formatDate } from '@/lib/utils'

describe('formatDate', () => {
  it('returns a dash for missing values', () => {
    expect(formatDate(null)).toBe('—')
    expect(formatDate(undefined)).toBe('—')
    expect(formatDate('')).toBe('—')
  })

  it('returns a dash for unparseable input', () => {
    expect(formatDate('not-a-date')).toBe('—')
  })

  it('formats a valid ISO date', () => {
    expect(formatDate('2026-12-04T09:00:00Z')).toMatch(/4 Dec 2026/)
  })

  it('accepts a Date instance', () => {
    expect(formatDate(new Date('2026-01-15T12:00:00Z'))).toMatch(/15 Jan 2026/)
  })
})
