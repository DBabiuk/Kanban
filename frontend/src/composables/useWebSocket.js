import { ref } from 'vue'
import { useAuthStore } from '@/stores/auth'

/**
 * Manages a WebSocket connection to a single board channel.
 *
 * Does NOT register Vue lifecycle hooks — call `disconnect()` manually
 * in the component's `onUnmounted` (or wherever cleanup is needed).
 *
 * @param {string} boardId  - UUID of the board to subscribe to
 * @param {Function} onEvent - Callback invoked with every parsed event object
 * @returns {{ connected: Ref<boolean>, disconnect: Function }}
 */
export function useWebSocket(boardId, onEvent) {
  const authStore = useAuthStore()
  const connected = ref(false)

  let ws = null
  let pingTimer = null
  let reconnectTimer = null
  let active = true          // set to false on intentional disconnect
  let retryDelay = 2000      // back-off starts at 2 s, capped at 30 s

  function connect() {
    if (!active) return

    const token = authStore.accessToken
    if (!token) return

    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:'
    const host = import.meta.env.VITE_API_WS_HOST || window.location.host
    const url = `${protocol}//${host}/api/v1/ws/boards/${boardId}?token=${token}`

    ws = new WebSocket(url)

    ws.onopen = () => {
      connected.value = true
      retryDelay = 2000       // reset back-off on successful connect

      // Keepalive ping every 25 s (server-side timeout is typically 30 s)
      pingTimer = setInterval(() => {
        if (ws?.readyState === WebSocket.OPEN) ws.send('ping')
      }, 25_000)
    }

    ws.onmessage = ({ data }) => {
      if (data === 'pong') return
      try {
        const event = JSON.parse(data)
        onEvent(event)
      } catch {
        // Malformed frame — ignore
      }
    }

    ws.onclose = ({ code }) => {
      connected.value = false
      clearInterval(pingTimer)

      // 4001 / 4003 / 4004 are permanent auth/access errors — do not retry
      const permanent = [4001, 4003, 4004].includes(code)
      if (active && !permanent) {
        reconnectTimer = setTimeout(() => {
          retryDelay = Math.min(retryDelay * 1.5, 30_000)
          connect()
        }, retryDelay)
      }
    }

    ws.onerror = () => ws.close()
  }

  function disconnect() {
    active = false
    clearInterval(pingTimer)
    clearTimeout(reconnectTimer)
    ws?.close()
  }

  connect()

  return { connected, disconnect }
}
