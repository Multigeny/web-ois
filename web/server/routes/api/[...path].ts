export default defineEventHandler((event) => {
  const { apiInternalUrl } = useRuntimeConfig(event)
  const target = apiInternalUrl + event.path
  if (!event.path.startsWith('/api/live/')) return proxyRequest(event, target)

  // При закрытии вкладки завершаем и соединение Nuxt с FastAPI.
  const controller = new AbortController()
  event.node.res.once('close', () => controller.abort())
  return proxyRequest(event, target, { fetchOptions: { signal: controller.signal } })
    .catch((error) => {
      if (!controller.signal.aborted) throw error
    })
})
