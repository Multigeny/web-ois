import type { User } from '~/types/api'

export function canManage(user: User | null, clubId: number) {
  return user?.role === 'admin'
    || (user?.role === 'organizer' && user.clubs.some(club => club.id === clubId))
}

export function localNext(next: unknown) {
  const path = String(next ?? '/')
  return path.startsWith('/') && !path.startsWith('//') && !path.startsWith('/\\') ? path : '/'
}
