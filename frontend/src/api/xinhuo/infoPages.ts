import api from './client'

export const listFanboxStatsPages = () => api.get('/fanbox-stats-pages/')
export const listPictCartPages = () => api.get('/pict-cart-pages/')
export const listSharedAppleIdPages = () => api.get('/shared-apple-id-pages/')

export interface ToolboxSite { id: number; category: string; name: string; url: string; note: string }
export interface ToolboxFormat { id: number; category: string; name: string; format: string; example: string; note: string }
export interface ToolboxChannel { id: number; name: string; url: string; account: string; password: string; note: string }
export const getToolbox = () =>
  api.get<{ sites: ToolboxSite[]; formats: ToolboxFormat[]; channels: ToolboxChannel[]; cards: ToolboxChannel[] }>(
    '/toolbox/'
  )

// 渠道货源（薪火工具箱 → 货源）：每天 07:00 抓取各家发卡网
export interface SupplyShop {
  id: number
  name: string
  domain: string
  url: string
  pays: string[]
  last_ok_at: string | null
  last_error: string
  product_count: number
}
export interface SupplyRow {
  id: number
  shop: number
  name: string
  price: number | null
  stock: 'in' | 'low' | 'out'
  qty: number | null
  url: string
  pays: string[]
  can_pay: boolean
  change: '' | 'new' | 'restock' | 'dn' | 'up'
  prev_price: number | null
}
export interface SupplyResp {
  shops: SupplyShop[]
  total: number
  count: number
  rows: SupplyRow[]
  truncated: boolean
  updated_at: string | null
}
export const getSupply = (params: Record<string, string>) => api.get<SupplyResp>('/suppliers/products/', { params })
export const refreshSupplyShop = (id: number) => api.post<{ started: boolean }>(`/suppliers/shops/${id}/refresh/`)
export const getSupplyShop = (id: number) =>
  api.get<{ running: boolean; shop: SupplyShop & { last_run_at: string | null } }>(`/suppliers/shops/${id}/refresh/`)
