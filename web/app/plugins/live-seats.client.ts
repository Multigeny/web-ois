import type { SeatsUpdate } from '~/types/api'

export default defineNuxtPlugin(() => {
  const live = useLiveSeats()
  const connected = useConnected()
  const enabled = useStreamsEnabled()
  const ready = useSnapshotReady()
  let timer: ReturnType<typeof setTimeout> | undefined
  let source: EventSource | undefined

  function open() {
    if (source && source.readyState !== EventSource.CLOSED) return
    const stream = new EventSource('/api/live/seats')
    source = stream
    stream.onopen = () => { connected.value = stream.readyState === EventSource.OPEN }
    stream.onerror = () => {
      connected.value = false
      if (stream.readyState === EventSource.CLOSED) {
        setTimeout(() => { if (enabled.value && source === stream) open() }, 3000)
      }
    }
    stream.addEventListener('snapshot', (message) => {
      const items: SeatsUpdate[] = JSON.parse(message.data)
      live.value = Object.fromEntries(items.map(item => [item.event_id, item]))
      ready.value = true
    })
    stream.addEventListener('seats', (message) => {
      const item: SeatsUpdate = JSON.parse(message.data)
      live.value[item.event_id] = item
    })
  }

  function close() {
    source?.close()
    source = undefined
    connected.value = false
    enabled.value = false
  }

  function visibilityChanged() {
    clearTimeout(timer)
    if (document.visibilityState === 'hidden') {
      timer = setTimeout(close, 60_000)
    }
    else {
      enabled.value = true
      open()
    }
  }

  onNuxtReady(() => {
    open()
    visibilityChanged()
    document.addEventListener('visibilitychange', visibilityChanged)
    window.addEventListener('pagehide', close)
    window.addEventListener('pageshow', visibilityChanged)
  })
})
