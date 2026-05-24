async function req(method, path, data, isForm) {
  const opts = { method, credentials: 'include' }

  if (data) {
    if (isForm) {
      opts.body = data
    } else {
      opts.headers = { 'Content-Type': 'application/json' }
      opts.body = JSON.stringify(data)
    }
  }

  const res = await fetch(path, opts)
  const json = await res.json().catch(() => ({}))

  if (!res.ok) {
    throw new Error(json.error || json.message || `HTTP ${res.status}`)
  }

  return json
}

export const api = {
  auth: {
    login: (password) => req('POST', '/api/auth/login', { password }),
    logout: () => req('POST', '/api/auth/logout'),
    check: () => req('GET', '/api/auth/check')
  },
  policies: {
    list: () => req('GET', '/api/policies'),
    get: (name) => req('GET', `/api/policies/${encodeURIComponent(name)}`),
    upload: (name, file) => {
      const form = new FormData()
      form.append('policyName', name)
      form.append('file', file)
      return req('POST', '/api/policies/upload', form, true)
    },
    compare: (names) => req('POST', '/api/policies/compare', { policyNames: names }),
    delete: (name) => req('DELETE', `/api/policies/${encodeURIComponent(name)}`)
  },
  titles: {
    list: () => req('GET', '/api/policies/metadata/titles')
  }
}
