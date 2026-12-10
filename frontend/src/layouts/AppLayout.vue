<script setup lang="ts">
import { computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useAuthStore } from '../stores/auth'
import { useWorkspaceStore } from '../stores/projects'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()
const ws = useWorkspaceStore()

onMounted(() => {
  ws.bootstrap()
})

const activeProjectId = computed(() => {
  const raw = route.params.id
  const id = Number(Array.isArray(raw) ? raw[0] : raw)
  return Number.isFinite(id) && id > 0 ? id : null
})

const onPlatformPage = computed(() => route.name === 'platforms')

function openProject(id: number) {
  router.push(`/projects/${id}`)
}

function logout() {
  auth.logout()
  router.push('/login')
}
</script>

<template>
  <div class="shell">
    <aside class="aside">
      <div class="brand">
        <span class="brand-mark">◎</span>
        <span class="brand-text">项目管理系统</span>
      </div>

      <nav class="nav-block">
        <div
          class="nav-item"
          :class="{ active: route.name === 'projects' }"
          @click="router.push('/projects')"
        >
          项目总览
        </div>
        <div class="nav-item" :class="{ active: onPlatformPage }" @click="router.push('/platforms')">
          平台管理
        </div>
      </nav>

      <div class="section-label">
        全部项目
        <span class="count">{{ ws.projects.length }}</span>
      </div>

      <div class="project-scroll">
        <div
          v-for="p in ws.projects"
          :key="p.id"
          class="project-item"
          :class="{ active: p.id === activeProjectId }"
          @click="openProject(p.id)"
        >
          <div class="pi-row">
            <span class="pi-name" :title="p.name">{{ p.name }}</span>
            <span v-if="!p.can_edit" class="pi-lock" title="只读：只有创建者可以修改">只读</span>
          </div>
          <div class="pi-meta">
            {{ p.owner_name }} · {{ p.platform_name || '未选平台' }} · {{ p.sub_project_count }} 子项目
          </div>
        </div>
        <div v-if="!ws.projects.length && !ws.loading" class="empty-hint">还没有项目</div>
      </div>

      <div class="aside-foot">
        <span class="user-name">{{ auth.displayName }}</span>
        <el-button link size="small" @click="logout">退出</el-button>
      </div>
    </aside>

    <main class="main">
      <router-view />
    </main>
  </div>
</template>

<style scoped>
.shell {
  display: flex;
  height: 100%;
}

.aside {
  width: 252px;
  flex: 0 0 252px;
  background: var(--app-surface);
  border-right: 1px solid var(--app-border);
  display: flex;
  flex-direction: column;
  height: 100%;
}

.brand {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 18px 18px 14px;
}

.brand-mark {
  color: #409eff;
  font-size: 16px;
}

.brand-text {
  font-size: 15px;
  font-weight: 500;
}

.nav-block {
  padding: 0 10px 6px;
}

.nav-item {
  padding: 8px 10px;
  border-radius: 7px;
  cursor: pointer;
  color: #4b5158;
  font-size: 13.5px;
}

.nav-item:hover {
  background: #f2f3f5;
}

.nav-item.active {
  background: #ecf3ff;
  color: #2f6fd0;
  font-weight: 500;
}

.section-label {
  padding: 14px 18px 6px;
  font-size: 12px;
  color: var(--app-text-muted);
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.count {
  background: #f0f1f3;
  border-radius: 9px;
  padding: 0 7px;
  font-size: 11px;
  line-height: 16px;
}

.project-scroll {
  flex: 1;
  overflow-y: auto;
  padding: 0 10px 10px;
}

.project-item {
  padding: 9px 10px;
  border-radius: 8px;
  cursor: pointer;
  border: 1px solid transparent;
}

.project-item:hover {
  background: #f7f8fa;
}

.project-item.active {
  background: #ecf3ff;
  border-color: #d3e2fb;
}

.pi-row {
  display: flex;
  align-items: center;
  gap: 6px;
}

.pi-name {
  font-size: 13.5px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.pi-lock {
  flex: 0 0 auto;
  font-size: 10.5px;
  color: #9aa0a6;
  border: 1px solid #e2e4e8;
  border-radius: 4px;
  padding: 0 4px;
  line-height: 15px;
}

.pi-meta {
  font-size: 11.5px;
  color: var(--app-text-muted);
  margin-top: 3px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.empty-hint {
  color: var(--app-text-muted);
  font-size: 12.5px;
  padding: 12px 10px;
}

.aside-foot {
  border-top: 1px solid var(--app-border);
  padding: 10px 16px;
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.user-name {
  font-size: 13px;
  color: #4b5158;
}

.main {
  flex: 1;
  overflow-y: auto;
  height: 100%;
}
</style>
