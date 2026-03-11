<template>
  <Teleport to="body">
    <div
      v-if="show"
      class="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/40"
      @click.self="$emit('close')"
    >
      <div class="card p-6 w-full max-w-md">
        <h2 class="text-lg font-semibold mb-4">Create workspace</h2>

        <form @submit.prevent="handleSubmit">
          <div class="mb-4">
            <label class="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
              Workspace name
            </label>
            <input
              ref="inputRef"
              v-model="name"
              type="text"
              placeholder="e.g. My Team"
              class="input"
              maxlength="100"
              :class="{ 'border-red-400 focus:ring-red-400': error }"
            />
            <p v-if="error" class="mt-1 text-xs text-red-500">{{ error }}</p>
          </div>

          <div v-if="name" class="mb-4 text-xs text-gray-400">
            Slug: <span class="font-mono text-gray-600 dark:text-gray-300">{{ preview }}</span>
          </div>

          <div class="flex gap-3 justify-end">
            <button type="button" class="btn-secondary" @click="$emit('close')">Cancel</button>
            <button type="submit" class="btn-primary" :disabled="loading">
              <span v-if="loading" class="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" />
              Create
            </button>
          </div>
        </form>
      </div>
    </div>
  </Teleport>
</template>

<script setup>
import { ref, computed, watch, nextTick } from 'vue'
import { useWorkspaceStore } from '@/stores/workspace'
import { useUiStore } from '@/stores/ui'

const props = defineProps({ show: Boolean })
const emit = defineEmits(['close', 'created'])

const workspaceStore = useWorkspaceStore()
const uiStore = useUiStore()

const name = ref('')
const error = ref('')
const loading = ref(false)
const inputRef = ref(null)

const preview = computed(() =>
  name.value
    .toLowerCase()
    .trim()
    .replace(/[^\w\s-]/g, '')
    .replace(/[\s_]+/g, '-')
    .replace(/-+/g, '-')
    .replace(/^-|-$/g, '') || 'workspace'
)

watch(
  () => props.show,
  async (val) => {
    if (val) {
      name.value = ''
      error.value = ''
      await nextTick()
      inputRef.value?.focus()
    }
  }
)

async function handleSubmit() {
  error.value = ''
  if (!name.value.trim()) {
    error.value = 'Name is required'
    return
  }
  loading.value = true
  try {
    const workspace = await workspaceStore.createWorkspace(name.value.trim())
    uiStore.addToast('Workspace created', 'success')
    emit('created', workspace)
    emit('close')
  } catch (err) {
    error.value = err.response?.data?.detail || 'Failed to create workspace'
  } finally {
    loading.value = false
  }
}
</script>
