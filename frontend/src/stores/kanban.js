import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { boardsApi, columnsApi } from '@/api/boards'
import { cardsApi, labelsApi } from '@/api/cards'

export const useKanbanStore = defineStore('kanban', () => {
  const board = ref(null)
  const columns = ref([])       // each column has .cards[]
  const boardLabels = ref([])
  const loading = ref(false)

  // ── Board ──────────────────────────────────────────────────────────────────

  async function fetchBoard(boardId) {
    loading.value = true
    try {
      const { data } = await boardsApi.get(boardId)
      board.value = data
      columns.value = [...data.columns].sort((a, b) => a.order - b.order)
      boardLabels.value = data.labels ?? []
    } finally {
      loading.value = false
    }
  }

  function clear() {
    board.value = null
    columns.value = []
    boardLabels.value = []
  }

  // ── Columns ───────────────────────────────────────────────────────────────

  async function addColumn(title, color = null) {
    const { data } = await columnsApi.create(board.value.id, { title, color })
    columns.value.push({ ...data, cards: [] })
    return data
  }

  async function updateColumn(columnId, updates) {
    const { data } = await columnsApi.update(columnId, updates)
    const col = columns.value.find((c) => c.id === columnId)
    if (col) Object.assign(col, data)
    return data
  }

  async function deleteColumn(columnId) {
    await columnsApi.remove(columnId)
    columns.value = columns.value.filter((c) => c.id !== columnId)
  }

  // Called by VueDraggable @end — columns array is already mutated
  async function persistColumnReorder() {
    const payload = columns.value.map((col, idx) => ({ id: col.id, order: idx }))
    // Update order field in place
    columns.value.forEach((col, idx) => { col.order = idx })

    try {
      await columnsApi.reorder(board.value.id, { columns: payload })
    } catch {
      // Restore by re-fetching
      await fetchBoard(board.value.id)
    }
  }

  // Called by VueDraggable @end — card arrays are already mutated by drag
  async function persistCardReorder() {
    // Build payload from current state of all columns
    const updates = []
    for (const col of columns.value) {
      col.cards.forEach((card, idx) => {
        updates.push({ id: card.id, column_id: col.id, order: idx })
        // Sync card's column_id in case it moved between columns
        card.column_id = col.id
        card.order = idx
      })
    }

    if (updates.length === 0) return

    try {
      await columnsApi.reorderCards(board.value.id, { cards: updates })
    } catch {
      await fetchBoard(board.value.id)
    }
  }

  // Legacy — kept for non-drag reorder (e.g. from WebSocket events)
  async function reorderColumns(newOrder) {
    columns.value = newOrder.map((col, idx) => ({ ...col, order: idx }))
    await persistColumnReorder()
  }

  // ── Cards ─────────────────────────────────────────────────────────────────

  async function addCard(columnId, title) {
    const { data } = await cardsApi.create(columnId, { title })
    const col = columns.value.find((c) => c.id === columnId)
    if (col) col.cards.push(data)
    return data
  }

  async function updateCard(cardId, updates) {
    const { data } = await cardsApi.update(cardId, updates)
    _replaceCard(cardId, data)
    return data
  }

  async function deleteCard(cardId) {
    await cardsApi.remove(cardId)
    for (const col of columns.value) {
      const idx = col.cards.findIndex((c) => c.id === cardId)
      if (idx !== -1) { col.cards.splice(idx, 1); break }
    }
  }

  // Move card to a different column (used after drag in Phase 6)
  async function moveCard(cardId, toColumnId, newOrder) {
    const card = _findCard(cardId)
    if (!card) return

    // Optimistic
    const fromCol = columns.value.find((c) => c.id === card.column_id)
    const toCol = columns.value.find((c) => c.id === toColumnId)
    if (!fromCol || !toCol) return

    fromCol.cards = fromCol.cards.filter((c) => c.id !== cardId)
    const movedCard = { ...card, column_id: toColumnId, order: newOrder }
    toCol.cards.splice(newOrder, 0, movedCard)

    try {
      const { data } = await cardsApi.update(cardId, { column_id: toColumnId })
      _replaceCard(cardId, data)
    } catch {
      await fetchBoard(board.value.id) // full reload on error
    }
  }

  // ── Labels ────────────────────────────────────────────────────────────────

  async function createLabel(name, color) {
    const { data } = await labelsApi.create(board.value.id, { name, color })
    boardLabels.value.push(data)
    return data
  }

  async function deleteLabel(labelId) {
    await labelsApi.remove(labelId)
    boardLabels.value = boardLabels.value.filter((l) => l.id !== labelId)
    // Remove from cards
    for (const col of columns.value) {
      for (const card of col.cards) {
        card.labels = card.labels.filter((l) => l.id !== labelId)
      }
    }
  }

  async function toggleCardLabel(cardId, labelId) {
    const card = _findCard(cardId)
    if (!card) return
    const hasLabel = card.labels.some((l) => l.id === labelId)
    const { data } = hasLabel
      ? await cardsApi.detachLabel(cardId, labelId)
      : await cardsApi.attachLabel(cardId, labelId)
    _replaceCard(cardId, data)
  }

  async function toggleAssignee(cardId, userId) {
    const card = _findCard(cardId)
    if (!card) return
    const isAssigned = card.assignees.some((u) => u.id === userId)
    const { data } = isAssigned
      ? await cardsApi.unassignUser(cardId, userId)
      : await cardsApi.assignUser(cardId, userId)
    _replaceCard(cardId, data)
  }

  // ── WebSocket event handlers (Phase 7) ───────────────────────────────────

  function applyEvent(event) {
    const { type, payload } = event
    switch (type) {
      // ── Cards ──────────────────────────────────────────────────────────
      case 'card.created': {
        const col = columns.value.find((c) => c.id === payload.column_id)
        if (col && !col.cards.find((c) => c.id === payload.id)) col.cards.push(payload)
        break
      }
      case 'card.updated':
        _replaceCard(payload.id, payload)
        break
      case 'card.deleted':
        for (const col of columns.value) {
          col.cards = col.cards.filter((c) => c.id !== payload.id)
        }
        break

      // ── Bulk reorder (drag from another session) ────────────────────
      case 'cards.reordered': {
        // Skip if state already matches (WS echo of our own drag → no-op)
        const cardMap = new Map()
        for (const col of columns.value) {
          for (const card of col.cards) {
            cardMap.set(card.id, { column_id: col.id, order: card.order })
          }
        }
        let changed = false
        for (const { id, column_id, order } of payload.cards) {
          const cur = cardMap.get(id)
          if (!cur || cur.column_id !== column_id || cur.order !== order) {
            changed = true
            break
          }
        }
        if (!changed) break

        // Apply changes from another client's drag
        for (const { id, column_id, order } of payload.cards) {
          for (const col of columns.value) {
            const idx = col.cards.findIndex((c) => c.id === id)
            if (idx !== -1) {
              if (col.id !== column_id) {
                const [card] = col.cards.splice(idx, 1)
                card.column_id = column_id
                card.order = order
                const target = columns.value.find((c) => c.id === column_id)
                if (target) target.cards.push(card)
              } else {
                col.cards[idx].order = order
              }
              break
            }
          }
        }
        // New array reference per column so VueDraggable resets cleanly
        for (const col of columns.value) {
          col.cards = [...col.cards].sort((a, b) => a.order - b.order)
        }
        break
      }

      // ── Columns ────────────────────────────────────────────────────────
      case 'column.created':
        if (!columns.value.find((c) => c.id === payload.id)) {
          columns.value.push({ ...payload, cards: [] })
          columns.value.sort((a, b) => a.order - b.order)
        }
        break
      case 'column.updated': {
        const col = columns.value.find((c) => c.id === payload.id)
        if (col) Object.assign(col, payload)
        break
      }
      case 'column.deleted':
        columns.value = columns.value.filter((c) => c.id !== payload.id)
        break
      case 'columns.reordered': {
        let colChanged = false
        for (const { id, order } of payload.columns) {
          const col = columns.value.find((c) => c.id === id)
          if (col && col.order !== order) { col.order = order; colChanged = true }
        }
        if (colChanged) columns.value = [...columns.value].sort((a, b) => a.order - b.order)
        break
      }

      // ── Labels ─────────────────────────────────────────────────────────
      case 'label.created':
        if (!boardLabels.value.find((l) => l.id === payload.id)) {
          boardLabels.value.push(payload)
        }
        break
      case 'label.deleted':
        boardLabels.value = boardLabels.value.filter((l) => l.id !== payload.id)
        for (const col of columns.value) {
          for (const card of col.cards) {
            if (card.labels) card.labels = card.labels.filter((l) => l.id !== payload.id)
          }
        }
        break
    }
  }

  // ── Helpers ───────────────────────────────────────────────────────────────

  function _findCard(cardId) {
    for (const col of columns.value) {
      const card = col.cards.find((c) => c.id === cardId)
      if (card) return card
    }
    return null
  }

  function _replaceCard(cardId, newCard) {
    for (const col of columns.value) {
      const idx = col.cards.findIndex((c) => c.id === cardId)
      if (idx !== -1) {
        // Handle column change
        if (newCard.column_id !== col.id) {
          col.cards.splice(idx, 1)
          const targetCol = columns.value.find((c) => c.id === newCard.column_id)
          if (targetCol) targetCol.cards.push(newCard)
        } else {
          col.cards[idx] = newCard
        }
        return
      }
    }
  }

  return {
    board, columns, boardLabels, loading,
    fetchBoard, clear,
    addColumn, updateColumn, deleteColumn, reorderColumns, persistColumnReorder,
    addCard, updateCard, deleteCard, moveCard, persistCardReorder,
    createLabel, deleteLabel, toggleCardLabel, toggleAssignee,
    applyEvent,
  }
})
