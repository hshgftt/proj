<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { projectApi, subProjectApi } from '../api'
import type {
  CompetitorRef,
  ComponentRow,
  DamperRow,
  ModeValues,
  ObjectiveRow,
  SubProject,
  TargetView,
} from '../api/types'
import { useWorkspaceStore } from '../stores/projects'

const props = defineProps<{ id: string; subId: string }>()
const projectId = computed(() => Number(props.id))
const subId = computed(() => Number(props.subId))
const router = useRouter()
const ws = useWorkspaceStore()

const view = ref<TargetView | null>(null)
const loading = ref(false)
const saving = ref(false)

const cgHeight = ref<number | null>(null)
const modes = ref<string[]>([])
const objectiveRows = ref<ObjectiveRow[]>([])
const componentRows = ref<ComponentRow[]>([])
const damperRows = ref<DamperRow[]>([])
const competitors = ref<CompetitorRef[]>([])

const canEdit = computed(() => view.value?.project.can_edit ?? false)
const editableModes = computed(() => modes.value)

/** 平台目标值的列 = 项目模式 ∪ 平台模式；项目改模式后立即跟着变。 */
const columnModes = computed(() => {
  const list = [...modes.value]
  for (const m of view.value?.platform_target.modes ?? []) {
    if (!list.includes(m)) list.push(m)
  }
  return list.length ? list : (ws.modes.length ? [...ws.modes] : ['标准'])
})

function syncModeKeys() {
  for (const row of objectiveRows.value) {
    for (const m of modes.value) {
      if (!(m in row.current)) row.current[m] = null
    }
  }
}

function apply(data: TargetView) {
  view.value = data
  cgHeight.value = data.cg_height
  modes.value = [...data.modes]
  objectiveRows.value = data.objective_rows.map((r) => ({ ...r, current: { ...r.current } }))
  componentRows.value = data.component_rows.map((r) => ({ ...r, current: { ...r.current } }))
  damperRows.value = data.damper.map((d) => ({ ...d }))
  competitors.value = [...data.competitors]
  syncModeKeys()
}

async function load() {
  loading.value = true
  try {
    apply(await subProjectApi.targetView(subId.value))
  } finally {
    loading.value = false
  }
}

onMounted(() => {
  ws.bootstrap()
  load()
})

watch(subId, load)

watch(modes, () => {
  syncModeKeys()
})

function fmt(value: number | null | undefined, digits = 3) {
  return value === null || value === undefined ? '—' : value.toFixed(digits)
}

function cellValue(row: ObjectiveRow, competitorSubId: number, mode: string) {
  const cell = row.competitors.find((c) => c.sub_project_id === competitorSubId)
  return cell?.values?.[mode] ?? null
}

/* ---------- 竞品车 ---------- */

const compDialog = ref(false)
const pickProjectId = ref<number | null>(null)
const pickSubId = ref<number | null>(null)
const pickSubs = ref<SubProject[]>([])
const pickLoading = ref(false)

const candidateProjects = computed(() => ws.projects.filter((p) => p.id !== projectId.value))

async function onPickProject(id: number | null) {
  pickSubId.value = null
  pickSubs.value = []
  if (id === null) return
  pickLoading.value = true
  try {
    pickSubs.value = await projectApi.listSubs(id)
  } finally {
    pickLoading.value = false
  }
}

async function addCompetitor() {
  if (pickProjectId.value === null || pickSubId.value === null) {
    ElMessage.warning('请选择项目和子项目')
    return
  }
  const proj = ws.projects.find((p) => p.id === pickProjectId.value)
  const sub = pickSubs.value.find((s) => s.id === pickSubId.value)
  if (!proj || !sub) return
  if (competitors.value.some((c) => c.sub_project_id === sub.id)) {
    ElMessage.warning('这个子项目已经在竞品列表里了')
    return
  }

  competitors.value.push({
    project_id: proj.id,
    project_name: proj.name,
    sub_project_id: sub.id,
    sub_project_name: sub.name,
    modes: [],
  })

  // 立刻把它已保存的指标值填进来，不用等保存后刷新
  const raw = await subProjectApi.rawTarget(sub.id)
  for (const row of objectiveRows.value) {
    const source = raw.objective?.[row.code] ?? {}
    const values: ModeValues = {}
    for (const m of modes.value) values[m] = source[m] ?? null
    row.competitors.push({
      project_id: proj.id,
      sub_project_id: sub.id,
      project_name: proj.name,
      values,
    })
  }

  compDialog.value = false
  pickProjectId.value = null
  pickSubId.value = null
  pickSubs.value = []
  ElMessage.info('已加入竞品车，记得点保存')
}

