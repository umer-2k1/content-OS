import { useMemo, useState } from 'react'
import {
  DndContext,
  DragOverlay,
  KeyboardSensor,
  PointerSensor,
  closestCorners,
  useDroppable,
  useSensor,
  useSensors,
  type DragEndEvent,
  type DragOverEvent,
  type DragStartEvent,
} from '@dnd-kit/core'
import {
  SortableContext,
  arrayMove,
  sortableKeyboardCoordinates,
  useSortable,
  verticalListSortingStrategy,
} from '@dnd-kit/sortable'
import { CSS } from '@dnd-kit/utilities'
import { CalendarDays, Instagram, Play, Plus, Twitter, Youtube } from 'lucide-react'
import { Badge } from '@/components/ui/badge'
import { cn, formatDate } from '@/lib/utils'
import type { ContentItem, Stage } from '@/features/library/library-api'
import { BOARD_STAGES, STAGE_LABEL, useBoard, useBoardMove, useReorder } from './pipeline-api'

type Columns = Record<string, ContentItem[]>

const STAGE_DOT: Record<Stage, string> = {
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

const PLATFORM_ICON = {
  instagram: Instagram,
  youtube: Youtube,
  twitter: Twitter,
  tiktok: Play,
  other: Play,
} as const

/**
 * Kanban board. Cards are cover-first: the thumbnail is the thing you recognise weeks
 * later, so it gets the space, and the text sits under it like a caption.
 */
export function PipelinePage() {
  const board = useBoard()
  const move = useBoardMove()
  const reorder = useReorder()
  const [activeId, setActiveId] = useState<string | null>(null)
  const [local, setLocal] = useState<Columns | null>(null)

  const sensors = useSensors(
    useSensor(PointerSensor, { activationConstraint: { distance: 5 } }),
    useSensor(KeyboardSensor, { coordinateGetter: sortableKeyboardCoordinates }),
  )

  const serverColumns = useMemo<Columns>(() => board.data?.stages ?? {}, [board.data])
  const columns = local ?? serverColumns

  const findColumn = (id: string): Stage | null => {
    if (BOARD_STAGES.includes(id as Stage)) return id as Stage
    for (const stage of BOARD_STAGES) {
      if ((columns[stage] ?? []).some((card) => card.id === id)) return stage
    }
    return null
  }

  const onDragStart = (event: DragStartEvent) => {
    setActiveId(String(event.active.id))
    setLocal(serverColumns)
  }

  const onDragOver = (event: DragOverEvent) => {
    const { active, over } = event
    if (!over) return
    const from = findColumn(String(active.id))
    const to = findColumn(String(over.id))
    if (!from || !to || from === to) return

    setLocal((current) => {
      const source = current ?? serverColumns
      const card = (source[from] ?? []).find((item) => item.id === active.id)
      if (!card) return source
      return {
        ...source,
        [from]: (source[from] ?? []).filter((item) => item.id !== active.id),
        [to]: [{ ...card, stage: to }, ...(source[to] ?? [])],
      }
    })
  }

  const onDragEnd = (event: DragEndEvent) => {
    const { active, over } = event
    setActiveId(null)
    const work = local ?? serverColumns
    setLocal(null)
    if (!over) return

    const from = findColumn(String(active.id))
    const to = findColumn(String(over.id))
    if (!from || !to) return

    const column = work[to] ?? []
    const oldIndex = column.findIndex((card) => card.id === active.id)
    const overIndex = column.findIndex((card) => card.id === over.id)
    const nextOrder =
      oldIndex !== -1 && overIndex !== -1 && oldIndex !== overIndex
        ? arrayMove(column, oldIndex, overIndex).map((card) => card.id)
        : column.map((card) => card.id)

    if (from !== to) move.mutate({ id: String(active.id), stage: to })
    reorder.mutate({ stage: to, orderedIds: nextOrder })
    if (from !== to) reorder.mutate({ stage: from, orderedIds: (work[from] ?? []).map((c) => c.id) })
  }

  const activeCard = activeId
    ? Object.values(columns)
        .flat()
        .find((card) => card.id === activeId)
    : null

  const total = Object.values(columns).flat().length

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-end gap-3">
        <div>
          <h1 className="t-display">Pipeline</h1>
          <p className="t-meta mt-0.5">
            {total} cards · drag between columns, or focus a card and press space to move it
          </p>
        </div>
        {move.isPending || reorder.isPending ? (
          <span className="t-meta ml-auto">saving…</span>
        ) : null}
      </div>

      {board.isLoading ? (
        <p className="t-meta">Loading board…</p>
      ) : (
        <DndContext
          sensors={sensors}
          collisionDetection={closestCorners}
          onDragStart={onDragStart}
          onDragOver={onDragOver}
          onDragEnd={onDragEnd}
          onDragCancel={() => {
            setActiveId(null)
            setLocal(null)
          }}
        >
          <div className="no-scrollbar -mx-4 overflow-x-auto px-4 pb-3 sm:mx-0 sm:px-0">
            <div className="flex min-w-[1180px] gap-3">
              {BOARD_STAGES.map((stage) => (
                <Column key={stage} stage={stage} cards={columns[stage] ?? []} />
              ))}
            </div>
          </div>

          <DragOverlay dropAnimation={{ duration: 160, easing: 'cubic-bezier(0.2, 0, 0, 1)' }}>
            {activeCard ? (
              <div className="w-[212px] rotate-1 opacity-95">
                <CardBody card={activeCard} dragging />
              </div>
            ) : null}
          </DragOverlay>
        </DndContext>
      )}
    </div>
  )
}

