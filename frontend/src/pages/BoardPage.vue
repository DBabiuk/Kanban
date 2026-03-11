<template>
  <div class="h-screen flex flex-col bg-gray-50 dark:bg-gray-950">

    <!-- Topbar -->
    <header class="h-14 shrink-0 bg-white dark:bg-gray-900 border-b border-gray-200 dark:border-gray-700 flex items-center px-6 gap-4">
      <RouterLink
        v-if="kanbanStore.board"
        :to="`/workspaces/${kanbanStore.board.workspace_id}`"
        class="text-sm text-gray-500 hover:text-gray-900 dark:hover:text-gray-100 flex items-center gap-1 shrink-0"
      >
        ← Back
      </RouterLink>
      <span class="text-gray-300 dark:text-gray-600 shrink-0">|</span>
      <h1 class="font-semibold text-gray-900 dark:text-gray-100 truncate">
        {{ kanbanStore.board?.title }}
      </h1>

      <div class="ml-auto flex items-center gap-3 text-sm text-gray-400 shrink-0">
        <span class="tabular-nums">{{ kanbanStore.columns.length }} col</span>
        <span>·</span>
        <span class="tabular-nums">
          {{ hasActiveFilters ? `${visibleTotal}/${totalCards}` : totalCards }} cards
        </span>

        <!-- Live indicator -->
        <span
          :title="wsConnected ? 'Live updates active' : 'Connecting…'"
          class="inline-flex items-center"
        >
          <span
            class="w-2 h-2 rounded-full transition-colors"
            :class="wsConnected ? 'bg-green-500' : 'bg-gray-400 animate-pulse'"
          />
        </span>

        <!-- Activity toggle -->
        <button
          class="text-sm px-2.5 py-1 rounded-lg transition-colors"
          :class="showActivity
            ? 'bg-primary-100 text-primary-700 dark:bg-primary-900/30 dark:text-primary-400'
            : 'text-gray-500 hover:bg-gray-100 dark:hover:bg-gray-800'"
          @click="showActivity = !showActivity"
        >
          Activity
        </button>
      </div>
    </header>

    <!-- Filter bar (always visible once board loaded) -->
    <BoardFilters
      v-if="!kanbanStore.loading"
      :filters="filters"
      :labels="kanbanStore.boardLabels"
      :members="workspaceMembers"
    />

    <!-- ── Skeleton loader ─────────────────────────────────────────────────── -->
    <div v-if="kanbanStore.loading" class="flex-1 overflow-x-auto overflow-y-hidden">
      <div class="flex gap-4 h-full p-6 items-start">
        <div
          v-for="(cardCount, i) in [4, 6, 3]"
          :key="i"
          class="flex-none w-72 rounded-xl bg-gray-100 dark:bg-gray-800/60 p-3"
        >
          <!-- Column header skeleton -->
          <div class="flex items-center gap-2 mb-3">
            <div class="h-4 w-6 rounded bg-gray-200 dark:bg-gray-700 animate-pulse" />
            <div class="h-4 w-28 rounded bg-gray-200 dark:bg-gray-700 animate-pulse" />
            <div class="ml-auto h-4 w-5 rounded bg-gray-200 dark:bg-gray-700 animate-pulse" />
          </div>
          <!-- Card skeletons with varied heights -->
          <div
            v-for="j in cardCount"
            :key="j"
            class="rounded-lg bg-gray-200 dark:bg-gray-700 animate-pulse mb-2"
            :style="{ height: `${50 + (j * 17 + i * 11) % 38}px` }"
          />
        </div>
      </div>
    </div>

    <!-- ── Empty board ─────────────────────────────────────────────────────── -->
    <div
      v-else-if="!kanbanStore.columns.length && !showAddColumn"
      class="flex-1 flex flex-col items-center justify-center gap-4 text-center px-6"
    >
      <span class="text-6xl opacity-60">📋</span>
      <div>
        <p class="text-lg font-semibold text-gray-700 dark:text-gray-200">Board is empty</p>
        <p class="text-sm text-gray-400 mt-1">Add your first column to start organizing work</p>
      </div>
      <button class="btn-primary" @click="openAddColumn">+ Add first column</button>
    </div>

    <!-- ── Board canvas ────────────────────────────────────────────────────── -->
    <div v-else class="flex-1 overflow-x-auto overflow-y-hidden">
      <div class="flex gap-4 h-full p-6 items-start min-w-max">

        <!-- Draggable columns wrapper -->
        <VueDraggable
          v-model="kanbanStore.columns"
          tag="div"
          class="flex gap-4 items-start h-full"
          handle=".column-drag-handle"
          :animation="200"
          :disabled="hasActiveFilters"
          @end="kanbanStore.persistColumnReorder()"
        >
          <div
            v-for="col in kanbanStore.columns"
            :key="col.id"
            class="flex-none w-72 flex flex-col rounded-xl bg-gray-100 dark:bg-gray-800/60 max-h-full"
            :style="col.color ? { borderTop: `3px solid ${col.color}`, borderRadius: '0.75rem 0.75rem 0 0' } : {}"
          >
            <!-- Column header -->
            <div class="flex items-center gap-2 px-3 pt-3 pb-2">
              <span
                class="column-drag-handle text-gray-300 dark:text-gray-600 select-none text-sm transition-colors"
                :class="hasActiveFilters ? 'cursor-not-allowed opacity-40' : 'cursor-grab active:cursor-grabbing'"
                :title="hasActiveFilters ? 'Clear filters to reorder' : undefined"
              >⠿</span>

              <input
                v-if="editingColumnId === col.id"
                v-model="editingTitle"
                class="flex-1 bg-transparent text-sm font-semibold outline-none border-b border-primary-500 py-0.5"
                @blur="saveColumnTitle(col)"
                @keyup.enter="saveColumnTitle(col)"
                @keyup.escape="editingColumnId = null"
              />
              <span
                v-else
                class="flex-1 text-sm font-semibold text-gray-700 dark:text-gray-200 cursor-pointer hover:text-primary-600 truncate"
                @dblclick="startEditTitle(col)"
              >
                {{ col.title }}
              </span>

              <!-- Card count: "visible/total" when filtered, else "total" -->
              <span class="text-xs text-gray-400 shrink-0 tabular-nums">
                <template v-if="hasActiveFilters">
                  <span
                    :class="visibleCardCount(col) < (col.cards?.length ?? 0) ? 'text-primary-500 font-medium' : ''"
                  >{{ visibleCardCount(col) }}</span>/{{ col.cards?.length ?? 0 }}
                </template>
                <template v-else>{{ col.cards?.length ?? 0 }}</template>
              </span>

              <div class="relative">
                <button
                  class="text-gray-400 hover:text-gray-600 dark:hover:text-gray-200 text-lg leading-none px-1"
                  @click="openMenuId = openMenuId === col.id ? null : col.id"
                >
                  ···
                </button>
                <div
                  v-if="openMenuId === col.id"
                  v-click-outside="() => openMenuId = null"
                  class="absolute right-0 top-full mt-1 w-36 card py-1 z-10 shadow-lg"
                >
                  <button
                    class="w-full text-left px-3 py-2 text-sm hover:bg-gray-50 dark:hover:bg-gray-700"
                    @click="startColorPicker(col)"
                  >
                    Change color
                  </button>
                  <button
                    class="w-full text-left px-3 py-2 text-sm text-red-500 hover:bg-red-50 dark:hover:bg-red-900/20"
                    @click="handleDeleteColumn(col.id)"
                  >
                    Delete column
                  </button>
                </div>
              </div>
            </div>

            <!-- Color picker -->
            <div v-if="colorPickerColumnId === col.id" class="px-3 pb-2">
              <div class="flex gap-1.5 flex-wrap">
                <button
                  v-for="c in COLUMN_COLORS"
                  :key="c"
                  class="w-5 h-5 rounded-full border-2 transition-transform hover:scale-110"
                  :style="{ backgroundColor: c, borderColor: col.color === c ? '#fff' : c, outline: col.color === c ? `2px solid ${c}` : 'none' }"
                  @click="handleColorChange(col, c)"
                />
                <button
                  class="w-5 h-5 rounded-full border-2 border-gray-300 bg-white dark:bg-gray-700 text-xs flex items-center justify-center"
                  @click="handleColorChange(col, null)"
                >✕</button>
              </div>
            </div>

            <!-- Cards (draggable, disabled when filters active) -->
            <VueDraggable
              v-model="col.cards"
              tag="div"
              class="flex-1 overflow-y-auto px-2 py-1 min-h-[48px]"
              :class="!hasActiveFilters ? 'space-y-2' : 'space-y-2'"
              :group="{ name: 'cards' }"
              :animation="150"
              :disabled="hasActiveFilters"
              @end="kanbanStore.persistCardReorder()"
            >
              <div
                v-for="card in col.cards"
                :key="card.id"
                v-show="cardMatchesFilters(card)"
              >
                <KanbanCard :card="card" @open="openCard" />
              </div>
            </VueDraggable>

            <!-- No matching cards empty state -->
            <div
              v-if="hasActiveFilters && visibleCardCount(col) === 0 && (col.cards?.length ?? 0) > 0"
              class="px-3 py-3 text-center"
            >
              <p class="text-xs text-gray-400">No cards match filters</p>
            </div>

            <!-- Truly empty column (no cards at all) -->
            <div
              v-else-if="!hasActiveFilters && !(col.cards?.length)"
              class="px-3 py-2 text-center"
            >
              <p class="text-xs text-gray-400">No cards yet</p>
            </div>

            <!-- Add card -->
            <div class="px-2 pb-2 pt-1">
              <div v-if="addCardColumnId === col.id">
                <textarea
                  ref="addCardInput"
                  v-model="newCardTitle"
                  rows="2"
                  placeholder="Card title..."
                  class="input text-sm resize-none mb-1.5 w-full"
                  @keydown.enter.prevent="handleAddCard(col.id)"
                  @keyup.escape="addCardColumnId = null"
                />
                <div class="flex gap-1.5">
                  <button class="btn-primary text-xs flex-1" :disabled="addingCard" @click="handleAddCard(col.id)">Add</button>
                  <button class="btn-secondary text-xs" @click="addCardColumnId = null">Cancel</button>
                </div>
              </div>
              <button
                v-else
                class="w-full text-left text-sm text-gray-400 hover:text-gray-600 dark:hover:text-gray-200 px-2 py-1.5 rounded-lg hover:bg-gray-200 dark:hover:bg-gray-700 transition-colors"
                @click="openAddCard(col.id)"
              >
                + Add card
              </button>
            </div>
          </div>
        </VueDraggable>

        <!-- Add column -->
        <div class="flex-none w-72 shrink-0">
          <div v-if="!showAddColumn">
            <button
              class="w-full text-sm text-gray-500 hover:text-gray-700 dark:hover:text-gray-200 bg-gray-200/60 dark:bg-gray-800/40 hover:bg-gray-200 dark:hover:bg-gray-800 rounded-xl px-4 py-3 transition-colors text-left"
              @click="openAddColumn"
            >
              + Add column
            </button>
          </div>
          <div v-else class="rounded-xl bg-gray-100 dark:bg-gray-800/60 p-3">
            <input
              ref="addColumnInput"
              v-model="newColumnTitle"
              type="text"
              placeholder="Column title"
              class="input text-sm mb-2"
              maxlength="100"
              @keyup.enter="handleAddColumn"
              @keyup.escape="showAddColumn = false"
            />
            <div class="flex gap-1.5 mb-3 flex-wrap">
              <button
                v-for="c in COLUMN_COLORS"
                :key="c"
                class="w-5 h-5 rounded-full border-2 transition-transform hover:scale-110"
                :style="{ backgroundColor: c, borderColor: newColumnColor === c ? '#fff' : c, outline: newColumnColor === c ? `2px solid ${c}` : 'none' }"
                @click="newColumnColor = newColumnColor === c ? null : c"
              />
            </div>
            <div class="flex gap-2">
              <button class="btn-primary text-sm flex-1" :disabled="addingColumn" @click="handleAddColumn">Add</button>
              <button class="btn-secondary text-sm" @click="showAddColumn = false">Cancel</button>
            </div>
          </div>
        </div>

      </div>
    </div>

    <!-- Card detail modal -->
    <CardDetailModal
      :card="activeCard"
      :workspace-members="workspaceMembers"
      @close="activeCard = null"
    />

    <!-- Activity panel -->
    <ActivityPanel
      ref="activityPanel"
      :open="showActivity"
      :board-id="route.params.boardId"
      @close="showActivity = false"
    />
  </div>
