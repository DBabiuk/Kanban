import { describe, it, expect, beforeEach, vi } from 'vitest'
import { mount } from '@vue/test-utils'
import { reactive, nextTick } from 'vue'
import BoardFilters from '../BoardFilters.vue'

function makeFilters() {
  return reactive({ search: '', priorities: [], labelIds: [], assigneeIds: [] })
}

function makeWrapper(filters, overrides = {}) {
  return mount(BoardFilters, {
    props: {
      filters,
      labels: overrides.labels ?? [],
      members: overrides.members ?? [],
    },
  })
}

describe('BoardFilters', () => {
  let filters

  beforeEach(() => {
    filters = makeFilters()
    vi.useFakeTimers()
  })

  // ── Priority toggle ───────────────────────────────────────────────────────
  it('adds priority on first click', async () => {
    const wrapper = makeWrapper(filters)
    const btn = wrapper.findAll('button').find((b) => b.text().includes('Low'))
    await btn.trigger('click')
    expect(filters.priorities).toContain('low')
  })

  it('removes priority on second click (toggle off)', async () => {
    filters.priorities = ['low']
    const wrapper = makeWrapper(filters)
    const btn = wrapper.findAll('button').find((b) => b.text().includes('Low'))
    await btn.trigger('click')
    expect(filters.priorities).not.toContain('low')
  })

  it('can select multiple priorities', async () => {
    const wrapper = makeWrapper(filters)
    const buttons = wrapper.findAll('button')
    const low = buttons.find((b) => b.text().includes('Low'))
    const high = buttons.find((b) => b.text().includes('High'))
    await low.trigger('click')
    await high.trigger('click')
    expect(filters.priorities).toEqual(expect.arrayContaining(['low', 'high']))
  })

  // ── Label toggle ─────────────────────────────────────────────────────────
  it('toggles label id in labelIds', async () => {
    const labels = [{ id: 'lbl-1', name: 'Bug', color: '#ef4444' }]
    const wrapper = makeWrapper(filters, { labels })
    const btn = wrapper.findAll('button').find((b) => b.text().includes('Bug'))
    await btn.trigger('click')
    expect(filters.labelIds).toContain('lbl-1')
    await btn.trigger('click')
    expect(filters.labelIds).not.toContain('lbl-1')
  })

  // ── Assignee toggle ───────────────────────────────────────────────────────
  it('toggles assignee id in assigneeIds', async () => {
    const members = [{ user: { id: 'u-1', full_name: 'Alice' } }]
    const wrapper = makeWrapper(filters, { members })
    // Assignee button shows first letter of name
    const btn = wrapper.findAll('button').find((b) => b.text().trim() === 'A')
    await btn.trigger('click')
    expect(filters.assigneeIds).toContain('u-1')
    await btn.trigger('click')
    expect(filters.assigneeIds).not.toContain('u-1')
  })

  // ── Clear all ─────────────────────────────────────────────────────────────
  it('clearAll resets all filters', async () => {
    filters.priorities = ['high']
    filters.labelIds = ['lbl-1']
    filters.assigneeIds = ['u-1']
    filters.search = 'hello'
    const wrapper = makeWrapper(filters)
    const clearBtn = wrapper.findAll('button').find((b) => b.text().includes('Clear'))
    expect(clearBtn).toBeDefined()
    await clearBtn.trigger('click')
    expect(filters.priorities).toHaveLength(0)
    expect(filters.labelIds).toHaveLength(0)
    expect(filters.assigneeIds).toHaveLength(0)
    expect(filters.search).toBe('')
  })

  it('clear button is hidden when no filters active', () => {
    const wrapper = makeWrapper(filters)
    const clearBtn = wrapper.findAll('button').find((b) => b.text().includes('Clear'))
    expect(clearBtn).toBeUndefined()
  })

  it('clear button is visible when a priority is selected', async () => {
    filters.priorities = ['low']
    const wrapper = makeWrapper(filters)
    const clearBtn = wrapper.findAll('button').find((b) => b.text().includes('Clear'))
    expect(clearBtn).toBeDefined()
  })

  // ── Search debounce ───────────────────────────────────────────────────────
  it('search input updates filters.search after 300 ms debounce', async () => {
    const wrapper = makeWrapper(filters)
    const input = wrapper.find('input')
    await input.setValue('hello')
    // Before timeout fires — filters.search still empty
    expect(filters.search).toBe('')
    vi.advanceTimersByTime(300)
    await nextTick()
    expect(filters.search).toBe('hello')
  })

  it('external clear (filters.search = "") resets localSearch', async () => {
    filters.search = 'query'
    const wrapper = makeWrapper(filters)
    // Verify input reflects current search
    const input = wrapper.find('input')
    expect(input.element.value).toBe('query')
    // External clear
    filters.search = ''
    await nextTick()
    expect(input.element.value).toBe('')
  })
})
