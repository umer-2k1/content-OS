import { useCallback, useEffect, useState } from 'react'
import { LexicalComposer } from '@lexical/react/LexicalComposer'
import { RichTextPlugin } from '@lexical/react/LexicalRichTextPlugin'
import { ContentEditable } from '@lexical/react/LexicalContentEditable'
import { HistoryPlugin } from '@lexical/react/LexicalHistoryPlugin'
import { ListPlugin } from '@lexical/react/LexicalListPlugin'
import { LinkPlugin } from '@lexical/react/LexicalLinkPlugin'
import { OnChangePlugin } from '@lexical/react/LexicalOnChangePlugin'
import { LexicalErrorBoundary } from '@lexical/react/LexicalErrorBoundary'
import { useLexicalComposerContext } from '@lexical/react/LexicalComposerContext'
import { HeadingNode, QuoteNode, $createHeadingNode, $createQuoteNode } from '@lexical/rich-text'
import { ListNode, ListItemNode, INSERT_UNORDERED_LIST_COMMAND, INSERT_ORDERED_LIST_COMMAND } from '@lexical/list'
import { LinkNode } from '@lexical/link'
import { CodeNode, CodeHighlightNode } from '@lexical/code'
import { $setBlocksType } from '@lexical/selection'
import { $getSelection, $isRangeSelection, FORMAT_TEXT_COMMAND, UNDO_COMMAND, REDO_COMMAND } from 'lexical'
import { $createParagraphNode, $createTextNode, $getRoot } from 'lexical'
import { $generateHtmlFromNodes } from '@lexical/html'
import {
  Bold,
  Code,
  Heading1,
  Heading2,
  Italic,
  List,
  ListOrdered,
  Quote,
  Redo2,
  Strikethrough,
  Underline,
  Undo2,
} from 'lucide-react'
import { cn } from '@/lib/utils'

export interface RichTextValue {
  html: string
  text: string
}

const theme = {
  paragraph: 'mb-2 last:mb-0',
  heading: {
    h1: 'mb-2 mt-3 text-[18px] font-semibold tracking-tight first:mt-0',
    h2: 'mb-1.5 mt-3 text-[15px] font-semibold tracking-tight first:mt-0',
  },
  quote: 'my-2 border-l-2 border-accent/40 pl-3 text-muted italic',
  list: {
    ul: 'my-2 list-disc pl-5',
    ol: 'my-2 list-decimal pl-5',
    listitem: 'mb-0.5',
  },
  text: {
    bold: 'font-semibold',
    italic: 'italic',
    underline: 'underline underline-offset-2',
    strikethrough: 'line-through',
    code: 'rounded bg-foreground/10 px-1 py-0.5 font-mono text-[12px]',
  },
}

const initialConfig = {
  namespace: 'ContentOSNote',
  theme,
  nodes: [HeadingNode, QuoteNode, ListNode, ListItemNode, LinkNode, CodeNode, CodeHighlightNode],
  onError: (error: Error) => {
    // A crashed editor must not take the page down with it.
    console.error('Lexical error', error)
  },
}

/**
 * Rich text editor for notes. Stores HTML for display and plain text for search, so the
 * backend never has to understand editor internals.
 */
export function RichTextEditor({
  initialHtml,
  onChange,
  placeholder = 'What did you learn?',
  className,
}: {
  initialHtml?: string
  onChange: (value: RichTextValue) => void
  placeholder?: string
  className?: string
}) {
  return (
    <LexicalComposer initialConfig={initialConfig}>
      <div className={cn('rounded-lg border border-line bg-panel-2', className)}>
        <Toolbar />
        <div className="relative">
          <RichTextPlugin
            contentEditable={
              <ContentEditable
                aria-label="Note body"
                className="min-h-40 px-3 py-2.5 text-[13px] leading-relaxed outline-none"
              />
            }
            placeholder={
              <span className="pointer-events-none absolute left-3 top-2.5 text-[13px] text-muted">
                {placeholder}
              </span>
            }
            ErrorBoundary={LexicalErrorBoundary}
          />
        </div>
        <HistoryPlugin />
        <ListPlugin />
        <LinkPlugin />
        <HtmlSync initialHtml={initialHtml} onChange={onChange} />
      </div>
    </LexicalComposer>
  )
}

