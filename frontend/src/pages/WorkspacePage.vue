<template>
  <AppLayout>
    <!-- Sidebar -->
    <template #sidebar>
      <div class="mb-6">
        <p class="text-xs font-semibold text-gray-400 uppercase tracking-wider px-2 mb-2">
          Workspaces
        </p>
        <RouterLink
          v-for="ws in workspaceStore.sortedWorkspaces"
          :key="ws.id"
          :to="`/workspaces/${ws.id}`"
          class="flex items-center gap-3 px-2 py-2 rounded-lg text-sm transition-colors"
          :class="ws.id === workspaceId
            ? 'bg-primary-50 text-primary-700 dark:bg-primary-900/20 dark:text-primary-300'
            : 'text-gray-600 hover:bg-gray-100 dark:text-gray-400 dark:hover:bg-gray-800'"
        >
          <span
            class="w-6 h-6 rounded flex items-center justify-center text-white text-xs font-bold shrink-0"
            :style="{ backgroundColor: wsColor(ws.name) }"
          >
            {{ ws.name.charAt(0).toUpperCase() }}
          </span>
          <span class="truncate">{{ ws.name }}</span>
        </RouterLink>
      </div>
    </template>

    <!-- Sidebar footer -->
    <template #sidebar-footer>
      <div class="flex items-center gap-3">
        <div class="w-8 h-8 rounded-full bg-primary-600 flex items-center justify-center text-white text-sm font-medium shrink-0">
          {{ authStore.user?.full_name?.charAt(0)?.toUpperCase() }}
        </div>
        <div class="flex-1 min-w-0">
          <p class="text-sm font-medium truncate">{{ authStore.user?.full_name }}</p>
          <p class="text-xs text-gray-400 truncate">{{ authStore.user?.email }}</p>
        </div>
        <button class="btn-ghost p-1 text-gray-400" title="Sign out" @click="authStore.logout()">
          ↩
        </button>
      </div>
    </template>

    <!-- Topbar -->
    <template #topbar>
      <div class="flex items-center gap-2 text-sm text-gray-500">
        <RouterLink to="/workspaces" class="hover:text-gray-900 dark:hover:text-gray-100">
          Workspaces
        </RouterLink>
        <span>/</span>
        <span class="text-gray-900 dark:text-gray-100 font-medium">
          {{ workspace?.name }}
        </span>
      </div>

      <div class="ml-auto flex items-center gap-2">
        <!-- Tab switcher -->
        <div class="flex bg-gray-100 dark:bg-gray-800 rounded-lg p-1">
          <button
            v-for="tab in tabs"
            :key="tab.id"
            class="px-3 py-1.5 rounded-md text-sm font-medium transition-colors"
            :class="activeTab === tab.id
              ? 'bg-white dark:bg-gray-700 text-gray-900 dark:text-gray-100 shadow-sm'
              : 'text-gray-500 hover:text-gray-700 dark:hover:text-gray-300'"
            @click="activeTab = tab.id"
          >
            {{ tab.label }}
          </button>
        </div>
      </div>
    </template>

    <!-- Content -->
    <div v-if="loading" class="p-8 flex items-center justify-center">
      <div class="w-8 h-8 border-2 border-primary-600 border-t-transparent rounded-full animate-spin" />
    </div>

    <div v-else-if="workspace">
      <!-- Boards tab -->
      <div v-if="activeTab === 'boards'" class="p-8">
        <div class="flex items-center justify-between mb-6">
          <h2 class="text-lg font-semibold">Boards</h2>
          <button
            v-if="isOwner || workspace.my_role === 'member'"
            class="btn-primary text-sm"
            @click="showCreateBoard = true"
          >
            + New board
          </button>
        </div>

        <!-- Board grid -->
        <div v-if="boardStore.loading" class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
          <div v-for="i in 3" :key="i" class="h-24 rounded-xl bg-gray-100 dark:bg-gray-800 animate-pulse" />
        </div>

        <div v-else-if="boardStore.boards.length === 0" class="text-center py-16 text-gray-400">
          <p class="text-4xl mb-3">📋</p>
          <p class="font-medium text-gray-500 mb-1">No boards yet</p>
          <p class="text-sm">Create your first board to start organizing work</p>
        </div>

        <div v-else class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
          <RouterLink
            v-for="b in boardStore.boards"
            :key="b.id"
            :to="`/boards/${b.id}`"
            class="card p-5 hover:shadow-md hover:border-primary-300 dark:hover:border-primary-700 transition-all cursor-pointer group"
          >
            <div class="flex items-start justify-between mb-3">
              <div class="w-8 h-8 rounded-lg bg-primary-100 dark:bg-primary-900/30 flex items-center justify-center text-primary-600 text-lg">
                📋
              </div>
            </div>
            <h3 class="font-semibold text-gray-900 dark:text-gray-100 group-hover:text-primary-600 transition-colors mb-1">
              {{ b.title }}
            </h3>
            <p v-if="b.description" class="text-xs text-gray-400 line-clamp-2">{{ b.description }}</p>
          </RouterLink>
        </div>

        <CreateBoardModal
          :show="showCreateBoard"
          :workspace-id="workspaceId"
          @close="showCreateBoard = false"
          @created="(b) => $router.push(`/boards/${b.id}`)"
        />
      </div>

      <!-- Members tab -->
      <div v-if="activeTab === 'members'" class="p-8 max-w-3xl">
        <div class="flex items-center justify-between mb-6">
          <h2 class="text-lg font-semibold">Members ({{ workspace.members.length }})</h2>
          <button
            v-if="isOwner"
            class="btn-primary text-sm"
            @click="showInviteForm = !showInviteForm"
          >
            + Invite member
          </button>
        </div>

        <!-- Invite form -->
        <div v-if="showInviteForm && isOwner" class="card p-4 mb-6">
          <form class="flex gap-3" @submit.prevent="handleInvite">
            <input
              v-model="inviteEmail"
              type="email"
              placeholder="colleague@example.com"
              class="input flex-1"
              :disabled="inviteLoading"
            />
            <select v-model="inviteRole" class="input w-32">
              <option value="member">Member</option>
              <option value="viewer">Viewer</option>
            </select>
            <button type="submit" class="btn-primary shrink-0" :disabled="inviteLoading">
              Invite
            </button>
          </form>
          <p v-if="inviteError" class="mt-2 text-sm text-red-500">{{ inviteError }}</p>
        </div>

        <!-- Members list -->
        <div class="card divide-y divide-gray-100 dark:divide-gray-700">
          <div
            v-for="m in workspace.members"
            :key="m.user.id"
            class="flex items-center gap-4 px-4 py-3"
          >
            <!-- Avatar -->
            <div class="w-9 h-9 rounded-full bg-primary-600 flex items-center justify-center text-white text-sm font-medium shrink-0">
              {{ m.user.full_name.charAt(0).toUpperCase() }}
            </div>

            <div class="flex-1 min-w-0">
              <p class="text-sm font-medium truncate">{{ m.user.full_name }}</p>
              <p class="text-xs text-gray-400 truncate">{{ m.user.email }}</p>
            </div>

            <!-- Role badge / selector -->
            <span
              v-if="!isOwner || m.role === 'owner'"
              class="text-xs font-medium px-2 py-0.5 rounded-full"
              :class="roleClass(m.role)"
            >
              {{ m.role }}
            </span>
            <select
              v-else
              :value="m.role"
              class="text-xs border border-gray-200 dark:border-gray-600 rounded px-2 py-1 bg-transparent"
              @change="handleRoleChange(m.user.id, $event.target.value)"
            >
              <option value="member">member</option>
              <option value="viewer">viewer</option>
            </select>

            <!-- Remove -->
            <button
              v-if="isOwner && m.role !== 'owner'"
              class="text-gray-400 hover:text-red-500 transition-colors text-sm px-2"
              @click="handleRemove(m.user.id)"
            >
              ✕
            </button>
          </div>
        </div>
      </div>

      <!-- Settings tab -->
      <div v-if="activeTab === 'settings'" class="p-8 max-w-xl">
        <div class="card p-6 mb-6">
          <h3 class="font-semibold mb-4">Rename workspace</h3>
          <form class="flex gap-3" @submit.prevent="handleRename">
            <input v-model="editName" type="text" class="input flex-1" maxlength="100" />
            <button type="submit" class="btn-primary shrink-0" :disabled="renameLoading">
              Save
            </button>
          </form>
        </div>

        <div v-if="isOwner" class="card p-6 border-red-200 dark:border-red-800">
          <h3 class="font-semibold text-red-600 mb-2">Danger zone</h3>
          <p class="text-sm text-gray-500 mb-4">
            Deleting a workspace removes all boards, columns and cards permanently.
          </p>
          <button class="btn-danger text-sm" @click="handleDelete">
            Delete workspace
          </button>
        </div>
      </div>
    </div>
  </AppLayout>
