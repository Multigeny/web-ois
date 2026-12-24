import type { MaybeRefOrGetter } from 'vue'
import type { EventItem, SeatsUpdate } from '~/types/api'

export const useLiveSeats = () => useState<Record<number, SeatsUpdate>>('live-seats', () => ({}))
export const useConnected = () => useState('connected', () => false)
export const useStreamsEnabled = () => useState('streams-enabled', () => true)
export const useSnapshotReady = () => useState('snapshot-ready', () => false)

export function useEventStatus(event: MaybeRefOrGetter<EventItem | null | undefined>) {
  const live = useLiveSeats()
  const ready = useSnapshotReady()
  return computed(() => {
    const item = toValue(event)
    if (!item) return ''
    // Событие могло исчезнуть из опубликованных, пока вкладка спала.
    return live.value[item.id]?.status ?? (ready.value && item.status === 'published' ? 'cancelled' : item.status)
  })
}

export function useFreeSeats(event: MaybeRefOrGetter<EventItem>) {
  const live = useLiveSeats()
  const status = useEventStatus(event)
  return computed(() => {
    const item = toValue(event)
    return status.value === 'published' ? live.value[item.id]?.free_seats ?? item.free_seats : 0
  })
}
