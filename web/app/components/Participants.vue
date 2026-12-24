<script setup lang="ts">
type Participant = { full_name: string, created_at: string }
const props = defineProps<{ eventId: number }>()
const { data: people, error, refresh } = await useFetch<Participant[]>(
  () => `/bff/events/${props.eventId}/participants`, { server: false },
)
const format = new Intl.DateTimeFormat('ru-RU', {
  timeZone: 'Asia/Tomsk', dateStyle: 'short', timeStyle: 'short',
})
defineExpose({ refresh })
</script>

<template>
  <section v-if="people">
    <h2>Участники ({{ people.length }})</h2>
    <ol class="participants">
      <li v-for="(person, i) in people" :key="i">
        {{ person.full_name }}
        <time :datetime="person.created_at">{{ format.format(new Date(person.created_at)) }}</time>
      </li>
    </ol>
  </section>
  <p v-else-if="error" class="form__error">Не удалось загрузить список участников</p>
</template>
