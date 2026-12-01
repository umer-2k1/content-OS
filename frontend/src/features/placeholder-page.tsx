import { Card } from '@/components/ui/card'

interface PlaceholderProps {
  title: string
  description: string
}

/** Honest empty state for sections that arrive in a later phase. */
export function PlaceholderPage({ title, description }: PlaceholderProps) {
  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-xl font-semibold tracking-tight">{title}</h1>
        <p className="mt-0.5 text-[13px] text-muted">{description}</p>
      </div>
      <Card className="grid min-h-64 place-items-center p-6 text-center text-[13px] text-muted">
        Not built yet — this screen ships in a later phase. See docs/09-roadmap.md.
      </Card>
    </div>
  )
}
