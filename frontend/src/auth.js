// Who is logged in. The login cookie is HttpOnly, so JavaScript cannot read it.
// Instead we ask the backend: GET /api/v1/auth/me returns the user and role (or 401).
import { ref } from 'vue'
import { api } from './api.js'

// null = not logged in. Otherwise { id, full_name, email, role, created_at }.
export const currentUser = ref(null)

// We only need to ask the backend once when the app opens.
let checked = false

export async function loadCurrentUser() {
  const result = await api('GET', '/auth/me')
  if (result.ok) {
    currentUser.value = result.data
  } else {
    currentUser.value = null
  }
  checked = true
}

export async function loadCurrentUserOnce() {
  if (!checked) {
    await loadCurrentUser()
  }
}

export function isAdmin() {
  return currentUser.value !== null && currentUser.value.role === 'admin'
}

export async function logout() {
  // The backend deletes the cookie; we forget the user here.
  await api('POST', '/auth/logout')
  currentUser.value = null
}
