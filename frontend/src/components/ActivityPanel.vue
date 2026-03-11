<template>
  <!-- Slide-in overlay -->
  <Transition
    enter-active-class="transition-transform duration-300 ease-out"
    enter-from-class="translate-x-full"
    enter-to-class="translate-x-0"
    leave-active-class="transition-transform duration-200 ease-in"
    leave-from-class="translate-x-0"
    leave-to-class="translate-x-full"
  >
    <aside
      v-if="open"
      class="fixed right-0 top-14 bottom-0 w-80 bg-white dark:bg-gray-900 border-l border-gray-200 dark:border-gray-700 flex flex-col z-20 shadow-xl"
    >
      <!-- Header -->
      <div class="flex items-center justify-between px-4 py-3 border-b border-gray-200 dark:border-gray-700 shrink-0">
        <h2 class="text-sm font-semibold text-gray-800 dark:text-gray-100">Activity</h2>
        <button
          class="text-gray-400 hover:text-gray-600 dark:hover:text-gray-200 p-1 rounded"
          @click="$emit('close')"
        >
          ✕
        </button>
      </div>

      <!-- Loading -->
      <div v-if="loading" class="flex-1 flex items-center justify-center">
        <div class="w-6 h-6 border-2 border-primary-500 border-t-transparent rounded-full animate-spin" />
      </div>

      <!-- Empty -->
      <div
        v-else-if="!entries.length"
        class="flex-1 flex flex-col items-center justify-center gap-2 text-gray-400 text-sm px-6 text-center"
      >
        <span class="text-3xl">📋</span>
        <p>No activity yet. Start making changes to the board!</p>
      </div>

      <!-- Feed -->
      <ul v-else class="flex-1 overflow-y-auto divide-y divide-gray-100 dark:divide-gray-800">
        <li
          v-for="entry in entries"
          :key="entry.id"
          class="flex gap-3 px-4 py-3 hover:bg-gray-50 dark:hover:bg-gray-800/50 transition-colors"
        >
          <!-- Avatar -->
          <div
            class="w-7 h-7 rounded-full shrink-0 flex items-center justify-center text-white text-xs font-bold mt-0.5"
            :style="{ background: avatarColor(entry.actor?.full_name) }"
          >
            {{ initial(entry.actor?.full_name) }}
          </div>

          <!-- Text -->
          <div class="min-w-0">
            <p class="text-xs text-gray-700 dark:text-gray-300 leading-snug">
              <span class="font-semibold">{{ entry.actor?.full_name ?? 'Someone' }}</span>
              {{ ' ' + formatAction(entry) }}
            </p>
            <p class="text-[11px] text-gray-400 mt-0.5">{{ timeAgo(entry.created_at) }}</p>
          </div>
        </li>
      </ul>

      <!-- Load more -->
      <div v-if="hasMore" class="px-4 py-3 border-t border-gray-100 dark:border-gray-800 shrink-0">
        <button
          class="w-full text-xs text-primary-600 hover:text-primary-700 font-medium py-1"
          :disabled="loadingMore"
          @click="loadMore"
        >
          {{ loadingMore ? 'Loading…' : 'Load more' }}
        </button>
      </div>
    </aside>
  </Transition>
</template>

<script setup>
import { ref, watch } from 'vue'
import { activityApi } from '@/api/activity'

const props = defineProps({
  open: { type: Boolean, required: true },
  boardId: { type: String, required: true },
})
defineEmits(['close'])

const PAGE = 50
const entries = ref([])
const loading = ref(false)
const loadingMore = ref(false)
const hasMore = ref(false)

// ── Data loading ───────────────────────────────────────────────────────────

async function load() {
  loading.value = true
  try {
    const { data } = await activityApi.list(props.boardId, { limit: PAGE, offset: 0 })
    entries.value = data
    hasMore.value = data.length === PAGE
  } finally {
    loading.value = false
  }
}

async function loadMore() {
  loadingMore.value = true
  try {
    const { data } = await activityApi.list(props.boardId, { limit: PAGE, offset: entries.value.length })
    entries.value.push(...data)
    hasMore.value = data.length === PAGE
  } finally {
    loadingMore.value = false
  }
}

// Fetch when panel opens
watch(() => props.open, (v) => { if (v) load() })

// ── Public: prepend entry received via WebSocket ───────────────────────────
function prependEntry(entry) {
  entries.value.unshift(entry)
}

defineExpose({ prependEntry })

// ── Formatting ─────────────────────────────────────────────────────────────

const ACTION_TEXT = {
  created:      (m, t) => `created ${t} "${m.title ?? m.card_title ?? ''}"`,
  updated:      (m, t) => `updated ${t} "${m.title ?? m.card_title ?? ''}"`,
  deleted:      (m, t) => `deleted ${t} "${m.title ?? m.card_title ?? ''}"`,
  moved:        (m)    => `moved card "${m.title}" to another column`,
  label_added:  (m)    => `added a label to "${m.card_title}"`,
  label_removed:(m)    => `removed a label from "${m.card_title}"`,
  assigned:     (m)    => `was assigned to "${m.card_title}"`,
  unassigned:   (m)    => `was unassigned from "${m.card_title}"`,
}

function formatAction(entry) {
  const fn = ACTION_TEXT[entry.action]
  return fn ? fn(entry.meta, entry.entity_type) : entry.action
}

function timeAgo(iso) {
  const diff = Date.now() - new Date(iso).getTime()
  const mins = Math.floor(diff / 60_000)
  if (mins < 1)  return 'just now'
  if (mins < 60) return `${mins}m ago`
  const hrs = Math.floor(mins / 60)
  if (hrs < 24)  return `${hrs}h ago`
  const days = Math.floor(hrs / 24)
  return `${days}d ago`
}

function initial(name) {
  return name ? name.charAt(0).toUpperCase() : '?'
}

// Stable colour derived from name string
const PALETTE = ['#6366f1','#8b5cf6','#ec4899','#f97316','#22c55e','#06b6d4','#3b82f6','#eab308']
function avatarColor(name) {
  if (!name) return '#9ca3af'
  let hash = 0
  for (const ch of name) hash = (hash * 31 + ch.charCodeAt(0)) & 0xffffffff
  return PALETTE[Math.abs(hash) % PALETTE.length]
}
</script>
