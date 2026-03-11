import { defineStore } from 'pinia'
import { ref } from 'vue'
import { boardsApi } from '@/api/boards'

export const useBoardStore = defineStore('board', () => {
  const boards = ref([])
  const loading = ref(false)

  async function fetchBoards(workspaceId) {
    loading.value = true
    try {
      const { data } = await boardsApi.list(workspaceId)
      boards.value = data
    } finally {
      loading.value = false
    }
  }

  async function createBoard(workspaceId, title, description = null) {
    const { data } = await boardsApi.create(workspaceId, { title, description })
    boards.value.unshift(data)
    return data
  }

  async function updateBoard(boardId, updates) {
    const { data } = await boardsApi.update(boardId, updates)
    const idx = boards.value.findIndex((b) => b.id === boardId)
    if (idx !== -1) boards.value[idx] = { ...boards.value[idx], ...data }
    return data
  }

  async function deleteBoard(boardId) {
    await boardsApi.remove(boardId)
    boards.value = boards.value.filter((b) => b.id !== boardId)
  }

  function clear() {
    boards.value = []
  }

  return { boards, loading, fetchBoards, createBoard, updateBoard, deleteBoard, clear }
})
