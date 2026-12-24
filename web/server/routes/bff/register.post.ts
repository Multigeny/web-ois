export default defineEventHandler(async (event) => {
  const body = await readBody(event)
  const created = await callApi(event, '/api/auth/register', { method: 'POST', body })
  if (created.status !== 201) {
    setResponseStatus(event, created.status)
    if (created.status === 422) {
      const validation = created.data as { detail: { loc: string[], type: string }[] }
      return { detail: validation.detail.map(({ loc, type }) => ({ loc, type })) }
    }
    return created.data
  }

  const { email, password } = body
  const login = await callApi(event, '/api/auth/login', {
    method: 'POST', body: { email, password },
  }).catch(() => null)
  if (!login || login.status >= 400) {
    setResponseStatus(event, 502)
    return { registered: true, detail: 'Аккаунт создан. Не удалось войти автоматически. Войдите по email и паролю.' }
  }
  setResponseStatus(event, 201)
  return login.data
})
