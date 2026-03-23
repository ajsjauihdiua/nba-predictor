import axios from 'axios'

const api = axios.create({
  baseURL: '/api',
  headers: { 'Content-Type': 'application/json' },
})

export const teamsApi = {
  getAll: () => api.get('/teams').then(r => r.data),
  getStandings: (conf = 'all') => api.get(`/teams/standings/${conf}`).then(r => r.data),
  getOne: (abbr) => api.get(`/teams/${abbr}`).then(r => r.data),
}

export const predictionsApi = {
  predict: (payload) => api.post('/predictions', payload).then(r => r.data),
  sample: () => api.get('/predictions/sample').then(r => r.data),
}

export const modelApi = {
  getMetadata: () => api.get('/model/metadata').then(r => r.data),
  getHealth: () => api.get('/model/health').then(r => r.data),
}

export const scheduleApi = {
  getToday: () => api.get('/schedule/today').then(r => r.data),
}

export const accuracyApi = {
  getStats: () => api.get('/accuracy').then(r => r.data),
}
