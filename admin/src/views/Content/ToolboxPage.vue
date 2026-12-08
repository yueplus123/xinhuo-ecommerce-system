<script setup lang="ts">
// 薪火工具箱：工具网址 / 账号格式，职员端「薪火工具箱」页的数据来源（所有职员可看）
import { ref } from 'vue'
import { ElTabPane, ElTabs } from 'element-plus'
import ContentWrap from '@/components/ContentWrap.vue'
import ContentCrud, { type ContentField } from './ContentCrud.vue'

defineOptions({ name: 'ManageToolbox' })

const category: ContentField = {
  prop: 'category',
  label: '模块',
  required: true,
  width: 110,
  placeholder: '如 2FA / 接码 / 邮箱；同名的放在同一个模块'
}

const siteFields: ContentField[] = [
  category,
  { prop: 'name', label: '名称', required: true, width: 160 },
  { prop: 'url', label: '网址', required: true, placeholder: '例如 https://2fa.live（可省略 https://）' },
  { prop: 'note', label: '备注', placeholder: '选填' }
]

const formatFields: ContentField[] = [
  category,
  { prop: 'name', label: '名称', required: true, width: 170 },
  { prop: 'format', label: '格式', required: true, width: 240, placeholder: '例如 账号----密码----辅助邮箱' },
  { prop: 'example', label: '示例', placeholder: '选填，例如 abc@gmail.com----Pa55----b@outlook.com' },
  { prop: 'note', label: '备注', placeholder: '选填' }
]

const channelFields: ContentField[] = [
  { prop: 'name', label: '名称', required: true, width: 160 },
  { prop: 'url', label: '网址', placeholder: '选填' },
  { prop: 'account', label: '账号', width: 180, placeholder: '选填' },
  { prop: 'password', label: '密码', width: 140, masked: true, placeholder: '选填' },
  { prop: 'note', label: '备注', type: 'textarea', placeholder: '选填' }
]

const active = ref<'sites' | 'formats' | 'channels' | 'cards'>('sites')
</script>

<template>
  <ContentWrap title="薪火工具箱">
    <ElTabs v-model="active">
      <ElTabPane label="工具网址" name="sites" lazy>
        <ContentCrud
          v-if="active === 'sites'"
          content-key="toolbox-sites"
          noun="网址"
          :fields="siteFields"
          hint="职员端「薪火工具箱 → 工具网址」按模块分组显示；模块顺序 = 该模块第一条的位置，可拖动排序"
        />
      </ElTabPane>
      <ElTabPane label="账号格式" name="formats" lazy>
        <ContentCrud
          v-if="active === 'formats'"
          content-key="toolbox-formats"
          noun="格式"
          :fields="formatFields"
          hint="职员端「薪火工具箱 → 账号格式」按模块分组显示；格式里用 ---- 分隔各字段"
        />
      </ElTabPane>
      <ElTabPane label="渠道" name="channels" lazy>
        <ContentCrud
          v-if="active === 'channels'"
          content-key="toolbox-channels"
          noun="渠道"
          :fields="channelFields"
          hint="职员端「薪火工具箱 → 渠道」显示，职员可见可复制；密码在本列表中打码，编辑时可见"
        />
      </ElTabPane>
      <ElTabPane label="虚拟卡平台" name="cards" lazy>
        <ContentCrud
          v-if="active === 'cards'"
          content-key="toolbox-card-platforms"
          noun="平台"
          :fields="channelFields"
          hint="职员端「薪火工具箱 → 虚拟卡平台」显示（原「平台账号密码」）；密码在本列表中打码，编辑时可见"
        />
      </ElTabPane>
    </ElTabs>
  </ContentWrap>
</template>
