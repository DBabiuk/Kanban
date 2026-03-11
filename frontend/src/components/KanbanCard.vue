<template>
  <div
    class="bg-white dark:bg-gray-700 rounded-lg p-3 shadow-sm border border-gray-200 dark:border-gray-600 hover:border-primary-300 dark:hover:border-primary-600 cursor-pointer transition-all group"
    @click="$emit('open', card)"
  >
    <!-- Labels row -->
    <div v-if="card.labels?.length" class="flex flex-wrap gap-1 mb-2">
      <span
        v-for="label in card.labels"
        :key="label.id"
        class="h-1.5 rounded-full min-w-[24px]"
        :style="{ backgroundColor: label.color }"
        :title="label.name"
      />
    </div>

    <!-- Title -->
    <p class="text-sm text-gray-800 dark:text-gray-100 leading-snug line-clamp-3">
      {{ card.title }}
    </p>

    <!-- Meta row -->
    <div class="flex items-center gap-2 mt-2 flex-wrap">
      <!-- Priority -->
      <span
        v-if="card.priority && card.priority !== 'none'"
        class="inline-flex items-center gap-1 text-xs font-medium px-1.5 py-0.5 rounded"
        :class="priorityClass(card.priority)"
      >
        <span class="text-[10px]">{{ priorityIcon(card.priority) }}</span>
        {{ card.priority }}
      </span>

      <!-- Deadline -->
      <span
        v-if="card.deadline"
        class="inline-flex items-center gap-1 text-xs px-1.5 py-0.5 rounded"
        :class="deadlineClass(card.deadline)"
      >
        📅 {{ formatDeadline(card.deadline) }}
      </span>

      <!-- Assignee avatars (right-aligned) -->
      <div v-if="card.assignees?.length" class="ml-auto flex -space-x-1">
        <div
          v-for="(user, idx) in card.assignees.slice(0, 3)"
          :key="user.id"
          class="w-5 h-5 rounded-full bg-primary-500 flex items-center justify-center text-white text-[9px] font-bold border border-white dark:border-gray-700"
          :title="user.full_name"
        >
          {{ user.full_name.charAt(0).toUpperCase() }}
        </div>
        <div
          v-if="card.assignees.length > 3"
          class="w-5 h-5 rounded-full bg-gray-300 dark:bg-gray-600 flex items-center justify-center text-[9px] font-bold border border-white"
        >
          +{{ card.assignees.length - 3 }}
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
defineProps({ card: { type: Object, required: true } })
defineEmits(['open'])

function priorityClass(p) {
  return {
    low: 'bg-blue-50 text-blue-600 dark:bg-blue-900/20 dark:text-blue-400',
    medium: 'bg-yellow-50 text-yellow-600 dark:bg-yellow-900/20 dark:text-yellow-400',
    high: 'bg-orange-50 text-orange-600 dark:bg-orange-900/20 dark:text-orange-400',
    urgent: 'bg-red-50 text-red-600 dark:bg-red-900/20 dark:text-red-400',
  }[p] ?? ''
}

function priorityIcon(p) {
  return { low: '↓', medium: '→', high: '↑', urgent: '‼' }[p] ?? ''
}

function formatDeadline(iso) {
  const d = new Date(iso)
  const now = new Date()
  const diff = d - now
  if (diff < 0) return 'Overdue'
  if (diff < 86400000) return 'Today'
  if (diff < 172800000) return 'Tomorrow'
  return d.toLocaleDateString('en', { month: 'short', day: 'numeric' })
}

function deadlineClass(iso) {
  const d = new Date(iso)
  const now = new Date()
  const diff = d - now
  if (diff < 0) return 'bg-red-50 text-red-600 dark:bg-red-900/20 dark:text-red-400'
  if (diff < 86400000) return 'bg-orange-50 text-orange-600 dark:bg-orange-900/20'
  return 'bg-gray-50 text-gray-500 dark:bg-gray-700 dark:text-gray-400'
}
</script>
