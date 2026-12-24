<script setup lang="ts">
import type { Club, EventPage } from '~/types/api'

definePageMeta({ key: route => route.path })
const route = useRoute()
const site = useRuntimeConfig().public.siteUrl
const slug = encodeURIComponent(String(route.params.slug))
const { data: club, error } = await useFetch<Club>(`/api/clubs/slug/${slug}`)
if (!club.value) {
  const missing = error.value?.status === 404
  throw createError({ status: missing ? 404 : 502, message: missing ? 'Клуб не найден' : 'Ошибка загрузки клуба', fatal: true })
}

const page = computed(() => Math.max(1, Number(route.query.page) || 1))
const { data: events, error: eventsError } = await useFetch<EventPage>('/api/events', {
  query: { club_id: club.value.id, page, size: 12 },
})
if (eventsError.value) throw createError({ status: 502, message: 'Не удалось загрузить афишу', fatal: true })

useSeoMeta({
  title: club.value.name,
  description: club.value.description,
  ogTitle: club.value.name,
  ogDescription: club.value.description,
  ogUrl: `${site}/clubs/${slug}`,
  ogImage: `${site}/og-default.png`,
})
</script>

<template>
  <section v-if="club">
    <NuxtLink class="back" to="/">← Вся афиша</NuxtLink>
    <h1>{{ club.name }}</h1>
    <p>{{ club.description }}</p>
    <div v-if="events?.items.length" class="grid">
      <EventCard v-for="event in events.items" :key="event.id" :event="event" />
    </div>
    <p v-else class="empty">У клуба пока нет мероприятий</p>
    <nav class="pager" v-if="events && events.total > events.size">
      <NuxtLink v-if="page > 1" :to="{ query: { page: page - 1 } }">← Раньше</NuxtLink>
      <NuxtLink v-if="page * events.size < events.total" :to="{ query: { page: page + 1 } }">Позже →</NuxtLink>
    </nav>
  </section>
</template>