</template>

<script setup>
import { ref, reactive, computed, watch, onMounted, onUnmounted, nextTick } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { VueDraggable } from 'vue-draggable-plus'
import { useKanbanStore } from '@/stores/kanban'
import { useWorkspaceStore } from '@/stores/workspace'
import { useUiStore } from '@/stores/ui'
import { useWebSocket } from '@/composables/useWebSocket'
import KanbanCard from '@/components/KanbanCard.vue'
import CardDetailModal from '@/components/CardDetailModal.vue'
import ActivityPanel from '@/components/ActivityPanel.vue'
import BoardFilters from '@/components/BoardFilters.vue'

const route = useRoute()
const router = useRouter()
const kanbanStore = useKanbanStore()
const workspaceStore = useWorkspaceStore()
const uiStore = useUiStore()

const COLUMN_COLORS = ['#ef4444','#f97316','#eab308','#22c55e','#3b82f6','#8b5cf6','#ec4899','#06b6d4']

// ── Filters ────────────────────────────────────────────────────────────────

const filters = reactive({ search: '', priorities: [], labelIds: [], assigneeIds: [] })

const hasActiveFilters = computed(() =>
  !!filters.search || filters.priorities.length > 0 ||
  filters.labelIds.length > 0 || filters.assigneeIds.length > 0,
)

