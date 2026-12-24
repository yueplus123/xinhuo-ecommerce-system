import api from './client'

export const listFanboxStatsPages = () => api.get('/fanbox-stats-pages/')
export const listPictCartPages = () => api.get('/pict-cart-pages/')
export const listSharedAppleIdPages = () => api.get('/shared-apple-id-pages/')

export interface ToolboxSite { id: number; category: string; name: string; url: string; note: string }
export interface ToolboxFormat { id: number; category: string; name: string; format: string; example: string; note: string }
export interface ToolboxChannel { id: number; name: string; url: string; account: string; password: string; note: string }
export const getToolbox = () =>
  api.get<{ sites: ToolboxSite[]; formats: ToolboxFormat[]; cards: ToolboxChannel[] }>('/toolbox/')

export interface KaquanGuide {
  id: number
  category: string
  title: string
  account_format: string
  steps: string
  note: string
  sort_order: number
}
export const listKaquanGuides = () => api.get<KaquanGuide[]>('/kaquan-guides/')
