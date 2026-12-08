import api from './client'

export const listFanboxStatsPages = () => api.get('/fanbox-stats-pages/')
export const listPictCartPages = () => api.get('/pict-cart-pages/')
export const listSharedAppleIdPages = () => api.get('/shared-apple-id-pages/')
export const listPlatformAccounts = () => api.get('/platform-accounts/')

export interface ToolboxSite { id: number; category: string; name: string; url: string; note: string }
export interface ToolboxFormat { id: number; category: string; name: string; format: string; example: string; note: string }
export interface ToolboxChannel { id: number; name: string; url: string; account: string; password: string; note: string }
export const getToolbox = () =>
  api.get<{ sites: ToolboxSite[]; formats: ToolboxFormat[]; channels: ToolboxChannel[] }>('/toolbox/')