function cardMatchesFilters(card) {
  if (filters.search && !card.title.toLowerCase().includes(filters.search.toLowerCase())) return false
  if (filters.priorities.length && !filters.priorities.includes(card.priority)) return false
  if (filters.labelIds.length && !filters.labelIds.some(id => card.labels?.some(l => l.id === id))) return false
  if (filters.assigneeIds.length && !filters.assigneeIds.some(id => card.assignees?.some(a => a.id === id))) return false
  return true
}

function visibleCardCount(col) {
  if (!hasActiveFilters.value) return col.cards?.length ?? 0
  return col.cards?.filter(c => cardMatchesFilters(c)).length ?? 0
}

const totalCards = computed(() =>
  kanbanStore.columns.reduce((s, c) => s + (c.cards?.length ?? 0), 0),
)

const visibleTotal = computed(() =>
  kanbanStore.columns.reduce((s, c) => s + visibleCardCount(c), 0),
)

// ── Workspace members ──────────────────────────────────────────────────────

const workspaceMembers = computed(() => workspaceStore.activeWorkspace?.members ?? [])

// ── Column state ───────────────────────────────────────────────────────────

const editingColumnId = ref(null)
const editingTitle = ref('')
const openMenuId = ref(null)
const colorPickerColumnId = ref(null)

