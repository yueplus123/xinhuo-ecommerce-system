<script setup lang="ts">
// 虚拟卡平台：职员端左侧导航「虚拟卡平台」的数据来源（所有职员可看）。
// 原「薪火工具箱」的工具网址和虚拟卡平台合并到这里，按模块分组；只有网址的条目账号密码留空即可。
import ContentWrap from '@/components/ContentWrap.vue'
import ContentCrud, { type ContentField } from './ContentCrud.vue'

defineOptions({ name: 'ManageCardPlatforms' })

const fields: ContentField[] = [
  {
    prop: 'category',
    label: '模块',
    required: true,
    width: 110,
    placeholder: '如 虚拟卡 / 2FA / 接码 / 邮箱；同名的放在同一个模块'
  },
  { prop: 'name', label: '名称', required: true, width: 160 },
  { prop: 'url', label: '网址', placeholder: '选填，例如 https://2fa.live（可省略 https://）' },
  { prop: 'account', label: '账号', width: 180, placeholder: '选填' },
  { prop: 'password', label: '密码', width: 140, masked: true, placeholder: '选填' },
  { prop: 'note', label: '备注', type: 'textarea', placeholder: '选填' }
]
</script>

<template>
  <ContentWrap title="虚拟卡平台">
    <ContentCrud
      content-key="card-platforms"
      noun="平台"
      :fields="fields"
      hint="职员端「虚拟卡平台」按模块分组显示；模块顺序 = 该模块第一条的位置，可拖动排序。密码在本列表中打码，编辑时可见"
    />
  </ContentWrap>
</template>
