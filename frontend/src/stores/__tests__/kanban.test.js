import { describe, it, expect, beforeEach, vi } from 'vitest'
import { setActivePinia, createPinia } from 'pinia'
import { useKanbanStore } from '../kanban'

// Mock all API modules — applyEvent doesn't call them, but the store imports
// them at module load time so we need to stub them out.
vi.mock('@/api/boards', () => ({
  boardsApi: { get: vi.fn(), create: vi.fn(), update: vi.fn(), remove: vi.fn() },
  columnsApi: { create: vi.fn(), update: vi.fn(), remove: vi.fn(), reorder: vi.fn(), reorderCards: vi.fn() },
}))
vi.mock('@/api/cards', () => ({
  cardsApi: { create: vi.fn(), update: vi.fn(), remove: vi.fn(), attachLabel: vi.fn(), detachLabel: vi.fn(), assignUser: vi.fn(), unassignUser: vi.fn() },
  labelsApi: { create: vi.fn(), remove: vi.fn() },
}))

// Seed data helpers
function makeColumn(id, order, cards = []) {
  return { id, title: `Col ${id}`, order, cards }
}
function makeCard(id, columnId, order, extra = {}) {
  return { id, title: `Card ${id}`, column_id: columnId, order, labels: [], assignees: [], ...extra }
}