const showAddColumn = ref(false)
const newColumnTitle = ref('')
const newColumnColor = ref(null)
const addingColumn = ref(false)
const addColumnInput = ref(null)

// ── Card state ─────────────────────────────────────────────────────────────

const addCardColumnId = ref(null)
const newCardTitle = ref('')
const addingCard = ref(false)
const addCardInput = ref(null)
const activeCard = ref(null)

// ── Activity panel ─────────────────────────────────────────────────────────

const showActivity = ref(false)
const activityPanel = ref(null)

// ── WebSocket ──────────────────────────────────────────────────────────────

const wsConnected = ref(false)
let wsDisconnect = null

onMounted(async () => {
  try {
    await kanbanStore.fetchBoard(route.params.boardId)
    if (kanbanStore.board?.workspace_id) {
      await workspaceStore.fetchWorkspace(kanbanStore.board.workspace_id)
    }
    const ws = useWebSocket(route.params.boardId, (event) => {
      if (event.type === 'activity.created') {
        activityPanel.value?.prependEntry(event.payload)
      } else {
        kanbanStore.applyEvent(event)
      }
    })
    watch(ws.connected, (v) => { wsConnected.value = v }, { immediate: true })
    wsDisconnect = ws.disconnect
  } catch {
    router.push('/workspaces')
  }
})

