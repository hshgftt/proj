import { computed, ref } from 'vue'
import { defineStore } from 'pinia'
import { metaApi, platformApi, projectApi } from '../api'
import type { Meta, Platform, Project } from '../api/types'

/** 侧边栏和列表页共用一份数据，避免各拉各的。 */
export const useWorkspaceStore = defineStore('workspace', () => {
  const projects = ref<Project[]>([])
  const platforms = ref<Platform[]>([])
  const meta = ref<Meta | null>(null)
  const loading = ref(false)

  const modes = computed(() => meta.value?.modes ?? [])

  async function loadProjects() {
    projects.value = await projectApi.list()
  }

  async function loadPlatforms() {
    platforms.value = await platformApi.list()
  }

  async function loadMeta() {
    if (meta.value) return
    meta.value = await metaApi.get()
  }

  async function bootstrap() {
    loading.value = true
    try {
      await Promise.all([loadProjects(), loadPlatforms(), loadMeta()])
    } finally {
      loading.value = false
    }
  }

  function findProject(id: number): Project | undefined {
    return projects.value.find((p) => p.id === id)
  }

  return {
    projects,
    platforms,
    meta,
    modes,
    loading,
    loadProjects,
    loadPlatforms,
    loadMeta,
    bootstrap,
    findProject,
  }
})
