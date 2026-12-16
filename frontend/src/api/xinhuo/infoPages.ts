import api from './client'

export const listFanboxStatsPages = () => api.get('/fanbox-stats-pages/')
export const listPictCartPages = () => api.get('/pict-cart-pages/')
export const listSharedAppleIdPages = () => api.get('/shared-apple-id-pages/')

// 虚拟卡平台（含原薪火工具箱的工具网址），按 category 分组显示
export interface CardPlatform {
  id: number
  category: string
  name: string
  url: string
  account: string
  password: string
  note: string
}
export const getCardPlatforms = () => api.get<{ items: CardPlatform[] }>('/card-platforms/')
