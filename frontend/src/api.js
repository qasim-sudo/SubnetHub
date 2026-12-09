// Every call to the backend goes through this one function.
// The URLs are relative (/api/v1/...), so they work with the Vite proxy
// during development and with Nginx on the VMs. The login cookie is
// HttpOnly: the browser sends it by itself and JavaScript never sees it.

export async function api(method, path, body) {
  const options = { method: method, headers: {} }
  if (body !== undefined) {
    options.headers['Content-Type'] = 'application/json'
    options.body = JSON.stringify(body)
  }

  let response
  try {
    response = await fetch('/api/v1' + path, options)
  } catch (error) {
    return { ok: false, status: 0, message: 'Cannot reach the server' }
  }

  // Our backend always answers with JSON in one format.
  let json = null
  try {
    json = await response.json()
  } catch (error) {
    json = null
  }

  if (response.ok && json !== null && json.success) {
    return { ok: true, status: response.status, data: json.data, message: json.message }
  }

  let message = 'Something went wrong (' + response.status + ')'
  if (json !== null && json.error) {
    message = json.error.message
    // For 400 errors the backend lists which fields are wrong.
    if (json.error.details) {
      message = message + ': ' + json.error.details.join('; ')
    }
  }
  return { ok: false, status: response.status, message: message }
}
