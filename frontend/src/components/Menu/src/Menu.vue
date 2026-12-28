<script lang="tsx">
import { computed, defineComponent, unref, PropType } from 'vue'
import { ElMenu, ElScrollbar } from 'element-plus'
import { useAppStore } from '@/store/modules/app'
import { usePermissionStore } from '@/store/modules/permission'
import { useRenderMenuItem } from './components/useRenderMenuItem'
import { useRouter } from 'vue-router'
import { isUrl } from '@/utils/is'
import { useDesign } from '@/hooks/web/useDesign'

const { getPrefixCls } = useDesign()

const prefixCls = getPrefixCls('menu')

export default defineComponent({
  name: 'Menu',
  props: {
    menuSelect: {
      type: Function as PropType<(index: string) => void>,
      default: undefined
    }
  },
  setup(props) {
    const appStore = useAppStore()

    const layout = computed(() => appStore.getLayout)

    const { push, currentRoute } = useRouter()

    const permissionStore = usePermissionStore()

    const menuMode = computed((): 'vertical' | 'horizontal' => {
      // 竖
      const vertical: LayoutType[] = ['classic', 'topLeft', 'cutMenu']

      if (vertical.includes(unref(layout))) {
        return 'vertical'
      } else {
        return 'horizontal'
      }
    })

    /** 扁平化根路由子菜单，去掉「薪火电商」折叠父级 */
    const routers = computed(() => {
      const raw =
        unref(layout) === 'cutMenu' ? permissionStore.getMenuTabRouters : permissionStore.getRouters
      const flat: AppRouteRecordRaw[] = []
      for (const r of raw || []) {
        const isRootWrap =
          r.name === 'XinhuoRoot' ||
          (r.path === '/' && Array.isArray(r.children) && r.children.length > 0)
        if (isRootWrap && r.children?.length) {
          for (const child of r.children) {
            if (child?.meta?.hidden) continue
            const childPath = child.path?.startsWith('/') ? child.path : `/${child.path || ''}`
            flat.push({
              ...child,
              path: childPath
            })
          }
          continue
        }
        if (r?.meta?.hidden) continue
        flat.push(r)
      }
      return flat
    })

    const collapse = computed(() => appStore.getCollapse)

    const uniqueOpened = computed(() => appStore.getUniqueOpened)

    const activeMenu = computed(() => {
      const { meta, path } = unref(currentRoute)
      // if set path, the sidebar will highlight the path you set
      if (meta.activeMenu) {
        return meta.activeMenu as string
      }
      return path
    })

    /** 菜单 index 对应的外链（route.meta.externalUrl）；没有则返回空串 */
    const findExternalUrl = (index: string): string => {
      const hit = unref(routers).find((r) => r.path === index)
      return (hit?.meta?.externalUrl as string) || ''
    }

    const menuSelect = (index: string) => {
      if (props.menuSelect) {
        props.menuSelect(index)
      }
      // 自定义事件
      if (isUrl(index)) {
        window.open(index)
        return
      }
      // 外链菜单项（meta.externalUrl）：新标签页打开，不改变当前页面
      const ext = findExternalUrl(index)
      if (ext) {
        window.open(ext, '_blank', 'noopener,noreferrer')
        return
      }
      push(index)
    }

    const renderMenuWrap = () => {
      if (unref(layout) === 'top') {
        return renderMenu()
      } else {
        return <ElScrollbar>{renderMenu()}</ElScrollbar>
      }
    }

    const renderMenu = () => {
      return (
        <ElMenu
          defaultActive={unref(activeMenu)}
          mode={unref(menuMode)}
          collapse={
            unref(layout) === 'top' || unref(layout) === 'cutMenu' ? false : unref(collapse)
          }
          uniqueOpened={unref(layout) === 'top' ? false : unref(uniqueOpened)}
          backgroundColor="var(--left-menu-bg-color)"
          textColor="var(--left-menu-text-color)"
          activeTextColor="var(--left-menu-text-active-color)"
          popperClass={
            unref(menuMode) === 'vertical'
              ? `${prefixCls}-popper--vertical`
              : `${prefixCls}-popper--horizontal`
          }
          onSelect={menuSelect}
        >
          {{
            default: () => {
              const { renderMenuItem } = useRenderMenuItem(menuMode)
              return renderMenuItem(unref(routers))
            }
          }}
        </ElMenu>
      )
    }

    return () => (
      <div
        id={prefixCls}
        class={[
          `${prefixCls} ${prefixCls}__${unref(menuMode)}`,
          'h-[100%] overflow-hidden flex-col bg-[var(--left-menu-bg-color)]',
          {
            'w-[var(--left-menu-min-width)]': unref(collapse) && unref(layout) !== 'cutMenu',
            'w-[var(--left-menu-max-width)]': !unref(collapse) && unref(layout) !== 'cutMenu'
          }
        ]}
      >
        {renderMenuWrap()}
      </div>
    )
  }
})
</script>

<style lang="less" scoped>
@prefix-cls: ~'@{adminNamespace}-menu';

