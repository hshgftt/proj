<script setup lang="ts">
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { platformApi } from '../api'
import type { ModeValues, Platform } from '../api/types'
import { useWorkspaceStore } from '../stores/projects'

const ws = useWorkspaceStore()

const selectedId = ref<number | null>(null)
const loading = ref(false)
const saving = ref(false)

const cgHeight = ref<number | null>(null)
const modes = ref<string[]>([])
const objective = ref<Record<string, ModeValues>>({})
const component = ref<Record<string, Record<string, number | null>>>({})

const columns = computed(() =>
  modes.value.length ? modes.value : ws.modes.length ? [...ws.modes] : ['标准'],
)

const selected = computed(() => ws.platforms.find((p) => p.id === selectedId.value) ?? null)

function ensureObjectiveKeys() {
  const next = { ...objective.value }
  for (const metric of ws.meta?.objective_metrics ?? []) {
    const row = { ...(next[metric.code] ?? {}) }
    for (const mode of columns.value) {
      if (!(mode in row)) row[mode] = null
    }
    next[metric.code] = row
  }
  objective.value = next
}

function ensureComponentKeys() {
  const next = { ...component.value }
  for (const metric of ws.meta?.component_metrics ?? []) {
    const row = next[metric.code] ?? { front: null, rear: null }
    next[metric.code] = { front: row.front ?? null, rear: row.rear ?? null }
  }
  component.value = next
}

async function loadTarget(id: number) {
  loading.value = true
  try {
    const data = await platformApi.getTarget(id)
    cgHeight.value = data.cg_height
    modes.value = [...data.modes]
    objective.value = JSON.parse(JSON.stringify(data.objective ?? {})) as Record<string, ModeValues>
    component.value = JSON.parse(JSON.stringify(data.component ?? {})) as Record<
      string,
      Record<string, number | null>
    >
    ensureObjectiveKeys()
    ensureComponentKeys()
  } finally {
    loading.value = false
  }
}

onMounted(async () => {
  await ws.bootstrap()
  // 先把表格单元格的键铺好，避免首帧渲染时 objective[row.code] 是 undefined
  ensureObjectiveKeys()
  ensureComponentKeys()
  if (ws.platforms.length) {
    selectedId.value = ws.platforms[0].id
  }
})

watch(selectedId, (id) => {
  if (id !== null) loadTarget(id)
})

watch(columns, ensureObjectiveKeys)

async function saveTarget() {
  if (selectedId.value === null) return
  saving.value = true
  try {
    await platformApi.saveTarget(selectedId.value, {
      cg_height: cgHeight.value,
      modes: modes.value,
      objective: objective.value,
      component: component.value,
    })
    ElMessage.success('平台目标已保存')
  } finally {
    saving.value = false
  }
}

/* ---------- 平台增删改名 ---------- */

const createDialog = ref(false)
const createForm = reactive({ name: '', description: '' })
const renameDialog = ref(false)
const renameForm = reactive({ name: '', description: '' })

async function createPlatform() {
  if (!createForm.name.trim()) {
    ElMessage.warning('请填写平台名称')
    return
  }
  const created = await platformApi.create({
    name: createForm.name.trim(),
    description: createForm.description,
  })
  await ws.loadPlatforms()
  await ws.loadProjects()
  createDialog.value = false
  createForm.name = ''
  createForm.description = ''
  selectedId.value = created.id
  ElMessage.success('平台已创建')
}

function openRename(platform: Platform) {
  renameForm.name = platform.name
  renameForm.description = platform.description
  renameDialog.value = true
}

async function submitRename() {
  if (selectedId.value === null) return
  if (!renameForm.name.trim()) {
    ElMessage.warning('平台名称不能为空')
    return
  }
  await platformApi.update(selectedId.value, {
    name: renameForm.name.trim(),
    description: renameForm.description,
  })
  await ws.loadPlatforms()
  await ws.loadProjects()
  renameDialog.value = false
  ElMessage.success('已保存')
}

async function removePlatform(platform: Platform) {
  try {
    await ElMessageBox.confirm(
      platform.project_count > 0
        ? `删除「${platform.name}」后，${platform.project_count} 个项目会变成「未选平台」，平台目标值一并删除。`
        : `删除「${platform.name}」及其平台目标值？`,
      '确认删除',
      { type: 'warning', confirmButtonText: '删除', cancelButtonText: '取消' },
    )
  } catch {
    return
  }
  await platformApi.remove(platform.id)
  await ws.loadPlatforms()
  await ws.loadProjects()
  selectedId.value = ws.platforms.length ? ws.platforms[0].id : null
  ElMessage.success('已删除')
}
</script>

