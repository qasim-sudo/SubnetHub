// Dark / light theme. The choice is saved in the browser (only the theme, never the login).
const STORAGE_KEY = 'subnethub-theme'

export function getTheme() {
  const saved = localStorage.getItem(STORAGE_KEY)
  if (saved === 'light') {
    return 'light'
  }
  return 'dark'
}

export function setTheme(theme) {
  // The CSS reads this attribute: <html data-theme="dark"> or "light".
  document.documentElement.dataset.theme = theme
  localStorage.setItem(STORAGE_KEY, theme)
}

export function loadSavedTheme() {
  setTheme(getTheme())
}
