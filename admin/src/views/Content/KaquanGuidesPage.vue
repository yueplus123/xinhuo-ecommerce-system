<script setup lang="ts">
// 91卡券说明：职员端「91卡券说明」页的数据来源，支持后台拖动排序
import ContentWrap from '@/components/ContentWrap.vue'
import ContentCrud, { type ContentField } from './ContentCrud.vue'

defineOptions({ name: 'ManageKaquanGuides' })

const fields: ContentField[] = [
  { prop: 'category', label: '分类', width: 110, placeholder: '如 苹果ID / 邮箱 / AI账号（选填）' },
  { prop: 'title', label: '商品/账号名称', required: true, width: 180, placeholder: '例如 独享美区苹果ID（带小火箭）' },
  { prop: 'account_format', label: '账号格式', width: 200, placeholder: '例如 账号----密码----密保（选填）' },
  {
    prop: 'steps',
    label: '安装/使用步骤',
    type: 'textarea',
    placeholder: '一行一步，可直接贴入教程链接（https://...），职员端会自动变成可点击链接'
  },
  { prop: 'note', label: '注意事项', type: 'textarea', placeholder: '选填，如：切勿登录设置 iCloud' }
]
</script>

<template>
  <ContentWrap title="91卡券说明">
    <ContentCrud
      content-key="kaquan-guides"
      noun="91卡券说明"
      :fields="fields"
      hint="职员端「91卡券说明」按此顺序展示；拖动手柄可调整顺序，步骤里的 https:// 链接会自动可点击"
    />
  </ContentWrap>
</template>