onUnmounted(() => {
  wsDisconnect?.()
  kanbanStore.clear()
})

// ── Card modal ─────────────────────────────────────────────────────────────

function openCard(card) { activeCard.value = card }

// ── Column actions ─────────────────────────────────────────────────────────

function startEditTitle(col) {
  editingColumnId.value = col.id
  editingTitle.value = col.title
  openMenuId.value = null
}

async function saveColumnTitle(col) {
  const trimmed = editingTitle.value.trim()
  if (trimmed && trimmed !== col.title) {
    try { await kanbanStore.updateColumn(col.id, { title: trimmed }) }
    catch { uiStore.addToast('Failed to rename column', 'error') }
  }
  editingColumnId.value = null
}

function startColorPicker(col) {
  colorPickerColumnId.value = colorPickerColumnId.value === col.id ? null : col.id
  openMenuId.value = null
}

async function handleColorChange(col, color) {
  colorPickerColumnId.value = null
  try { await kanbanStore.updateColumn(col.id, { color }) }
  catch { uiStore.addToast('Failed to update color', 'error') }
}

async function handleDeleteColumn(columnId) {
  openMenuId.value = null
  try {
    await kanbanStore.deleteColumn(columnId)
    uiStore.addToast('Column deleted', 'success')
  } catch { uiStore.addToast('Failed to delete column', 'error') }
}

async function openAddColumn() {
  showAddColumn.value = true
  newColumnTitle.value = ''
  newColumnColor.value = null
  await nextTick()
  addColumnInput.value?.focus()
}

async function handleAddColumn() {
  if (!newColumnTitle.value.trim()) return
  addingColumn.value = true
  try {
    await kanbanStore.addColumn(newColumnTitle.value.trim(), newColumnColor.value)
    newColumnTitle.value = ''
    newColumnColor.value = null
    showAddColumn.value = false
  } catch { uiStore.addToast('Failed to add column', 'error') }
  finally { addingColumn.value = false }
}

// ── Card actions ───────────────────────────────────────────────────────────

async function openAddCard(columnId) {
  addCardColumnId.value = columnId
  newCardTitle.value = ''
  await nextTick()
  if (addCardInput.value) {
    const el = Array.isArray(addCardInput.value) ? addCardInput.value[0] : addCardInput.value
    el?.focus()
  }
}

async function handleAddCard(columnId) {
  if (!newCardTitle.value.trim()) return
  addingCard.value = true
  try {
    await kanbanStore.addCard(columnId, newCardTitle.value.trim())
    newCardTitle.value = ''
    addCardColumnId.value = null
  } catch { uiStore.addToast('Failed to add card', 'error') }
  finally { addingCard.value = false }
}

// ── v-click-outside directive ──────────────────────────────────────────────

const vClickOutside = {
  mounted(el, binding) {
    el._clickOutside = (e) => { if (!el.contains(e.target)) binding.value(e) }
    document.addEventListener('click', el._clickOutside)
  },
  unmounted(el) { document.removeEventListener('click', el._clickOutside) },
}
</script>

<style scoped>
:deep(.sortable-ghost) {
  opacity: 0.35;
  border-radius: 0.75rem;
  background: theme('colors.primary.100');
}

:deep(.sortable-drag) {
  opacity: 0.95;
  box-shadow: 0 20px 40px rgba(0, 0, 0, 0.2);
  transform: rotate(1.5deg);
}
</style>