</template>

<script setup>
import { ref, computed, onMounted, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import AppLayout from '@/layouts/AppLayout.vue'
import CreateBoardModal from '@/components/CreateBoardModal.vue'
import { useWorkspaceStore } from '@/stores/workspace'
import { useBoardStore } from '@/stores/board'
import { useAuthStore } from '@/stores/auth'
import { useUiStore } from '@/stores/ui'

const route = useRoute()
const router = useRouter()
const workspaceStore = useWorkspaceStore()
const boardStore = useBoardStore()
const authStore = useAuthStore()
const uiStore = useUiStore()
const showCreateBoard = ref(false)

const workspaceId = computed(() => route.params.workspaceId)
const workspace = computed(() => workspaceStore.activeWorkspace)
const loading = ref(false)
const activeTab = ref('boards')

const tabs = [
  { id: 'boards', label: 'Boards' },
  { id: 'members', label: 'Members' },
  { id: 'settings', label: 'Settings' },
]

const isOwner = computed(() => workspace.value?.my_role === 'owner')

// Invite form
const showInviteForm = ref(false)
const inviteEmail = ref('')
const inviteRole = ref('member')
const inviteLoading = ref(false)
const inviteError = ref('')

// Rename
const editName = ref('')
const renameLoading = ref(false)

watch(workspace, (ws) => {
  if (ws) editName.value = ws.name
}, { immediate: true })

async function loadWorkspace(id) {
  loading.value = true
  try {
    await Promise.all([
      workspaceStore.fetchWorkspace(id),
      boardStore.fetchBoards(id),
    ])
  } catch {
    router.push('/workspaces')
  } finally {
    loading.value = false
  }
}

// Vue Router reuses this component when navigating between workspaces,
// so onMounted alone is not enough — watch the param too.
watch(workspaceId, (id) => { if (id) loadWorkspace(id) })

onMounted(async () => {
  await workspaceStore.fetchWorkspaces()
  if (workspaceId.value) loadWorkspace(workspaceId.value)
})

async function handleInvite() {
  inviteError.value = ''
  if (!inviteEmail.value) return
  inviteLoading.value = true
  try {
    await workspaceStore.inviteMember(workspaceId.value, inviteEmail.value, inviteRole.value)
    uiStore.addToast(`Invited ${inviteEmail.value}`, 'success')
    inviteEmail.value = ''
    showInviteForm.value = false
  } catch (err) {
    inviteError.value = err.response?.data?.detail || 'Failed to invite'
  } finally {
    inviteLoading.value = false
  }
}

async function handleRoleChange(userId, role) {
  try {
    await workspaceStore.updateMemberRole(workspaceId.value, userId, role)
    uiStore.addToast('Role updated', 'success')
  } catch (err) {
    uiStore.addToast(err.response?.data?.detail || 'Failed to update role', 'error')
  }
}

async function handleRemove(userId) {
  try {
    await workspaceStore.removeMember(workspaceId.value, userId)
    uiStore.addToast('Member removed', 'success')
  } catch (err) {
    uiStore.addToast(err.response?.data?.detail || 'Failed to remove member', 'error')
  }
}

async function handleRename() {
  if (!editName.value.trim()) return
  renameLoading.value = true
  try {
    await workspaceStore.updateWorkspace(workspaceId.value, editName.value.trim())
    uiStore.addToast('Workspace renamed', 'success')
  } catch (err) {
    uiStore.addToast(err.response?.data?.detail || 'Failed to rename', 'error')
  } finally {
    renameLoading.value = false
  }
}

async function handleDelete() {
  if (!confirm(`Delete "${workspace.value?.name}"? This cannot be undone.`)) return
  try {
    await workspaceStore.deleteWorkspace(workspaceId.value)
    uiStore.addToast('Workspace deleted', 'success')
    router.push('/workspaces')
  } catch (err) {
    uiStore.addToast(err.response?.data?.detail || 'Failed to delete', 'error')
  }
}

function wsColor(name) {
  const colors = ['#3b82f6','#8b5cf6','#ec4899','#f59e0b','#10b981','#06b6d4','#ef4444']
  return colors[name.charCodeAt(0) % colors.length]
}

function roleClass(role) {
  return {
    owner: 'bg-purple-100 text-purple-700 dark:bg-purple-900/30 dark:text-purple-300',
    member: 'bg-blue-100 text-blue-700 dark:bg-blue-900/30 dark:text-blue-300',
    viewer: 'bg-gray-100 text-gray-600 dark:bg-gray-700 dark:text-gray-300',
  }[role]
}
</script>