function removeCompetitor(subProjectId: number) {
  competitors.value = competitors.value.filter((c) => c.sub_project_id !== subProjectId)
  for (const row of objectiveRows.value) {
    row.competitors = row.competitors.filter((c) => c.sub_project_id !== subProjectId)
  }
}

/* ---------- 减震器 ---------- */

function addDamperRow() {
  damperRows.value.push({ position: 'front', speed: null, force: null })
}

function removeDamperRow(index: number) {
  damperRows.value.splice(index, 1)
}

/* ---------- 保存 ---------- */

async function save() {
  saving.value = true
  try {
    const objective: Record<string, ModeValues> = {}
    for (const row of objectiveRows.value) {
      const values: ModeValues = {}
      for (const m of modes.value) values[m] = row.current[m] ?? null
      objective[row.code] = values
    }
    const component: Record<string, Record<string, number | null>> = {}
    for (const row of componentRows.value) {
      component[row.code] = {
        front: row.current.front ?? null,
        rear: row.current.rear ?? null,
      }
    }

    await subProjectApi.saveTarget(subId.value, {
      cg_height: cgHeight.value,
      modes: modes.value,
      competitors: competitors.value.map((c) => ({
        project_id: c.project_id,
        sub_project_id: c.sub_project_id,
      })),
      objective,
      component,
      damper: damperRows.value.map((d) => ({
        position: d.position,
        speed: d.speed,
        force: d.force,
      })),
    })
    ElMessage.success('目标定义已保存')
    await load()
  } finally {
    saving.value = false
  }
}
</script>