describe('kanban store — applyEvent', () => {
  let store

  beforeEach(() => {
    setActivePinia(createPinia())
    store = useKanbanStore()

    // Seed two columns with two cards each
    store.columns = [
      makeColumn('col-1', 0, [
        makeCard('c1', 'col-1', 0),
        makeCard('c2', 'col-1', 1),
      ]),
      makeColumn('col-2', 1, [
        makeCard('c3', 'col-2', 0),
      ]),
    ]
    store.boardLabels = []
  })

  // ── card.created ──────────────────────────────────────────────────────────
  it('card.created — appends new card to matching column', () => {
    store.applyEvent({
      type: 'card.created',
      payload: makeCard('c-new', 'col-1', 2),
    })
    const col = store.columns.find((c) => c.id === 'col-1')
    expect(col.cards).toHaveLength(3)
    expect(col.cards[2].id).toBe('c-new')
  })

  it('card.created — ignores duplicate (same id already present)', () => {
    store.applyEvent({ type: 'card.created', payload: makeCard('c1', 'col-1', 0) })
    expect(store.columns.find((c) => c.id === 'col-1').cards).toHaveLength(2)
  })

  it('card.created — ignores unknown column', () => {
    store.applyEvent({ type: 'card.created', payload: makeCard('c-x', 'col-99', 0) })
    expect(store.columns.flatMap((c) => c.cards)).toHaveLength(3)
  })

  // ── card.updated ──────────────────────────────────────────────────────────
  it('card.updated — replaces the card in place', () => {
    store.applyEvent({
      type: 'card.updated',
      payload: { ...makeCard('c1', 'col-1', 0), title: 'Updated title' },
    })
    const card = store.columns.find((c) => c.id === 'col-1').cards[0]
    expect(card.title).toBe('Updated title')
  })

  it('card.updated — moves card when column_id changes', () => {
    store.applyEvent({
      type: 'card.updated',
      payload: makeCard('c1', 'col-2', 1),
    })
    const col1 = store.columns.find((c) => c.id === 'col-1')
    const col2 = store.columns.find((c) => c.id === 'col-2')
    expect(col1.cards.find((c) => c.id === 'c1')).toBeUndefined()
    expect(col2.cards.find((c) => c.id === 'c1')).toBeDefined()
  })

  // ── card.deleted ──────────────────────────────────────────────────────────
  it('card.deleted — removes card from its column', () => {
    store.applyEvent({ type: 'card.deleted', payload: { id: 'c2' } })
    const col = store.columns.find((c) => c.id === 'col-1')
    expect(col.cards).toHaveLength(1)
    expect(col.cards[0].id).toBe('c1')
  })

  // ── cards.reordered ───────────────────────────────────────────────────────
  it('cards.reordered — updates order within same column and re-sorts', () => {
    store.applyEvent({
      type: 'cards.reordered',
      payload: { cards: [
        { id: 'c1', column_id: 'col-1', order: 1 },
        { id: 'c2', column_id: 'col-1', order: 0 },
      ]},
    })
    const cards = store.columns.find((c) => c.id === 'col-1').cards
    expect(cards[0].id).toBe('c2')
    expect(cards[1].id).toBe('c1')
  })

  it('cards.reordered — moves card to a different column', () => {
    store.applyEvent({
      type: 'cards.reordered',
      payload: { cards: [{ id: 'c1', column_id: 'col-2', order: 1 }] },
    })
    const col1 = store.columns.find((c) => c.id === 'col-1')
    const col2 = store.columns.find((c) => c.id === 'col-2')
    expect(col1.cards.find((c) => c.id === 'c1')).toBeUndefined()
    const moved = col2.cards.find((c) => c.id === 'c1')
    expect(moved).toBeDefined()
    expect(moved.column_id).toBe('col-2')
  })

  // ── column.created ────────────────────────────────────────────────────────
  it('column.created — inserts new column sorted by order', () => {
    // order: -1 ensures col-3 sorts before all existing columns (order 0, 1)
    store.applyEvent({
      type: 'column.created',
      payload: { id: 'col-3', title: 'New', order: -1, color: null },
    })
    expect(store.columns).toHaveLength(3)
    expect(store.columns[0].id).toBe('col-3')
  })

  it('column.created — ignores duplicate', () => {
    store.applyEvent({
      type: 'column.created',
      payload: { id: 'col-1', title: 'Dup', order: 99, color: null },
    })
    expect(store.columns).toHaveLength(2)
  })

  // ── column.updated ────────────────────────────────────────────────────────
  it('column.updated — merges fields onto existing column', () => {
    store.applyEvent({
      type: 'column.updated',
      payload: { id: 'col-1', title: 'Renamed', order: 0, color: '#ff0000' },
    })
    const col = store.columns.find((c) => c.id === 'col-1')
    expect(col.title).toBe('Renamed')
    expect(col.color).toBe('#ff0000')
    // cards must be preserved
    expect(col.cards).toHaveLength(2)
  })

  // ── column.deleted ────────────────────────────────────────────────────────
  it('column.deleted — removes the column', () => {
    store.applyEvent({ type: 'column.deleted', payload: { id: 'col-2' } })
    expect(store.columns).toHaveLength(1)
    expect(store.columns[0].id).toBe('col-1')
  })

  // ── columns.reordered ─────────────────────────────────────────────────────
  it('columns.reordered — updates order and re-sorts', () => {
    store.applyEvent({
      type: 'columns.reordered',
      payload: { columns: [
        { id: 'col-1', order: 1 },
        { id: 'col-2', order: 0 },
      ]},
    })
    expect(store.columns[0].id).toBe('col-2')
    expect(store.columns[1].id).toBe('col-1')
  })

  // ── label.created ─────────────────────────────────────────────────────────
  it('label.created — adds label to boardLabels', () => {
    store.applyEvent({
      type: 'label.created',
      payload: { id: 'lbl-1', name: 'Bug', color: '#ef4444' },
    })
    expect(store.boardLabels).toHaveLength(1)
    expect(store.boardLabels[0].id).toBe('lbl-1')
  })

  it('label.created — ignores duplicate', () => {
    store.boardLabels = [{ id: 'lbl-1', name: 'Bug', color: '#ef4444' }]
    store.applyEvent({
      type: 'label.created',
      payload: { id: 'lbl-1', name: 'Bug', color: '#ef4444' },
    })
    expect(store.boardLabels).toHaveLength(1)
  })

  // ── label.deleted ─────────────────────────────────────────────────────────
  it('label.deleted — removes from boardLabels and strips from cards', () => {
    store.boardLabels = [{ id: 'lbl-1', name: 'Bug', color: '#ef4444' }]
    store.columns[0].cards[0].labels = [{ id: 'lbl-1', name: 'Bug' }]

    store.applyEvent({ type: 'label.deleted', payload: { id: 'lbl-1' } })

    expect(store.boardLabels).toHaveLength(0)
    expect(store.columns[0].cards[0].labels).toHaveLength(0)
  })
})
