<template>
  <Teleport to="body">
    <div
      v-if="show"
      class="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/40"
      @click.self="$emit('close')"
    >
      <div class="card p-6 w-full max-w-md">
        <h2 class="text-lg font-semibold mb-4">Create board</h2>

        <form @submit.prevent="handleSubmit">
          <div class="mb-4">
            <label class="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
              Board title
            </label>
            <input
              ref="inputRef"
              v-model="title"
              type="text"
              placeholder="e.g. Product Roadmap"
              class="input"
              maxlength="255"
              :class="{ 'border-red-400 focus:ring-red-400': error }"
            />
            <p v-if="error" class="mt-1 text-xs text-red-500">{{ error }}</p>
          </div>

          <div class="mb-6">
            <label class="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
              Description <span class="text-gray-400">(optional)</span>
            </label>
            <textarea
              v-model="description"
              rows="2"
              placeholder="What is this board for?"
              class="input resize-none"
            />
          </div>

          <div class="flex gap-3 justify-end">
            <button type="button" class="btn-secondary" @click="$emit('close')">Cancel</button>
            <button type="submit" class="btn-primary" :disabled="loading">
              <span v-if="loading" class="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" />
              Create board
            </button>
          </div>
        </form>
      </div>
    </div>
  </Teleport>
</template>

<script setup>
import { ref, watch, nextTick } from 'vue'
import { useBoardStore } from '@/stores/board'
import { useUiStore } from '@/stores/ui'

const props = defineProps({ show: Boolean, workspaceId: String })
const emit = defineEmits(['close', 'created'])

const boardStore = useBoardStore()
const uiStore = useUiStore()

const title = ref('')
const description = ref('')
const error = ref('')
const loading = ref(false)
const inputRef = ref(null)

watch(
  () => props.show,
  async (val) => {
    if (val) {
      title.value = ''
      description.value = ''
      error.value = ''
      await nextTick()
      inputRef.value?.focus()
    }
  }
)

async function handleSubmit() {
  error.value = ''
  if (!title.value.trim()) {
    error.value = 'Title is required'
    return
  }
  loading.value = true
  try {
    const board = await boardStore.createBoard(
      props.workspaceId,
      title.value.trim(),
      description.value.trim() || null,
    )
    uiStore.addToast('Board created', 'success')
    emit('created', board)
    emit('close')
  } catch (err) {
    error.value = err.response?.data?.detail || 'Failed to create board'
  } finally {
    loading.value = false
  }
}
</script>