<template>
  <div class="page" v-loading="loading">
    <div class="page-head">
      <div>
        <el-button link @click="router.push(`/projects/${projectId}`)">← {{ view?.project.name || '项目' }}</el-button>
        <h2 class="page-title">目标定义 · {{ view?.sub_project.name || '' }}</h2>
        <div class="page-sub">
          前悬架 {{ view?.sub_project.front_suspension || '—' }} · 后悬架
          {{ view?.sub_project.rear_suspension || '—' }} · N 版
          {{ view?.sub_project.n_node_date || (view?.sub_project.n_node_na ? '无' : '未填') }} · B 版
          {{ view?.sub_project.b_node_date || (view?.sub_project.b_node_na ? '无' : '未填') }}
        </div>
      </div>
      <el-button type="primary" :disabled="!canEdit" :loading="saving" @click="save">保存</el-button>
    </div>

    <el-alert
      v-if="view && !canEdit"
      type="info"
      show-icon
      :closable="false"
      title="只读"
      description="这个项目由他人创建，你可以查看全部内容，但保存会被服务端拒绝。"
      class="banner"
    />

    <!-- 整车信息 -->
    <div class="card">
      <div class="card-head">
        <div>
          <h3 class="card-title">整车信息</h3>
          <div class="card-hint">整车质量与轴距引用自开发策划页，只读</div>
        </div>
      </div>
      <div class="form-grid">
        <el-form-item label="整车质量 (kg)">
          <el-input :model-value="view?.project.curb_mass ?? '—'" disabled />
        </el-form-item>
        <el-form-item label="轴距 (mm)">
          <el-input :model-value="view?.project.wheelbase ?? '—'" disabled />
        </el-form-item>
        <el-form-item label="质心高度 (m)">
          <el-input-number
            v-model="cgHeight"
            :min="0"
            :controls="false"
            :disabled="!canEdit"
            style="width: 100%"
          />
        </el-form-item>
        <el-form-item label="模式">
          <el-select
            v-model="modes"
            multiple
            :disabled="!canEdit"
            placeholder="选择模式（可多选）"
            style="width: 100%"
          >
            <el-option v-for="m in ws.modes" :key="m" :label="m" :value="m" />
          </el-select>
        </el-form-item>
      </div>
    </div>

    <!-- 竞品车 -->
    <div class="card">
      <div class="card-head">
        <div>
          <h3 class="card-title">竞品车</h3>
          <div class="card-hint">从数据库里已保存的项目中选，可多选；值为只读</div>
        </div>
        <el-button plain :disabled="!canEdit" @click="compDialog = true">选择竞品车</el-button>
      </div>

      <div v-if="competitors.length" class="comp-list">
        <el-tag
          v-for="c in competitors"
          :key="c.sub_project_id"
          closable
          :disable-transitions="true"
          type="info"
          effect="plain"
          class="comp-tag"
          @close="removeCompetitor(c.sub_project_id)"
        >
          {{ c.project_name }} / {{ c.sub_project_name }}
        </el-tag>
      </div>
      <div v-else class="empty-line">还没有选择竞品车</div>
    </div>

    <!-- 客观指标 -->
    <div class="card">
      <div class="card-head">
        <div>
          <h3 class="card-title">客观指标</h3>
          <div class="card-hint">当前项目按所选模式分列、可编辑；平台目标值与竞品值为只读</div>
        </div>
        <div class="card-hint">平台：{{ view?.platform_target.platform_name || '未选平台' }}</div>
      </div>

      <el-alert
        v-if="!editableModes.length"
        type="warning"
        show-icon
        :closable="false"
        title="还没选择模式"
        description="在上方「整车信息」里选好模式，才会出现可编辑的指标列。"
        class="mb12"
      />

      <el-table :data="objectiveRows" border size="small" class="metric-table">
        <el-table-column prop="name" label="指标" width="120" fixed />
        <el-table-column prop="unit" label="单位" width="96" />

        <el-table-column v-if="editableModes.length" label="当前项目（可编辑）" align="center">
          <el-table-column v-for="m in editableModes" :key="`cur-${m}`" :label="m" width="112">
            <template #default="{ row }">
              <el-input-number
                v-model="row.current[m]"
                :controls="false"
                :precision="3"
                :disabled="!canEdit"
                size="small"
                class="cell-input"
              />
            </template>
          </el-table-column>
        </el-table-column>

        <el-table-column label="平台目标值（只读）" align="center">
          <el-table-column v-for="m in columnModes" :key="`plat-${m}`" :label="m" width="104">
            <template #default="{ row }">
              <span class="readonly-value num">{{ fmt(row.platform[m]) }}</span>
            </template>
          </el-table-column>
        </el-table-column>

        <el-table-column
          v-for="c in competitors"
          :key="`comp-${c.sub_project_id}`"
          :label="`竞品 · ${c.project_name}`"
          align="center"
        >
          <el-table-column v-for="m in editableModes" :key="`comp-${c.sub_project_id}-${m}`" :label="m" width="100">
            <template #default="{ row }">
              <span class="readonly-value num">{{ fmt(cellValue(row, c.sub_project_id, m)) }}</span>
            </template>
          </el-table-column>
        </el-table-column>
      </el-table>
    </div>

    <!-- 零部件 -->
    <div class="card">
      <div class="card-head">
        <div>
          <h3 class="card-title">零部件</h3>
          <div class="card-hint">分前悬 / 后悬两列；平台目标值为只读</div>
        </div>
      </div>
      <el-table :data="componentRows" border size="small">
        <el-table-column prop="name" label="零部件" width="120" fixed />
        <el-table-column prop="unit" label="单位" width="96" />
        <el-table-column label="当前项目 · 前悬" width="140" align="center">
          <template #default="{ row }">
            <el-input-number
              v-model="row.current.front"
              :controls="false"
              :precision="2"
              :disabled="!canEdit"
              size="small"
              class="cell-input"
            />
          </template>
        </el-table-column>
        <el-table-column label="当前项目 · 后悬" width="140" align="center">
          <template #default="{ row }">
            <el-input-number
              v-model="row.current.rear"
              :controls="false"
              :precision="2"
              :disabled="!canEdit"
              size="small"
              class="cell-input"
            />
          </template>
        </el-table-column>
        <el-table-column label="平台目标 · 前悬" width="130" align="center">
          <template #default="{ row }">
            <span class="readonly-value num">{{ fmt(row.platform.front, 2) }}</span>
          </template>
        </el-table-column>
        <el-table-column label="平台目标 · 后悬" width="130" align="center">
          <template #default="{ row }">
            <span class="readonly-value num">{{ fmt(row.platform.rear, 2) }}</span>
          </template>
        </el-table-column>
      </el-table>
    </div>

    <!-- 减震器 -->
    <div class="card">
      <div class="card-head">
        <div>
          <h3 class="card-title">减震器</h3>
          <div class="card-hint">速度和阻尼力两列，行数不固定</div>
        </div>
        <el-button plain :disabled="!canEdit" @click="addDamperRow">添加一行</el-button>
      </div>
      <el-table :data="damperRows" border size="small">
        <el-table-column label="位置" width="120">
          <template #default="{ row }">
            <el-select v-model="row.position" size="small" :disabled="!canEdit">
              <el-option label="前悬" value="front" />
              <el-option label="后悬" value="rear" />
            </el-select>
          </template>
        </el-table-column>
        <el-table-column label="速度 (m/s)" width="160">
          <template #default="{ row }">
            <el-input-number
              v-model="row.speed"
              :controls="false"
              :precision="3"
              :disabled="!canEdit"
              size="small"
              class="cell-input"
            />
          </template>
        </el-table-column>
        <el-table-column label="阻尼力 (N)" width="160">
          <template #default="{ row }">
            <el-input-number
              v-model="row.force"
              :controls="false"
              :precision="1"
              :disabled="!canEdit"
              size="small"
              class="cell-input"
            />
          </template>
        </el-table-column>
        <el-table-column label="操作" width="90" align="right">
          <template #default="{ $index }">
            <el-button link type="danger" size="small" :disabled="!canEdit" @click="removeDamperRow($index)">
              删除
            </el-button>
          </template>
        </el-table-column>
        <template #empty>
          <el-empty description="还没有减震器数据" :image-size="60" />
        </template>
      </el-table>
    </div>

    <el-dialog v-model="compDialog" title="选择竞品车" width="520px">
      <div class="dialog-hint">从已保存的项目里选一个子项目作为竞品车</div>
      <el-select
        v-model="pickProjectId"
        placeholder="选择项目"
        filterable
        style="width: 100%"
        @change="onPickProject"
      >
        <el-option v-for="p in candidateProjects" :key="p.id" :label="p.name" :value="p.id" />
      </el-select>
      <el-select
        v-model="pickSubId"
        placeholder="选择子项目"
        :loading="pickLoading"
        :disabled="!pickProjectId"
        style="width: 100%; margin-top: 12px"
      >
        <el-option
          v-for="s in pickSubs"
          :key="s.id"
          :label="`${s.name}${s.has_target ? '' : '（无目标定义）'}`"
          :value="s.id"
        />
      </el-select>
      <template #footer>
        <el-button @click="compDialog = false">取消</el-button>
        <el-button type="primary" @click="addCompetitor">加入</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<style scoped>
.banner {
  margin-bottom: 16px;
}

.mb12 {
  margin-bottom: 12px;
}

.comp-list {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.comp-tag {
  font-size: 12.5px;
}

.empty-line {
  color: var(--app-text-muted);
  font-size: 12.5px;
}

.dialog-hint {
  font-size: 12.5px;
  color: var(--app-text-muted);
  margin-bottom: 10px;
}

.metric-table :deep(.cell-input) {
  width: 100%;
}

.metric-table :deep(.el-input-number) {
  width: 100%;
}

.metric-table :deep(.el-input__inner) {
  text-align: right;
}

.cell-input {
  width: 100%;
}
</style>
