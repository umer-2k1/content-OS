import { useState } from 'react'
import { ChevronRight, Play } from 'lucide-react'
import { Badge } from '@/components/ui/badge'
import { cn } from '@/lib/utils'
import type { ContentItem, Stage } from '@/features/library/library-api'
import { BOARD_STAGES, STAGE_LABEL, useBoard, useBoardMove, useReorder } from './pipeline-api'

const DOT: Record<Stage, string> = {
  idea: 'bg-stage-idea',
  recorded: 'bg-stage-recorded',
  editing: 'bg-stage-editing',
  ready: 'bg-stage-ready',
  published: 'bg-stage-published',
  archived: 'bg-stage-idea',
}

const PRIORITY_TONE = {
  low: 'neutral',
  medium: 'accent',
  high: 'editing',
  urgent: 'urgent',
} as const

export function PipelinePage() {
  const board = useBoard()
  const move = useBoardMove()
  const reorder = useReorder()
  const [dragging, setDragging] = useState<string | null>(null)
  const [over, setOver] = useState<Stage | null>(null)

  const stages = board.data?.stages ?? {}

  const drop = (stage: Stage, beforeId?: string) => {
    if (!dragging) return
    const current = stages[stage] ?? []
    const withoutDragged = current.filter((card) => card.id !== dragging)
    const index = beforeId ? withoutDragged.findIndex((card) => card.id === beforeId) : -1
    const nextOrder =
      index === -1
        ? [dragging, ...withoutDragged.map((card) => card.id)]
        : [
            ...withoutDragged.slice(0, index).map((card) => card.id),
            dragging,
            ...withoutDragged.slice(index).map((card) => card.id),
          ]

    move.mutate({ id: dragging, stage })
    reorder.mutate({ stage, orderedIds: nextOrder })
    setDragging(null)
    setOver(null)
  }

  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-xl font-semibold tracking-tight">Pipeline</h1>
        <p className="mt-0.5 text-[13px] text-muted">
          Drag a card, or use the arrow on it to move one stage forward.
        </p>
      </div>

      {board.isLoading ? (
        <p className="text-[13px] text-muted">Loading board…</p>
      ) : (
        <div className="-mx-4 overflow-x-auto px-4 pb-2 sm:mx-0 sm:px-0">
          <div className="flex min-w-[900px] gap-3">
            {BOARD_STAGES.map((stage) => {
              const cards = stages[stage] ?? []
              return (
                <section
                  key={stage}
                  onDragOver={(event) => {
                    event.preventDefault()
                    setOver(stage)
                  }}
                  onDragLeave={() => setOver((current) => (current === stage ? null : current))}
                  onDrop={(event) => {
                    event.preventDefault()
                    drop(stage)
                  }}
                  className={cn(
                    'flex w-[180px] shrink-0 flex-col rounded-[var(--radius-card)] border border-line bg-panel-2/40 transition-colors',
                    over === stage && 'border-accent/60 bg-accent/5',
                  )}
                  aria-label={`${STAGE_LABEL[stage]} column`}
                >
                  <header className="flex items-center gap-2 border-b border-line px-3 py-2.5">
                    <span className={cn('h-1.5 w-1.5 rounded-full', DOT[stage])} />
                    <span className="text-[11px] font-medium">{STAGE_LABEL[stage]}</span>
                    <span className="text-[10px] text-muted">{cards.length}</span>
                  </header>

                  <div className="flex-1 space-y-2 p-2">
                    {cards.length === 0 ? (
                      <p className="px-1 py-6 text-center text-[10px] text-muted/70">empty</p>
                    ) : (
                      cards.map((card) => (
                        <Card
                          key={card.id}
                          card={card}
                          onDropBefore={() => drop(stage, card.id)}
                          dragging={dragging === card.id}
                          onDragStart={() => setDragging(card.id)}
                          onDragEnd={() => setDragging(null)}
                          onAdvance={() => {
                            const index = BOARD_STAGES.indexOf(stage)
                            const next = BOARD_STAGES[index + 1]
                            if (next) move.mutate({ id: card.id, stage: next })
                          }}
                        />
                      ))
                    )}
                  </div>
                </section>
              )
            })}
          </div>
        </div>
      )}
    </div>
  )
}

function Card({
  card,
  dragging,
  onDragStart,
  onDragEnd,
  onAdvance,
  onDropBefore,
}: {
  card: ContentItem
  dragging: boolean
  onDragStart: () => void
  onDragEnd: () => void
  onAdvance: () => void
  onDropBefore: () => void
}) {
  return (
    <article
      draggable
      onDragStart={onDragStart}
      onDragEnd={onDragEnd}
      onDragOver={(event) => event.preventDefault()}
      onDrop={(event) => {
        event.preventDefault()
        event.stopPropagation()
        onDropBefore()
      }}
      className={cn(
        'cursor-grab rounded-lg border border-line bg-panel p-2.5 active:cursor-grabbing',
        dragging && 'opacity-50',
      )}
    >
      <div className="flex gap-2">
        <div className="grid h-12 w-9 shrink-0 place-items-center overflow-hidden rounded bg-foreground/5">
          {card.thumbnail_url ? (
            <img src={card.thumbnail_url} alt="" className="h-full w-full object-cover" />
          ) : (
            <Play className="h-2.5 w-2.5 text-muted" aria-hidden />
          )}
        </div>
        <div className="min-w-0">
          <p className="line-clamp-2 text-[11.5px] leading-snug">{card.title}</p>
          {card.creator_name ? (
            <p className="mt-0.5 truncate text-[10px] text-muted">{card.creator_name}</p>
          ) : null}
        </div>
      </div>

      <div className="mt-2 flex items-center gap-1">
        <Badge tone={PRIORITY_TONE[card.priority]}>{card.priority}</Badge>
        <button
          type="button"
          onClick={onAdvance}
          aria-label={`Move ${card.title} to the next stage`}
          className="ml-auto grid h-5 w-5 place-items-center rounded text-muted hover:bg-foreground/5 hover:text-foreground"
        >
          <ChevronRight className="h-3 w-3" aria-hidden />
        </button>
      </div>
    </article>
  )
}