.@{prefix-cls} {
  position: relative;
  transition: width var(--transition-time-02);
  background-color: var(--left-menu-bg-color);
  padding-top: 6px;

  :deep(.@{elNamespace}-menu) {
    width: 100% !important;
    border-right: none;
    background-color: transparent !important;
    padding: 4px 0 12px;

    .v-menu__icon {
      margin-right: 10px;
      vertical-align: middle;
      color: inherit;
      opacity: 0.82;
      transition: color 0.15s ease, opacity 0.15s ease;
      width: 18px !important;
      height: 18px !important;
      font-size: 18px !important;
      flex-shrink: 0;

      svg {
        width: 1em !important;
        height: 1em !important;
      }
    }

    .@{elNamespace}-menu-item,
    .@{elNamespace}-sub-menu__title {
      position: relative;
      border-radius: 6px;
      margin: 2px 8px;
      width: calc(100% - 16px);
      height: 40px !important;
      line-height: 40px !important;
      padding: 0 12px !important;
      box-sizing: border-box;
      color: var(--el-text-color-regular) !important;
      background-color: transparent !important;
      font-size: 14px;
      font-weight: 500;
      transition:
        background-color 0.15s ease,
        color 0.15s ease;

      &:hover {
        color: var(--el-text-color-primary) !important;
        background-color: var(--el-fill-color-light) !important;

        .v-menu__icon {
          opacity: 1;
        }
      }
    }

    // 分组间保留一条素雅细分割线，去掉彩虹色块
    .@{elNamespace}-menu-item.nav-group-start,
    .@{elNamespace}-sub-menu.nav-group-start > .@{elNamespace}-sub-menu__title {
      margin-top: 14px !important;

      &::before {
        content: '';
        position: absolute;
        top: -7px;
        left: 6px;
        right: 6px;
        height: 1px;
        background-color: var(--el-border-color-lighter);
        pointer-events: none;
      }
    }

    .@{elNamespace}-sub-menu__icon-arrow {
      color: var(--el-text-color-secondary) !important;
      font-size: 12px;
      margin-top: -6px;
      right: 12px;
    }

    .@{elNamespace}-sub-menu.is-active > .@{elNamespace}-sub-menu__title,
    .@{elNamespace}-menu-item.is-active {
      color: var(--el-color-primary) !important;
      background-color: var(--el-color-primary-light-9) !important;
      font-weight: 600;
      box-shadow: inset 3px 0 0 var(--el-color-primary);

      .v-menu__icon {
        color: var(--el-color-primary) !important;
        opacity: 1;
      }

      &:hover {
        background-color: var(--el-color-primary-light-9) !important;
      }
    }

    // 子菜单展开区保持透明，子项同样用内嵌圆角
    .@{elNamespace}-menu {
      background-color: transparent !important;

      .@{elNamespace}-sub-menu__title,
      .@{elNamespace}-menu-item:not(.is-active) {
        background-color: transparent !important;
      }

      .@{elNamespace}-menu-item {
        padding-left: 42px !important;
      }
    }
  }

  // 折叠时的最小宽度
  :deep(.@{elNamespace}-menu--collapse) {
    width: var(--left-menu-min-width);

    .@{elNamespace}-menu-item,
    .@{elNamespace}-sub-menu__title {
      margin: 2px 6px;
      width: calc(100% - 12px);
      padding: 0 !important;
      justify-content: center;

      .v-menu__icon {
        margin-right: 0;
      }
    }

    & > .is-active,
    & > .is-active > .@{elNamespace}-sub-menu__title {
      position: relative;
      background-color: var(--el-color-primary-light-9) !important;
    }
  }

  // 折叠动画的时候，就需要把文字给隐藏掉
  :deep(.horizontal-collapse-transition) {
    .@{prefix-cls}__title {
      display: none;
    }
  }

  // 水平菜单
  &__horizontal {
    height: calc(~'var(--top-tool-height)') !important;
    padding-top: 0;

    :deep(.@{elNamespace}-menu--horizontal) {
      height: calc(~'var(--top-tool-height)');
      border-bottom: none;
      padding: 0;
      // 重新设置底部高亮颜色
      & > .@{elNamespace}-sub-menu.is-active {
        .@{elNamespace}-sub-menu__title {
          border-bottom-color: var(--el-color-primary) !important;
        }
      }

      .@{elNamespace}-menu-item,
      .@{elNamespace}-sub-menu__title {
        margin: 0;
        width: auto;
        border-radius: 0;
        height: calc(~'var(--top-tool-height)') !important;
        line-height: calc(~'var(--top-tool-height)') !important;
      }

      .@{elNamespace}-menu-item.is-active {
        position: relative;

        &::after {
          display: none !important;
        }
      }

      .@{prefix-cls}__title {
        /* stylelint-disable-next-line */
        max-height: calc(~'var(--top-tool-height) - 2px') !important;
        /* stylelint-disable-next-line */
        line-height: calc(~'var(--top-tool-height) - 2px');
      }
    }
  }
}
</style>

<style lang="less">
@prefix-cls: ~'@{adminNamespace}-menu-popper';

.@{prefix-cls}--vertical,
.@{prefix-cls}--horizontal {
  // 设置选中时子标题的颜色
  .is-active {
    & > .el-sub-menu__title {
      color: var(--left-menu-text-active-color) !important;
    }
  }

  // 设置子菜单悬停的高亮和背景色
  .el-sub-menu__title,
  .el-menu-item {
    border-radius: 10px;

    &:hover {
      color: var(--left-menu-text-active-color) !important;
      background-color: var(--left-menu-bg-active-color) !important;
    }
  }

  // 设置选中时的高亮背景
  .el-menu-item.is-active {
    position: relative;
    color: var(--left-menu-text-active-color) !important;
    background-color: var(--left-menu-bg-active-color) !important;

    &:hover {
      background-color: var(--left-menu-bg-active-color) !important;
    }
  }
}

@submenu-prefix-cls: ~'@{adminNamespace}-submenu-popper';

// 设置子菜单溢出时滚动样式
.@{submenu-prefix-cls}--vertical {
  max-height: 100%;
  overflow-y: auto;

  &::-webkit-scrollbar {
    width: 6px;
    background-color: transparent;
  }

  &::-webkit-scrollbar-thumb {
    background-color: rgb(144 147 153 / 30%);
    border-radius: 4px;
  }
}
</style>
