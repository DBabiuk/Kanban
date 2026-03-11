<template>
  <Teleport to="body">
    <div
      v-if="card"
      class="fixed inset-0 z-50 flex items-start justify-center p-4 pt-16 bg-black/40 overflow-y-auto"
      @click.self="$emit('close')"
    >
      <div class="card w-full max-w-2xl mb-8">
        <!-- Header -->
        <div class="flex items-start gap-3 p-5 border-b border-gray-100 dark:border-gray-700">
          <textarea
            v-model="localCard.title"
            rows="1"
            class="flex-1 text-lg font-semibold bg-transparent resize-none outline-none border-b-2 border-transparent focus:border-primary-500 py-0.5 dark:text-white leading-snug"
            @blur="saveField('title', localCard.title)"
            @keydown.enter.prevent="saveField('title', localCard.title)"
          />
          <button
            class="text-gray-400 hover:text-gray-600 dark:hover:text-gray-200 shrink-0 text-xl"
            @click="$emit('close')"
          >
            ✕
          </button>
        </div>

        <div class="p-5 grid grid-cols-3 gap-6">
          <!-- Left column: description -->
          <div class="col-span-2 space-y-5">
            <div>
              <label class="block text-xs font-semibold text-gray-500 uppercase tracking-wider mb-2">
                Description
              </label>
              <textarea
                v-model="localCard.description"
                rows="5"
                placeholder="Add a description..."
                class="input text-sm resize-none"
                @blur="saveField('description', localCard.description)"
              />
            </div>

            <!-- Labels section -->
            <div>
              <label class="block text-xs font-semibold text-gray-500 uppercase tracking-wider mb-2">
                Labels
              </label>
              <div class="flex flex-wrap gap-1.5 mb-2">
                <span
                  v-for="label in card.labels"
                  :key="label.id"
                  class="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-medium text-white"
                  :style="{ backgroundColor: label.color }"
                >
                  {{ label.name }}
                  <button class="hover:opacity-70" @click="kanbanStore.toggleCardLabel(card.id, label.id)">✕</button>
                </span>
              </div>
              <!-- Label picker -->
              <div class="relative">
                <button
                  class="btn-secondary text-xs"
                  @click="showLabelPicker = !showLabelPicker"
                >
                  + Add label
                </button>
                <div
                  v-if="showLabelPicker"
                  class="absolute top-full left-0 mt-1 w-56 card py-2 shadow-xl z-10"
                >
                  <div
                    v-for="label in kanbanStore.boardLabels"
                    :key="label.id"
                    class="flex items-center gap-2 px-3 py-1.5 hover:bg-gray-50 dark:hover:bg-gray-700 cursor-pointer"
                    @click="kanbanStore.toggleCardLabel(card.id, label.id)"
                  >
                    <div class="w-3 h-3 rounded-full" :style="{ backgroundColor: label.color }" />
                    <span class="text-sm flex-1">{{ label.name }}</span>
                    <span v-if="card.labels.some(l => l.id === label.id)" class="text-primary-500 text-xs">✓</span>
                  </div>
                  <div class="border-t border-gray-100 dark:border-gray-700 mt-1 pt-1 px-3">
                    <form class="flex gap-1.5" @submit.prevent="handleCreateLabel">
                      <input
                        v-model="newLabelName"
                        placeholder="New label"
                        class="input text-xs flex-1"
                        maxlength="50"
                      />
                      <input v-model="newLabelColor" type="color" class="w-8 h-7 rounded cursor-pointer border-0" />
                      <button type="submit" class="btn-primary text-xs px-2">+</button>
                    </form>
                  </div>
                </div>
              </div>
            </div>
          </div>

          <!-- Right column: meta -->
          <div class="space-y-4">
            <!-- Priority -->
            <div>
              <label class="block text-xs font-semibold text-gray-500 uppercase tracking-wider mb-1.5">
                Priority
              </label>
              <select
                v-model="localCard.priority"
                class="input text-sm"
                @change="saveField('priority', localCard.priority)"
              >
                <option value="none">None</option>
                <option value="low">Low</option>
                <option value="medium">Medium</option>
                <option value="high">High</option>
                <option value="urgent">Urgent</option>
              </select>
            </div>

            <!-- Deadline -->
            <div>
              <label class="block text-xs font-semibold text-gray-500 uppercase tracking-wider mb-1.5">
                Deadline
              </label>
              <input
                v-model="localDeadline"
                type="datetime-local"
                class="input text-sm"
                @change="saveDeadline"
              />
            </div>

            <!-- Assignees -->
            <div>
              <label class="block text-xs font-semibold text-gray-500 uppercase tracking-wider mb-1.5">
                Assignees
              </label>
              <div class="flex flex-wrap gap-1.5 mb-2">
                <div
                  v-for="user in card.assignees"
                  :key="user.id"
                  class="flex items-center gap-1 bg-gray-100 dark:bg-gray-700 rounded-full pl-1 pr-2 py-0.5"
                >
                  <div class="w-5 h-5 rounded-full bg-primary-500 flex items-center justify-center text-white text-[9px] font-bold">
                    {{ user.full_name.charAt(0).toUpperCase() }}
                  </div>
                  <span class="text-xs">{{ user.full_name.split(' ')[0] }}</span>
                  <button
                    class="text-gray-400 hover:text-red-500 text-xs ml-0.5"
                    @click="kanbanStore.toggleAssignee(card.id, user.id)"
                  >✕</button>
                </div>
              </div>
              <div class="relative">
                <button
                  class="btn-secondary text-xs"
                  @click="showAssigneePicker = !showAssigneePicker"
                >
                  + Assign
                </button>
                <div
                  v-if="showAssigneePicker && workspaceMembers.length"
                  class="absolute top-full left-0 mt-1 w-48 card py-1 shadow-xl z-10"
                >
                  <div
                    v-for="m in workspaceMembers"
                    :key="m.user.id"
                    class="flex items-center gap-2 px-3 py-2 hover:bg-gray-50 dark:hover:bg-gray-700 cursor-pointer"
                    @click="kanbanStore.toggleAssignee(card.id, m.user.id)"
                  >
                    <div class="w-6 h-6 rounded-full bg-primary-500 flex items-center justify-center text-white text-xs font-bold shrink-0">
                      {{ m.user.full_name.charAt(0).toUpperCase() }}
                    </div>
                    <span class="text-sm flex-1 truncate">{{ m.user.full_name }}</span>
                    <span v-if="card.assignees.some(u => u.id === m.user.id)" class="text-primary-500 text-xs">✓</span>
                  </div>
                </div>
              </div>
            </div>

            <!-- Creator -->
            <div v-if="card.creator" class="text-xs text-gray-400 pt-2 border-t border-gray-100 dark:border-gray-700">
              <p>Created by <span class="font-medium">{{ card.creator.full_name }}</span></p>
              <p>{{ formatDate(card.created_at) }}</p>
            </div>
          </div>
        </div>

        <!-- Footer -->
        <div class="flex justify-end px-5 py-3 border-t border-gray-100 dark:border-gray-700">
          <button
            class="btn-danger text-sm"
            @click="handleDelete"
          >
            Delete card
          </button>
        </div>
      </div>
    </div>
  </Teleport>
