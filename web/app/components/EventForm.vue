<script setup lang="ts">
import type { Club, EventItem, Room } from '~/types/api'

const { event } = defineProps<{ event?: EventItem }>()
const formatDay = new Intl.DateTimeFormat('en-CA', { timeZone: 'Asia/Tomsk' })
const formatClock = new Intl.DateTimeFormat('en-GB', {
  timeZone: 'Asia/Tomsk', hour: '2-digit', minute: '2-digit',
})

const { data: options } = await useFetch<{ clubs: Club[], rooms: Room[] }>('/bff/event-form')

const onlyClub = options.value?.clubs.length === 1 ? options.value.clubs[0]!.id : null

const form = reactive({
  title: event?.title ?? '',
  description: event?.description ?? '',
  club_id: event?.club_id ?? onlyClub,
  room_id: event?.room_id ?? null,
  date: event ? formatDay.format(new Date(event.starts_at)) : '',
  endDate: event ? formatDay.format(new Date(event.ends_at)) : '',
  start: event ? formatClock.format(new Date(event.starts_at)) : '18:00',
  end: event ? formatClock.format(new Date(event.ends_at)) : '20:00',
  capacity: event?.capacity ?? 30,
})
watch(() => form.date, (day, previous) => {
  if (form.endDate === previous) form.endDate = day
})
const room = computed(() => options.value?.rooms.find(r => r.id === form.room_id))

const error = ref('')
const pending = ref(false)

const tomsk = (date: string, time: string) => `${date}T${time}:00+07:00`

async function submit() {
  error.value = ''
  pending.value = true
  try {
    const saved = await $fetch<EventItem>(event ? `/bff/events/${event.id}` : '/bff/events', {
      method: event ? 'PATCH' : 'POST',
      body: {
        title: form.title,
        description: form.description,
        ...(!event && { club_id: form.club_id }),
        room_id: form.room_id,
        starts_at: tomsk(form.date, form.start),
        ends_at: tomsk(form.endDate || form.date, form.end),
        capacity: form.capacity,
      },
    })
    await navigateTo(`/events/${saved.id}`)
  }
  catch (e) {
    error.value = apiErrorMessage(e)
  }
  finally {
    pending.value = false
  }
}
</script>

<template>
  <form class="form form--wide" @submit.prevent="submit">
    <h1>{{ event ? 'Изменить мероприятие' : 'Новое мероприятие' }}</h1>

    <label class="field">
      <span>Название</span>
      <input v-model.trim="form.title" required minlength="3" maxlength="200">
    </label>

    <label class="field">
      <span>Описание</span>
      <textarea v-model.trim="form.description" rows="4" maxlength="5000" />
    </label>

    <div class="form__row">
      <label class="field">
        <span>Клуб</span>
        <select v-model.number="form.club_id" :disabled="!!event" required>
          <option :value="null" disabled>Выберите клуб</option>
          <option v-for="club in options?.clubs" :key="club.id" :value="club.id">{{ club.name }}</option>
        </select>
      </label>
      <label class="field">
        <span>Аудитория</span>
        <select v-model.number="form.room_id" required>
          <option :value="null" disabled>Выберите аудиторию</option>
          <option v-for="r in options?.rooms" :key="r.id" :value="r.id">{{ r.name }} — до {{ r.capacity }} мест</option>
        </select>
      </label>
    </div>

    <div class="form__row">
      <label class="field">
        <span>Дата начала</span>
        <input v-model="form.date" type="date" required>
      </label>
      <label class="field">
        <span>Начало</span>
        <input v-model="form.start" type="time" required>
      </label>
      <label class="field">
        <span>Дата окончания</span>
        <input v-model="form.endDate" type="date" :min="form.date">
      </label>
      <label class="field">
        <span>Конец</span>
        <input v-model="form.end" type="time" required>
      </label>
      <label class="field">
        <span>Мест</span>
        <input v-model.number="form.capacity" type="number" required min="1" :max="room?.capacity ?? 1000">
      </label>
    </div>

    <p class="form__hint">Время — по Томску. Если дата окончания не задана, используется дата начала.</p>
    <p v-if="error" class="form__error" role="alert">{{ error }}</p>
    <button class="button" :disabled="pending">{{ pending ? 'Сохраняем…' : event ? 'Сохранить' : 'Создать' }}</button>
  </form>
</template>
