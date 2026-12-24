<script setup lang="ts">
import type { EventItem } from '~/types/api'

definePageMeta({ key: route => route.path })
useSeoMeta({ title: 'Изменить мероприятие', robots: 'noindex' })

const id = String(useRoute().params.id)
const user = useUser().value
const denied = () => createError({ status: 403, message: 'Нет прав на изменение мероприятия', fatal: true })
if (!user || user.role === 'student') throw denied()
if (!/^\d+$/.test(id)) throw createError({ status: 404, fatal: true })
const { data: event, error } = await useFetch<EventItem>(`/api/events/${id}`)
if (!event.value) throw createError({ status: error.value?.status ?? 404, fatal: true })
if (!canManage(user, event.value.club_id)) throw denied()
</script>

<template>
  <EventForm v-if="event" :event="event" />
</template>
