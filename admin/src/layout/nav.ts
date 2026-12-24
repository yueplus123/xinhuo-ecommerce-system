// 管理后台导航清单：左侧导航栏和管理中心首页共用这一份，新增功能只改这里
export interface NavEntry {
  title: string
  desc: string
  path: string
  icon: string // @element-plus/icons-vue 的组件名
  /** 属于本入口的子页面路径前缀（用于左侧高亮），如平台工作台、SKU 编辑页属于「平台管理」 */
  children?: string[]
}
export interface NavGroup {
  name: string
  items: NavEntry[]
}

export const NAV_GROUPS: NavGroup[] = [
  {
    name: '商品与大厅',
    items: [
      { title: '平台管理', desc: '平台、业务、SKU（价格 / 渠道 / 截图）', path: '/platforms', icon: 'Goods', children: ['/skus'] },
      { title: '大厅板块管理', desc: '大厅公告、置顶、配图', path: '/hall-blocks', icon: 'Grid' }
    ]
  },
  {
    name: '页面链接与资料',
    items: [
      { title: '链接页管理', desc: '共享苹果ID / pict / fanbox 的链接', path: '/link-pages', icon: 'Link' },
      { title: 'AAA图文远程', desc: '远程电脑图文教程链接', path: '/payment-tutorials', icon: 'Document' },
      { title: '91卡券说明', desc: '91卡券账号格式、安装步骤（可含教程链接）与注意事项，支持拖拽排序', path: '/kaquan-guides', icon: 'Tickets' }
    ]
  },
  {
    name: '资源池',
    items: [
      {
        title: '教程+话术',
        desc: '按平台管理 问答 / 教程 / 快捷语 / 账号格式（职员端「教程+话术」的内容）',
        path: '/knowledge',
        icon: 'Notebook'
      },
      { title: '虚拟卡平台', desc: '虚拟卡平台网址与登录账号密码，所有职员可看', path: '/card-platforms', icon: 'CreditCard' },
      { title: '月度目标', desc: '每月一个全公司 GMV 目标（职员端数据大屏「本月目标」）', path: '/gmv-target', icon: 'Aim' },
      { title: '日元充值汇率', desc: '自动汇率 + 系数（职员端大厅顶部、企微群每天 08:30 推送）', path: '/card-fx', icon: 'Money' },
      { title: '平台标签池', desc: '平台的标签选项', path: '/platform-tag-pool', icon: 'PriceTag' },
      { title: '渠道池', desc: 'SKU 的渠道标签选项', path: '/channel-tag-pool', icon: 'Share' },
      { title: '美金代付价格池', desc: '按美金区间的代付费率', path: '/usd-proxy-price-pool', icon: 'Coin' }
    ]
  },
  {
    name: '账号与数据',
    items: [
      { title: '职员账号', desc: '新增 / 停用职员，重置密码', path: '/users', icon: 'User' },
      { title: '收款记录管理', desc: '全员收款记录，可筛选 / 导出 Excel', path: '/payment-records', icon: 'Tickets' },
      { title: '订阅提醒管理', desc: '汇总查看各员工的订阅提醒', path: '/subscription-reminders', icon: 'Bell' },
      { title: '卡管家权限', desc: '薪火卡管家插件：每个职员能看哪些备注的汇通卡', path: '/card-scope', icon: 'CreditCard' },
      { title: '邮件推送', desc: 'QQ 邮箱里特定的邮件自动推送到企微群（规则、记录、观察模式）', path: '/mail-push', icon: 'Message' }
    ]
  }
]

/** 当前路径属于哪个导航入口（给左侧导航高亮用）：精确匹配，或匹配入口路径 / 子页面前缀 */
export function activeNavPath(current: string): string {
  for (const g of NAV_GROUPS) {
    for (const it of g.items) {
      const prefixes = [it.path, ...(it.children || [])]
      if (prefixes.some((p) => current === p || current.startsWith(p + '/'))) return it.path
    }
  }
  return ''
}
