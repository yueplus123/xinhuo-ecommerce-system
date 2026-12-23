import api from './client'

export const listPaymentTutorials = (params?: Recordable) =>
  api.get('/payment-tutorials/', params ? { params } : undefined)

export const reorderPaymentTutorials = (order: number[]) =>
  api.post('/payment-tutorials/reorder/', { order })
