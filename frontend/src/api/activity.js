import api from './axios'

export const activityApi = {
  list: (boardId, params = {}) =>
    api.get(`/boards/${boardId}/activity`, { params }),
}
