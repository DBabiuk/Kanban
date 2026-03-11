import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { workspacesApi } from '@/api/workspaces'

export const useWorkspaceStore = defineStore('workspace', () => {
  const workspaces = ref([])
  const activeWorkspace = ref(null)
  const loading = ref(false)

  const sortedWorkspaces = computed(() =>
    [...workspaces.value].sort(
      (a, b) => new Date(b.created_at) - new Date(a.created_at)
    )
  )

  async function fetchWorkspaces() {
    loading.value = true
    try {
      const { data } = await workspacesApi.list()
      workspaces.value = data
    } finally {
      loading.value = false
    }
  }

  async function fetchWorkspace(id) {
    const { data } = await workspacesApi.get(id)
    activeWorkspace.value = data
    // Update in list too
    const idx = workspaces.value.findIndex((w) => w.id === id)
    if (idx !== -1) workspaces.value[idx] = data
    return data
  }

  async function createWorkspace(name) {
    const { data } = await workspacesApi.create({ name })
    workspaces.value.unshift(data)
    return data
  }

  async function updateWorkspace(id, name) {
    const { data } = await workspacesApi.update(id, { name })
    const idx = workspaces.value.findIndex((w) => w.id === id)
    if (idx !== -1) workspaces.value[idx] = { ...workspaces.value[idx], ...data }
    if (activeWorkspace.value?.id === id) activeWorkspace.value = data
    return data
  }

  async function deleteWorkspace(id) {
    await workspacesApi.remove(id)
    workspaces.value = workspaces.value.filter((w) => w.id !== id)
    if (activeWorkspace.value?.id === id) activeWorkspace.value = null
  }

  async function inviteMember(workspaceId, email, role = 'member') {
    const { data } = await workspacesApi.inviteMember(workspaceId, { email, role })
    if (activeWorkspace.value?.id === workspaceId) {
      activeWorkspace.value.members.push(data)
    }
    return data
  }

  async function removeMember(workspaceId, userId) {
    await workspacesApi.removeMember(workspaceId, userId)
    if (activeWorkspace.value?.id === workspaceId) {
      activeWorkspace.value.members = activeWorkspace.value.members.filter(
        (m) => m.user.id !== userId
      )
    }
  }

  async function updateMemberRole(workspaceId, userId, role) {
    const { data } = await workspacesApi.updateMemberRole(workspaceId, userId, { role })
    if (activeWorkspace.value?.id === workspaceId) {
      const member = activeWorkspace.value.members.find((m) => m.user.id === userId)
      if (member) member.role = data.role
    }
    return data
  }

  function clear() {
    workspaces.value = []
    activeWorkspace.value = null
  }

  return {
    workspaces,
    sortedWorkspaces,
    activeWorkspace,
    loading,
    fetchWorkspaces,
    fetchWorkspace,
    createWorkspace,
    updateWorkspace,
    deleteWorkspace,
    inviteMember,
    removeMember,
    updateMemberRole,
    clear,
  }
})
