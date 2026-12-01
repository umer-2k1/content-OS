import { cva, type VariantProps } from 'class-variance-authority'
import { cn } from '@/lib/utils'

const badgeVariants = cva(
  'inline-flex items-center gap-1 rounded px-1.5 py-0.5 text-[10px] font-medium leading-4',
  {
    variants: {
      tone: {
        neutral: 'bg-foreground/5 text-muted border border-line',
        idea: 'bg-stage-idea/15 text-stage-idea border border-stage-idea/25',
        recorded: 'bg-stage-recorded/15 text-stage-recorded border border-stage-recorded/25',
        editing: 'bg-stage-editing/15 text-stage-editing border border-stage-editing/25',
        ready: 'bg-stage-ready/15 text-stage-ready border border-stage-ready/25',
        published: 'bg-stage-published/15 text-stage-published border border-stage-published/25',
        urgent: 'bg-red-500/15 text-red-400 border border-red-500/25',
        accent: 'bg-accent/15 text-accent-soft border border-accent/25',
      },
    },
    defaultVariants: { tone: 'neutral' },
  },
)

export interface BadgeProps
  extends React.HTMLAttributes<HTMLSpanElement>,
    VariantProps<typeof badgeVariants> {}

export function Badge({ className, tone, ...props }: BadgeProps) {
  return <span className={cn(badgeVariants({ tone }), className)} {...props} />
}

export { badgeVariants }
