import api from './axios'

export const boardsApi = {
  list: (workspaceId) => api.get(`/workspaces/${workspaceId}/boards`),
  create: (workspaceId, data) => api.post(`/workspaces/${workspaceId}/boards`, data),
  get: (boardId) => api.get(`/boards/${boardId}`),
  update: (boardId, data) => api.patch(`/boards/${boardId}`, data),
  remove: (boardId) => api.delete(`/boards/${boardId}`),
}

export const columnsApi = {
  create: (boardId, data) => api.post(`/boards/${boardId}/columns`, data),
  reorder: (boardId, data) => api.patch(`/boards/${boardId}/columns/reorder`, data),
  update: (columnId, data) => api.patch(`/columns/${columnId}`, data),
  remove: (columnId) => api.delete(`/columns/${columnId}`),
  reorderCards: (boardId, data) => api.patch(`/boards/${boardId}/cards/reorder`, data),
}
