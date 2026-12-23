<script setup lang="ts">
// 虚拟卡平台：职员端「虚拟卡平台」页的数据来源（所有职员可看）
import ContentWrap from '@/components/ContentWrap.vue'
import ContentCrud, { type ContentField } from './ContentCrud.vue'

defineOptions({ name: 'ManageCardPlatforms' })

const fields: ContentField[] = [
  { prop: 'name', label: '名称', required: true, width: 160 },
  { prop: 'url', label: '网址', placeholder: '选填' },
  { prop: 'account', label: '账号', width: 180, placeholder: '选填' },
  { prop: 'password', label: '密码', width: 140, masked: true, placeholder: '选填' },
  { prop: 'note', label: '备注', type: 'textarea', placeholder: '选填' }
]
</script>

<template>
  <ContentWrap title="虚拟卡平台">
    <ContentCrud
      content-key="toolbox-card-platforms"
      noun="平台"
      :fields="fields"
      hint="职员端「虚拟卡平台」显示，所有职员可见可复制；密码在本列表中打码，编辑时可见"
    />
  </ContentWrap>
</template>