function HtmlSync({
  initialHtml,
  onChange,
}: {
  initialHtml?: string
  onChange: (value: RichTextValue) => void
}) {
  const [editor] = useLexicalComposerContext()
  const [loaded, setLoaded] = useState(false)

  // Seed once. Re-seeding on every render would fight the caret.
  useEffect(() => {
    if (loaded || !initialHtml) {
      setLoaded(true)
      return
    }
    editor.update(() => {
      const root = $getRoot()
      root.clear()
      const parser = new DOMParser()
      const doc = parser.parseFromString(initialHtml, 'text/html')
      const text = (doc.body.textContent ?? '').trim()
      if (!text) return
      for (const line of text.split('\n')) {
        const paragraph = $createParagraphNode()
        if (line.trim()) paragraph.append($createTextNode(line))
        root.append(paragraph)
      }
    })
    setLoaded(true)
  }, [editor, initialHtml, loaded])

  const handle = useCallback(
    (editorState: import('lexical').EditorState) => {
      editorState.read(() => {
        const html = $generateHtmlFromNodes(editor, null)
        const text = $getRoot().getTextContent()
        onChange({ html, text })
      })
    },
    [editor, onChange],
  )

  return <OnChangePlugin onChange={handle} ignoreSelectionChange />
}

function Toolbar() {
  const [editor] = useLexicalComposerContext()

  const format = (command: typeof FORMAT_TEXT_COMMAND, type: 'bold' | 'italic' | 'underline' | 'strikethrough' | 'code') => {
    editor.dispatchCommand(command, type)
  }

  const setBlock = (kind: 'h1' | 'h2' | 'quote' | 'paragraph') => {
    editor.update(() => {
      const selection = $getSelection()
      if (!$isRangeSelection(selection)) return
      if (kind === 'paragraph') {
        $setBlocksType(selection, () => $createParagraphNode())
      } else if (kind === 'quote') {
        $setBlocksType(selection, () => $createQuoteNode())
      } else {
        $setBlocksType(selection, () => $createHeadingNode(kind))
      }
    })
  }

  const buttonClass =
    'grid h-7 w-7 place-items-center rounded text-muted transition-colors hover:bg-foreground/10 hover:text-foreground'

  return (
    <div className="flex flex-wrap items-center gap-0.5 border-b border-line px-1.5 py-1">
      <button type="button" className={buttonClass} onClick={() => setBlock('h1')} aria-label="Heading 1">
        <Heading1 className="h-3.5 w-3.5" aria-hidden />
      </button>
      <button type="button" className={buttonClass} onClick={() => setBlock('h2')} aria-label="Heading 2">
        <Heading2 className="h-3.5 w-3.5" aria-hidden />
      </button>
      <span className="mx-1 h-4 w-px bg-line" />
      <button type="button" className={buttonClass} onClick={() => format(FORMAT_TEXT_COMMAND, 'bold')} aria-label="Bold">
        <Bold className="h-3.5 w-3.5" aria-hidden />
      </button>
      <button type="button" className={buttonClass} onClick={() => format(FORMAT_TEXT_COMMAND, 'italic')} aria-label="Italic">
        <Italic className="h-3.5 w-3.5" aria-hidden />
      </button>
      <button type="button" className={buttonClass} onClick={() => format(FORMAT_TEXT_COMMAND, 'underline')} aria-label="Underline">
        <Underline className="h-3.5 w-3.5" aria-hidden />
      </button>
      <button type="button" className={buttonClass} onClick={() => format(FORMAT_TEXT_COMMAND, 'strikethrough')} aria-label="Strikethrough">
        <Strikethrough className="h-3.5 w-3.5" aria-hidden />
      </button>
      <button type="button" className={buttonClass} onClick={() => format(FORMAT_TEXT_COMMAND, 'code')} aria-label="Inline code">
        <Code className="h-3.5 w-3.5" aria-hidden />
      </button>
      <span className="mx-1 h-4 w-px bg-line" />
      <button
        type="button"
        className={buttonClass}
        onClick={() => editor.dispatchCommand(INSERT_UNORDERED_LIST_COMMAND, undefined)}
        aria-label="Bullet list"
      >
        <List className="h-3.5 w-3.5" aria-hidden />
      </button>
      <button
        type="button"
        className={buttonClass}
        onClick={() => editor.dispatchCommand(INSERT_ORDERED_LIST_COMMAND, undefined)}
        aria-label="Numbered list"
      >
        <ListOrdered className="h-3.5 w-3.5" aria-hidden />
      </button>
      <button type="button" className={buttonClass} onClick={() => setBlock('quote')} aria-label="Quote">
        <Quote className="h-3.5 w-3.5" aria-hidden />
      </button>
      <span className="mx-1 h-4 w-px bg-line" />
      <button
        type="button"
        className={buttonClass}
        onClick={() => editor.dispatchCommand(UNDO_COMMAND, undefined)}
        aria-label="Undo"
      >
        <Undo2 className="h-3.5 w-3.5" aria-hidden />
      </button>
      <button
        type="button"
        className={buttonClass}
        onClick={() => editor.dispatchCommand(REDO_COMMAND, undefined)}
        aria-label="Redo"
      >
        <Redo2 className="h-3.5 w-3.5" aria-hidden />
      </button>
    </div>
  )
}