</template>

<script setup>
import { ref, watch, computed } from 'vue'
import { useKanbanStore } from '@/stores/kanban'
import { useUiStore } from '@/stores/ui'

const props = defineProps({
  card: { type: Object, default: null },
  workspaceMembers: { type: Array, default: () => [] },
})
const emit = defineEmits(['close'])

const kanbanStore = useKanbanStore()
const uiStore = useUiStore()

const localCard = ref({})
const localDeadline = ref('')
const showLabelPicker = ref(false)
const showAssigneePicker = ref(false)
const newLabelName = ref('')
const newLabelColor = ref('#3b82f6')

watch(
  () => props.card,
  (card) => {
    if (card) {
      localCard.value = { ...card }
      localDeadline.value = card.deadline
        ? new Date(card.deadline).toISOString().slice(0, 16)
        : ''
    }
    showLabelPicker.value = false
    showAssigneePicker.value = false
  },
  { immediate: true }
)

async function saveField(field, value) {
  if (!props.card || localCard.value[field] === props.card[field]) return
  try {
    await kanbanStore.updateCard(props.card.id, { [field]: value })
  } catch (err) {
    uiStore.addToast(err.response?.data?.detail || `Failed to update ${field}`, 'error')
    localCard.value[field] = props.card[field] // revert
  }
}

async function saveDeadline() {
  if (!props.card) return
  const value = localDeadline.value || null
  try {
    await kanbanStore.updateCard(props.card.id, { deadline: value })
  } catch (err) {
    uiStore.addToast(err.response?.data?.detail || 'Failed to update deadline', 'error')
    localDeadline.value = props.card.deadline
      ? new Date(props.card.deadline).toISOString().slice(0, 16)
      : ''
  }
}

async function handleDelete() {
  if (!confirm('Delete this card?')) return
  try {
    await kanbanStore.deleteCard(props.card.id)
    emit('close')
    uiStore.addToast('Card deleted', 'success')
  } catch {
    uiStore.addToast('Failed to delete card', 'error')
  }
}

async function handleCreateLabel() {
  if (!newLabelName.value.trim()) return
  try {
    await kanbanStore.createLabel(newLabelName.value.trim(), newLabelColor.value)
    newLabelName.value = ''
    uiStore.addToast('Label created', 'success')
  } catch {
    uiStore.addToast('Failed to create label', 'error')
  }
}

function formatDate(iso) {
  return new Date(iso).toLocaleDateString('en', {
    month: 'short', day: 'numeric', year: 'numeric',
  })
}
</script>
