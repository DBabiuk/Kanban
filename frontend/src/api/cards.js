import api from './axios'

export const cardsApi = {
  create: (columnId, data) => api.post(`/columns/${columnId}/cards`, data),
  get: (cardId) => api.get(`/cards/${cardId}`),
  update: (cardId, data) => api.patch(`/cards/${cardId}`, data),
  remove: (cardId) => api.delete(`/cards/${cardId}`),

  attachLabel: (cardId, labelId) => api.post(`/cards/${cardId}/labels/${labelId}`),
  detachLabel: (cardId, labelId) => api.delete(`/cards/${cardId}/labels/${labelId}`),

  assignUser: (cardId, userId) => api.post(`/cards/${cardId}/assignees/${userId}`),
  unassignUser: (cardId, userId) => api.delete(`/cards/${cardId}/assignees/${userId}`),
}

export const labelsApi = {
  list: (boardId) => api.get(`/boards/${boardId}/labels`),
  create: (boardId, data) => api.post(`/boards/${boardId}/labels`, data),
  remove: (labelId) => api.delete(`/labels/${labelId}`),
}
