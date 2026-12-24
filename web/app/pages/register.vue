<script setup lang="ts">
import type { User } from '~/types/api'

useSeoMeta({ title: 'Регистрация', robots: 'noindex' })
const next = localNext(useRoute().query.next)
const user = useUser()
const form = reactive({ full_name: '', email: '', password: '' })
const errors = ref<Record<string, string>>({})
const pending = ref(false)
const created = ref(false)

async function submit() {
  pending.value = true
  errors.value = {}
  try {
    user.value = await $fetch<User>('/bff/register', { method: 'POST', body: form })
    await navigateTo(next)
  }
  catch (e) {
    const { status, data } = e as { status?: number, data?: {
      registered?: boolean, detail?: { loc: string[], type: string }[]
    } }
    if (status === 409) errors.value.email = 'Этот email уже зарегистрирован'
    else if (status === 422 && Array.isArray(data?.detail)) {
      for (const issue of data.detail) {
        const field = issue.loc.at(-1)
        if (field === 'password') errors.value.password = issue.type === 'string_too_long'
          ? 'Пароль — не длиннее 128 символов' : 'Пароль — не короче 15 символов'
        if (field === 'email') errors.value.email = 'Проверьте адрес почты'
        if (field === 'full_name') errors.value.full_name = 'Укажите имя длиной от 2 до 200 символов'
      }
    }
    else {
      created.value = Boolean(data?.registered)
      errors.value.general = apiErrorMessage(e)
    }
  }
  finally {
    pending.value = false
  }
}
</script>

<template>
  <form class="form" novalidate @submit.prevent="submit">
    <h1>Регистрация</h1>
    <template v-if="!created">
      <label class="field">
        <span>Имя</span>
        <input v-model.trim="form.full_name" autocomplete="name" required minlength="2" maxlength="200">
        <small v-if="errors.full_name" class="form__error" role="alert">{{ errors.full_name }}</small>
      </label>
      <label class="field">
        <span>Email</span>
        <input v-model.trim="form.email" type="email" autocomplete="email" required>
        <small v-if="errors.email" class="form__error" role="alert">{{ errors.email }}</small>
      </label>
      <label class="field">
        <span>Пароль</span>
        <input v-model="form.password" type="password" autocomplete="new-password" minlength="15" maxlength="128" required>
        <small v-if="errors.password" class="form__error" role="alert">{{ errors.password }}</small>
        <small v-else class="form__hint">Не менее 15 символов</small>
      </label>
      <button class="button" :disabled="pending">{{ pending ? 'Создаём аккаунт…' : 'Зарегистрироваться' }}</button>
    </template>
    <p v-if="errors.general" class="form__error" role="alert">{{ errors.general }}</p>
    <NuxtLink :to="{ path: '/login', query: { next } }">Войти</NuxtLink>
  </form>
</template>
