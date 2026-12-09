// Small helpers for showing values on the pages.

// "2026-12-09T20:32:22+05:00" -> "12/9/2026, 8:32:22 PM" (in the user's own format)
export function formatDate(text) {
  if (!text) {
    return ''
  }
  return new Date(text).toLocaleString()
}
