import api from './client'

export const fetchDataScreen = (year?: number | null) =>
  api.get('/data-screen/', { params: year ? { year } : undefined })
export const listHallBlocks = () => api.get('/hall-blocks/')