<template>
  <div class="page">
    <div class="page-head">
      <div>
        <h2 class="page-title">平台管理</h2>
        <div class="page-sub">平台可增删改名；每个平台一套目标值，供目标定义页只读引用</div>
      </div>
    </div>

    <div class="split">
      <div class="card side">
        <div class="card-head">
          <h3 class="card-title">平台</h3>
          <el-button size="small" type="primary" plain @click="createDialog = true">新增</el-button>
        </div>
        <div
          v-for="p in ws.platforms"
          :key="p.id"
          class="platform-item"
          :class="{ active: p.id === selectedId }"
          @click="selectedId = p.id"
        >
          <div class="pi-row">
            <span class="pi-name">{{ p.name }}</span>
            <span class="pi-count">{{ p.project_count }} 个项目</span>
          </div>
          <div v-if="p.description" class="pi-desc">{{ p.description }}</div>
        </div>
        <div v-if="!ws.platforms.length" class="empty-line">还没有平台</div>
      </div>

      <div class="card editor" v-loading="loading">
        <template v-if="selected">
          <div class="card-head">
            <div>
              <h3 class="card-title">{{ selected.name }} · 平台目标</h3>
              <div class="card-hint">{{ selected.project_count }} 个项目在使用</div>
            </div>
            <div>
              <el-button size="small" @click="openRename(selected)">改名</el-button>
              <el-button size="small" type="danger" plain @click="removePlatform(selected)">删除</el-button>
              <el-button size="small" type="primary" :loading="saving" @click="saveTarget">保存</el-button>
            </div>
          </div>

          <div class="form-grid">
            <el-form-item label="质心高度 (m)">
              <el-input-number v-model="cgHeight" :min="0" :controls="false" style="width: 100%" />
            </el-form-item>
            <el-form-item label="模式">
              <el-select v-model="modes" multiple placeholder="选择模式（可多选）" style="width: 100%">
                <el-option v-for="m in ws.modes" :key="m" :label="m" :value="m" />
              </el-select>
            </el-form-item>
          </div>

          <div class="block-title">客观指标</div>
          <el-table :data="ws.meta?.objective_metrics ?? []" border size="small">
            <el-table-column prop="name" label="指标" width="130" fixed />
            <el-table-column prop="unit" label="单位" width="100" />
            <el-table-column v-for="m in columns" :key="m" :label="m" width="130" align="center">
              <template #default="{ row }">
                <el-input-number
                  v-model="objective[row.code][m]"
                  :controls="false"
                  :precision="3"
                  size="small"
                  class="cell-input"
                />
              </template>
            </el-table-column>
          </el-table>

          <div class="block-title">零部件</div>
          <el-table :data="ws.meta?.component_metrics ?? []" border size="small">
            <el-table-column prop="name" label="零部件" width="130" fixed />
            <el-table-column prop="unit" label="单位" width="100" />
            <el-table-column label="前悬" width="150" align="center">
              <template #default="{ row }">
                <el-input-number
                  v-model="component[row.code].front"
                  :controls="false"
                  :precision="2"
                  size="small"
                  class="cell-input"
                />
              </template>
            </el-table-column>
            <el-table-column label="后悬" width="150" align="center">
              <template #default="{ row }">
                <el-input-number
                  v-model="component[row.code].rear"
                  :controls="false"
                  :precision="2"
                  size="small"
                  class="cell-input"
                />
              </template>
            </el-table-column>
          </el-table>
        </template>
        <el-empty v-else description="左侧选择或新建一个平台" :image-size="80" />
      </div>
    </div>

    <el-dialog v-model="createDialog" title="新增平台" width="440px">
      <el-form label-width="80px">
        <el-form-item label="名称" required>
          <el-input v-model="createForm.name" placeholder="例如：P3" maxlength="64" />
        </el-form-item>
        <el-form-item label="说明">
          <el-input v-model="createForm.description" maxlength="255" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="createDialog = false">取消</el-button>
        <el-button type="primary" @click="createPlatform">创建</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="renameDialog" title="修改平台" width="440px">
      <el-form label-width="80px">
        <el-form-item label="名称" required>
          <el-input v-model="renameForm.name" maxlength="64" />
        </el-form-item>
        <el-form-item label="说明">
          <el-input v-model="renameForm.description" maxlength="255" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="renameDialog = false">取消</el-button>
        <el-button type="primary" @click="submitRename">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<style scoped>
.split {
  display: flex;
  gap: 16px;
  align-items: flex-start;
}

.side {
  width: 250px;
  flex: 0 0 250px;
}

.editor {
  flex: 1;
  min-width: 0;
}

.platform-item {
  padding: 9px 10px;
  border-radius: 8px;
  cursor: pointer;
  border: 1px solid transparent;
}

.platform-item:hover {
  background: #f7f8fa;
}

.platform-item.active {
  background: #ecf3ff;
  border-color: #d3e2fb;
}

.pi-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 8px;
}

.pi-name {
  font-size: 13.5px;
}

.pi-count {
  font-size: 11.5px;
  color: var(--app-text-muted);
  flex: 0 0 auto;
}

.pi-desc {
  font-size: 11.5px;
  color: var(--app-text-muted);
  margin-top: 2px;
}

.empty-line {
  color: var(--app-text-muted);
  font-size: 12.5px;
  padding: 8px 2px;
}

.block-title {
  font-size: 13.5px;
  font-weight: 500;
  margin: 18px 0 10px;
}

.cell-input {
  width: 100%;
}

.cell-input :deep(.el-input__inner) {
  text-align: right;
}
</style>
