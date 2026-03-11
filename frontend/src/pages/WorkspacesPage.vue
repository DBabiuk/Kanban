<template>
  <div class="min-h-screen bg-gray-50 dark:bg-gray-950">
    <!-- Header -->
    <div class="border-b border-gray-200 dark:border-gray-800 bg-white dark:bg-gray-900">
      <div class="max-w-5xl mx-auto px-6 py-4 flex items-center justify-between">
        <span class="text-xl font-bold text-primary-600">TaskFlow</span>
        <div class="flex items-center gap-3">
          <button class="btn-ghost text-sm" @click="authStore.logout()">Sign out</button>
        </div>
      </div>
    </div>

    <div class="max-w-5xl mx-auto px-6 py-10">
      <!-- Title row -->
      <div class="flex items-center justify-between mb-8">
        <div>
          <h1 class="text-2xl font-bold">My Workspaces</h1>
          <p class="text-sm text-gray-500 mt-1">
            Welcome back, {{ authStore.user?.full_name }}
          </p>
        </div>
        <button class="btn-primary" @click="showCreateModal = true">
          + New workspace
        </button>
      </div>

      <!-- Loading -->
      <div v-if="workspaceStore.loading" class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
        <div
          v-for="i in 3"
          :key="i"
          class="card p-5 h-28 animate-pulse bg-gray-100 dark:bg-gray-800"
        />
      </div>

      <!-- Empty state -->
      <div
        v-else-if="workspaceStore.workspaces.length === 0"
        class="text-center py-20"
      >
        <div class="text-5xl mb-4">📋</div>
        <h2 class="text-lg font-semibold mb-2">No workspaces yet</h2>
        <p class="text-gray-500 text-sm mb-6">Create your first workspace to get started</p>
        <button class="btn-primary" @click="showCreateModal = true">
          Create workspace
        </button>
      </div>

      <!-- Workspace grid -->
      <div v-else class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
        <RouterLink
          v-for="ws in workspaceStore.sortedWorkspaces"
          :key="ws.id"
          :to="`/workspaces/${ws.id}`"
          class="card p-5 hover:shadow-md hover:border-primary-300 dark:hover:border-primary-700 transition-all cursor-pointer group"
        >
          <!-- Workspace avatar -->
          <div class="flex items-start justify-between mb-3">
            <div
              class="w-10 h-10 rounded-lg flex items-center justify-center text-white font-bold text-lg"
              :style="{ backgroundColor: wsColor(ws.name) }"
            >
              {{ ws.name.charAt(0).toUpperCase() }}
            </div>
            <span
              class="text-xs font-medium px-2 py-0.5 rounded-full"
              :class="roleClass(ws.my_role)"
            >
              {{ ws.my_role }}
            </span>
          </div>

          <h3 class="font-semibold text-gray-900 dark:text-gray-100 group-hover:text-primary-600 transition-colors">
            {{ ws.name }}
          </h3>
          <p class="text-xs text-gray-400 mt-1 font-mono">{{ ws.slug }}</p>
        </RouterLink>
      </div>
    </div>

    <CreateWorkspaceModal
      :show="showCreateModal"
      @close="showCreateModal = false"
      @created="(ws) => $router.push(`/workspaces/${ws.id}`)"
    />
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useWorkspaceStore } from '@/stores/workspace'
import { useAuthStore } from '@/stores/auth'
import CreateWorkspaceModal from '@/components/CreateWorkspaceModal.vue'

const workspaceStore = useWorkspaceStore()
const authStore = useAuthStore()
const showCreateModal = ref(false)

onMounted(() => workspaceStore.fetchWorkspaces())

function wsColor(name) {
  const colors = ['#3b82f6','#8b5cf6','#ec4899','#f59e0b','#10b981','#06b6d4','#ef4444']
  const idx = name.charCodeAt(0) % colors.length
  return colors[idx]
}

function roleClass(role) {
  return {
    owner: 'bg-purple-100 text-purple-700 dark:bg-purple-900/30 dark:text-purple-300',
    member: 'bg-blue-100 text-blue-700 dark:bg-blue-900/30 dark:text-blue-300',
    viewer: 'bg-gray-100 text-gray-600 dark:bg-gray-700 dark:text-gray-300',
  }[role]
}
</script>
