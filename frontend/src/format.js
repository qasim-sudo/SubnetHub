// Small helpers for showing values on the pages.

// "2026-12-09T20:32:22+05:00" -> "12/9/2026, 8:32:22 PM" (in the user's own format)
export function formatDate(text) {
  if (!text) {
    return ''
  }
  return new Date(text).toLocaleString()
}

// "Muhammad Qasim Zahid" -> "MZ" (first letter of the first and the last word)
export function initials(fullName) {
  const words = fullName.trim().split(' ')
  let result = words[0].charAt(0)
  if (words.length > 1) {
    result = result + words[words.length - 1].charAt(0)
  }
  return result.toUpperCase()
}
