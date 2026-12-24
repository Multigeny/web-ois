<script setup lang="ts">
const props = defineProps<{ eventId: number }>()
const count = ref<number | null>(null)
const enabled = useStreamsEnabled()

if (import.meta.client) {
  watch([enabled, () => props.eventId], ([active, id], _, onCleanup) => {
    count.value = null
    if (!active) return
    const stream = new EventSource(`/api/live/events/${id}/viewers`)
    stream.addEventListener('viewers', (message) => {
      count.value = JSON.parse(message.data).count
    })
    stream.onerror = () => { count.value = null }
    onCleanup(() => stream.close())
  }, { immediate: true })
}
</script>

<template>
  <p class="viewers">Сейчас смотрят: {{ count ?? '…' }}</p>
</template>
