import api from '@/api/client'

// 发卡网（渠道货源）：仅超级管理员。每天 07:00 自动抓取，职员端「薪火工具箱 → 货源」查看
export interface SupplierShopRow {
  id: number
  url: string
  note: string
  custom_name: string
  auto_name: string
  enabled: boolean
  sort_order: number
  name: string
  domain: string
  kind: string
  kind_label: string
  pays: string[]
  pay_names: string[]
  last_run_at: string | null
  last_ok_at: string | null
  last_error: string
  fail_streak: number
  product_count: number
  in_stock_count: number
  running: boolean
}

const B = '/manage/suppliers/shops/'
export const listShops = () => api.get<SupplierShopRow[]>(B)
type ShopInput = { url: string; note: string; custom_name?: string; enabled: boolean }
export const createShop = (p: ShopInput) => api.post<SupplierShopRow>(B, p)
export const updateShop = (id: number, p: ShopInput) =>
  api.put<SupplierShopRow>(`${B}${id}/`, p)
export const deleteShop = (id: number) => api.delete(`${B}${id}/`)
export const crawlShop = (id: number) => api.post<{ started: boolean }>(`${B}${id}/crawl/`)
export const crawlAll = () => api.post<{ started: number }>(`${B}crawl-all/`)
export const reorderShops = (ids: number[]) => api.post(`${B}reorder/`, { order: ids })
