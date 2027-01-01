import api from './client'

export const fetchDataScreen = (year?: number | null, month?: number | null) => {
  const params: Record<string, number> = {}
  if (year) params.year = year
  if (month) params.month = month
  return api.get('/data-screen/', { params: Object.keys(params).length ? params : undefined })
}
export const listHallBlocks = () => api.get('/hall-blocks/')