function Column({ stage, cards }: { stage: Stage; cards: ContentItem[] }) {
  const { setNodeRef, isOver } = useDroppable({ id: stage })

  return (
    <section
      ref={setNodeRef}
      aria-label={`${STAGE_LABEL[stage]} column`}
      className={cn(
        'group/section flex w-[232px] shrink-0 flex-col rounded-[var(--radius-card)] border bg-panel-2/30 transition-colors',
        isOver ? 'border-accent/50 bg-accent/[0.04]' : 'border-line',
      )}
    >
      <header className="flex items-center gap-2 px-3 py-2.5">
        <span className={cn('h-1.5 w-1.5 rounded-full', STAGE_DOT[stage])} />
        <span className="t-card">{STAGE_LABEL[stage]}</span>
        <span className="t-num rounded bg-foreground/5 px-1.5 text-[10px] text-muted">
          {cards.length}
        </span>
        <button
          type="button"
          aria-label={`Add to ${STAGE_LABEL[stage]}`}
          className="ml-auto grid h-5 w-5 place-items-center rounded text-muted opacity-0 transition-opacity hover:bg-foreground/10 hover:text-foreground focus-visible:opacity-100 group-hover/section:opacity-100"
        >
          <Plus className="h-3 w-3" aria-hidden />
        </button>
      </header>

      <div className="flex-1 space-y-2 px-2 pb-2">
        <SortableContext items={cards.map((card) => card.id)} strategy={verticalListSortingStrategy}>
          {cards.length === 0 ? (
            <div
              className={cn(
                'grid h-16 place-items-center rounded-lg border border-dashed text-[10px] transition-colors',
                isOver ? 'border-accent/50 text-accent-soft' : 'border-line/70 text-muted/60',
              )}
            >
              {isOver ? 'drop to move' : 'nothing here'}
            </div>
          ) : (
            cards.map((card) => <SortableCard key={card.id} card={card} />)
          )}
        </SortableContext>
      </div>
    </section>
  )
}

function SortableCard({ card }: { card: ContentItem }) {
  const { attributes, listeners, setNodeRef, transform, transition, isDragging } = useSortable({
    id: card.id,
  })

  return (
    <article
      ref={setNodeRef}
      style={{ transform: CSS.Transform.toString(transform), transition }}
      className={cn('outline-none', isDragging && 'opacity-30')}
      {...attributes}
      {...listeners}
    >
      <CardBody card={card} />
    </article>
  )
}

function CardBody({ card, dragging }: { card: ContentItem; dragging?: boolean }) {
  const Icon = PLATFORM_ICON[card.source_platform] ?? Play
  const time = card.duration_seconds
    ? `${Math.floor(card.duration_seconds / 60)}:${String(card.duration_seconds % 60).padStart(2, '0')}`
    : null

  return (
    <div
      className={cn(
        'group cursor-grab touch-none select-none overflow-hidden rounded-lg border border-line bg-panel transition-all duration-150',
        'hover:-translate-y-0.5 hover:border-foreground/25 hover:shadow-lg hover:shadow-black/20',
        'active:cursor-grabbing',
        dragging && 'rotate-1 shadow-2xl ring-1 ring-accent/50',
      )}
    >
      {/* cover: the thing you actually recognise later */}
      <div className="relative aspect-[16/10] overflow-hidden bg-foreground/5">
        {card.thumbnail_url ? (
          <img
            src={card.thumbnail_url}
            alt=""
            loading="lazy"
            className="h-full w-full object-cover transition-transform duration-300 group-hover:scale-[1.04]"
          />
        ) : (
          <div className="grid h-full place-items-center">
            <Play className="h-5 w-5 text-muted/60" aria-hidden />
          </div>
        )}

        <div className="absolute inset-x-0 bottom-0 h-10 bg-gradient-to-t from-black/60 to-transparent" />

        <span className="absolute left-2 top-2 flex items-center gap-1 rounded bg-black/55 px-1.5 py-0.5 text-[9.5px] font-medium text-white backdrop-blur-sm">
          <Icon className="h-2.5 w-2.5" aria-hidden />
          {card.source_platform === 'twitter' ? 'X' : card.source_platform.slice(0, 2).toUpperCase()}
        </span>

        {time ? (
          <span className="absolute bottom-1.5 right-2 text-[9.5px] font-medium text-white/90">{time}</span>
        ) : null}

        {card.priority === 'urgent' ? (
          <span className="absolute right-2 top-2 rounded bg-red-500/90 px-1.5 py-0.5 text-[9px] font-semibold uppercase tracking-wide text-white">
            now
          </span>
        ) : null}
      </div>

      <div className="space-y-2 p-2.5">
        <p className="line-clamp-2 text-[12.5px] font-medium leading-snug tracking-[-0.006em]">
          {card.title}
        </p>

        <div className="flex items-center gap-1.5 text-[10.5px] text-muted">
          {card.creator_name ? <span className="truncate">{card.creator_name}</span> : null}
          {card.due_at ? (
            <span className="ml-auto flex shrink-0 items-center gap-1">
              <CalendarDays className="h-2.5 w-2.5" aria-hidden />
              {formatDate(card.due_at).replace(/ \d{4}$/, '')}
            </span>
          ) : null}
        </div>

        <div className="flex items-center gap-1.5">
          <Badge tone={PRIORITY_TONE[card.priority]} className="capitalize">
            {card.priority}
          </Badge>
          {card.processing === 'failed' ? (
            <Badge tone="urgent">needs retry</Badge>
          ) : null}
        </div>
      </div>
    </div>
  )
}
