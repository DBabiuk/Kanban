<template>
  <div class="shrink-0 bg-white dark:bg-gray-900 border-b border-gray-200 dark:border-gray-700 px-6 py-2 flex items-center gap-3 flex-wrap min-h-[44px]">

    <!-- Search -->
    <div class="relative">
      <span class="absolute left-2.5 top-1/2 -translate-y-1/2 text-gray-400 text-[13px] pointer-events-none">🔍</span>
      <input
        v-model="localSearch"
        type="text"
        placeholder="Search cards…"
        class="pl-8 pr-3 py-1 text-sm bg-gray-50 dark:bg-gray-800 border border-gray-200 dark:border-gray-700 rounded-lg w-44 focus:outline-none focus:ring-2 focus:ring-primary-500 focus:border-transparent placeholder-gray-400"
      />
    </div>

    <span class="h-4 border-l border-gray-200 dark:border-gray-700" />

    <!-- Priority pills -->
    <div class="flex items-center gap-1.5">
      <span class="text-xs text-gray-400 font-medium select-none">Priority</span>
      <button
        v-for="p in PRIORITIES"
        :key="p.value"
        class="px-2 py-0.5 rounded-full text-xs font-medium transition-all border"
        :class="filters.priorities.includes(p.value)
          ? p.activeClass
          : 'border-transparent bg-gray-100 dark:bg-gray-800 text-gray-500 hover:bg-gray-200 dark:hover:bg-gray-700'"
        @click="toggle('priorities', p.value)"
      >
        {{ p.icon }} {{ p.label }}
      </button>
    </div>

    <template v-if="labels.length">
      <span class="h-4 border-l border-gray-200 dark:border-gray-700" />

      <!-- Label chips -->
      <div class="flex items-center gap-1.5 flex-wrap">
        <span class="text-xs text-gray-400 font-medium select-none">Labels</span>
        <button
          v-for="label in labels"
          :key="label.id"
          class="flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-medium transition-all border"
          :class="filters.labelIds.includes(label.id)
            ? 'border-current'
            : 'border-transparent opacity-45 hover:opacity-75'"
          :style="{ backgroundColor: label.color + '28', color: label.color,
                    borderColor: filters.labelIds.includes(label.id) ? label.color : undefined }"
          :title="label.name"
          @click="toggle('labelIds', label.id)"
        >
          <span class="w-1.5 h-1.5 rounded-full shrink-0" :style="{ backgroundColor: label.color }" />
          {{ label.name }}
        </button>
      </div>
    </template>

    <template v-if="members.length">
      <span class="h-4 border-l border-gray-200 dark:border-gray-700" />

      <!-- Assignee avatars -->
      <div class="flex items-center gap-1.5">
        <span class="text-xs text-gray-400 font-medium select-none">Assignee</span>
        <button
          v-for="m in members"
          :key="m.user.id"
          class="w-6 h-6 rounded-full flex items-center justify-center text-white text-[10px] font-bold transition-all"
          :class="filters.assigneeIds.includes(m.user.id)
            ? 'ring-2 ring-primary-500 ring-offset-1 dark:ring-offset-gray-900'
            : 'opacity-40 hover:opacity-70'"
          :style="{ backgroundColor: avatarColor(m.user.full_name) }"
          :title="m.user.full_name"
          @click="toggle('assigneeIds', m.user.id)"
        >
          {{ m.user.full_name.charAt(0).toUpperCase() }}
        </button>
      </div>
    </template>

    <!-- Clear all -->
    <button
      v-if="isActive"
      class="ml-auto text-xs text-primary-600 dark:text-primary-400 hover:text-primary-800 dark:hover:text-primary-300 font-medium px-2 py-1 rounded hover:bg-primary-50 dark:hover:bg-primary-900/20 transition-colors whitespace-nowrap"
      @click="clearAll"
    >
      ✕ Clear filters
    </button>
  </div>
</template>

<script setup>
/* eslint-disable vue/no-mutating-props */
import { ref, computed, watch } from 'vue'

const props = defineProps({
  filters: { type: Object, required: true },   // mutated directly (reactive)
  labels:  { type: Array,  default: () => [] },
  members: { type: Array,  default: () => [] },
})

// ── Search debounce ────────────────────────────────────────────────────────
const localSearch = ref(props.filters.search)

let debounceTimer = null
watch(localSearch, (v) => {
  clearTimeout(debounceTimer)
  debounceTimer = setTimeout(() => { props.filters.search = v }, 300)
})
// Sync when cleared externally (clearAll)
watch(() => props.filters.search, (v) => { if (!v) localSearch.value = '' })

// ── Helpers ────────────────────────────────────────────────────────────────
function toggle(key, value) {
  const arr = props.filters[key]
  const idx = arr.indexOf(value)
  if (idx === -1) arr.push(value)
  else arr.splice(idx, 1)
}

function clearAll() {
  props.filters.search = ''
  props.filters.priorities = []
  props.filters.labelIds = []
  props.filters.assigneeIds = []
  localSearch.value = ''
}

const isActive = computed(() =>
  localSearch.value ||
  props.filters.priorities.length ||
  props.filters.labelIds.length ||
  props.filters.assigneeIds.length,
)

// ── Constants ──────────────────────────────────────────────────────────────
const PRIORITIES = [
  { value: 'low',    label: 'Low',    icon: '↓',
    activeClass: 'bg-blue-50 text-blue-600 border-blue-200 dark:bg-blue-900/30 dark:text-blue-400 dark:border-blue-800' },
  { value: 'medium', label: 'Medium', icon: '→',
    activeClass: 'bg-yellow-50 text-yellow-600 border-yellow-200 dark:bg-yellow-900/30 dark:text-yellow-400 dark:border-yellow-800' },
  { value: 'high',   label: 'High',   icon: '↑',
    activeClass: 'bg-orange-50 text-orange-600 border-orange-200 dark:bg-orange-900/30 dark:text-orange-400 dark:border-orange-800' },
  { value: 'urgent', label: 'Urgent', icon: '‼',
    activeClass: 'bg-red-50 text-red-600 border-red-200 dark:bg-red-900/30 dark:text-red-400 dark:border-red-800' },
]

const PALETTE = ['#6366f1','#8b5cf6','#ec4899','#f97316','#22c55e','#06b6d4','#3b82f6','#eab308']
function avatarColor(name) {
  let hash = 0
  for (const ch of (name ?? '')) hash = (hash * 31 + ch.charCodeAt(0)) & 0xffffffff
  return PALETTE[Math.abs(hash) % PALETTE.length]
}
</script>
