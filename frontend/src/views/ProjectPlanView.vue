<script setup lang="ts">
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { projectApi, subProjectApi } from '../api'
import type { Project, SubProject } from '../api/types'
import { useWorkspaceStore } from '../stores/projects'

const props = defineProps<{ id: string }>()
const projectId = computed(() => Number(props.id))
const router = useRouter()
const ws = useWorkspaceStore()

const project = ref<Project | null>(null)
const subProjects = ref<SubProject[]>([])
const loading = ref(false)
const savingPlan = ref(false)

const plan = reactive({
  curb_mass: null as number | null,
  wheelbase: null as number | null,
  platform_id: null as number | null,
})

const canEdit = computed(() => project.value?.can_edit ?? false)

type NodeMode = 'none' | 'date' | 'na'

const subDialog = ref(false)
const subSaving = ref(false)
const editingId = ref<number | null>(null)
const subForm = reactive({
  name: '',
  front_suspension: '',
  rear_suspension: '',
  n_mode: 'none' as NodeMode,
  n_date: '' as string,
  b_mode: 'none' as NodeMode,
  b_date: '' as string,
})

async function load() {
  loading.value = true
  try {
    project.value = await projectApi.get(projectId.value)
    subProjects.value = await projectApi.listSubs(projectId.value)
    plan.curb_mass = project.value.curb_mass
    plan.wheelbase = project.value.wheelbase
    plan.platform_id = project.value.platform_id
  } finally {
    loading.value = false
  }
}

onMounted(() => {
  ws.bootstrap()
  load()
})

watch(projectId, load)

async function savePlan() {
  savingPlan.value = true
  try {
    project.value = await projectApi.update(projectId.value, {
      curb_mass: plan.curb_mass,
      wheelbase: plan.wheelbase,
      platform_id: plan.platform_id,
    })
    await ws.loadProjects()
    ElMessage.success('开发策划已保存')
  } finally {
    savingPlan.value = false
  }
}

function openCreateSub() {
  editingId.value = null
  subForm.name = ''
  subForm.front_suspension = ''
  subForm.rear_suspension = ''
  subForm.n_mode = 'none'
  subForm.n_date = ''
  subForm.b_mode = 'none'
  subForm.b_date = ''
  subDialog.value = true
}

function openEditSub(sub: SubProject) {
  editingId.value = sub.id
  subForm.name = sub.name
  subForm.front_suspension = sub.front_suspension
  subForm.rear_suspension = sub.rear_suspension
  subForm.n_mode = sub.n_node_date ? 'date' : sub.n_node_na ? 'na' : 'none'
  subForm.n_date = sub.n_node_date || ''
  subForm.b_mode = sub.b_node_date ? 'date' : sub.b_node_na ? 'na' : 'none'
  subForm.b_date = sub.b_node_date || ''
  subDialog.value = true
}

function nodePayload(mode: NodeMode, date: string) {
  return mode === 'date'
    ? { date: date || null, na: false }
    : { date: null, na: mode === 'na' }
}

async function submitSub() {
  if (!subForm.name.trim()) {
    ElMessage.warning('请填写子项目名称')
    return
  }
  if (subForm.n_mode === 'date' && !subForm.n_date) {
    ElMessage.warning('N 版节点选了日期但没填')
    return
  }
  if (subForm.b_mode === 'date' && !subForm.b_date) {
    ElMessage.warning('B 版节点选了日期但没填')
    return
  }

  const n = nodePayload(subForm.n_mode, subForm.n_date)
  const b = nodePayload(subForm.b_mode, subForm.b_date)
  const payload = {
    name: subForm.name.trim(),
    front_suspension: subForm.front_suspension,
    rear_suspension: subForm.rear_suspension,
    n_node_date: n.date,
    n_node_na: n.na,
    b_node_date: b.date,
    b_node_na: b.na,
  }

  subSaving.value = true
  try {
    if (editingId.value === null) {
      await projectApi.createSub(projectId.value, payload)
      ElMessage.success('子项目已添加')
    } else {
      await subProjectApi.update(editingId.value, payload)
      ElMessage.success('子项目已保存')
    }
    subDialog.value = false
    await load()
    await ws.loadProjects()
  } finally {
    subSaving.value = false
  }
}

async function removeSub(sub: SubProject) {
  try {
    await ElMessageBox.confirm(`删除子项目「${sub.name}」及其目标定义？`, '确认删除', {
      type: 'warning',
      confirmButtonText: '删除',
      cancelButtonText: '取消',
    })
  } catch {
    return
  }
  await subProjectApi.remove(sub.id)
  await load()
  await ws.loadProjects()
  ElMessage.success('已删除')
}

function nodeText(date: string | null, na: boolean) {
  if (date) return date
  if (na) return '无'
  return '未填'
}

function nodeClass(date: string | null, na: boolean) {
  if (date) return 'node-date'
  if (na) return 'node-na'
  return 'node-empty'
}

function openTarget(sub: SubProject) {
  router.push(`/projects/${projectId.value}/sub/${sub.id}`)
}
</script>

<template>
  <div class="page" v-loading="loading">
    <div class="page-head">
      <div>
        <el-button link @click="router.push('/projects')">← 项目总览</el-button>
        <h2 class="page-title">{{ project?.name || '加载中…' }}</h2>
        <div class="page-sub">
          创建者 {{ project?.owner_name }} · 平台 {{ project?.platform_name || '未选' }}
          <el-tag v-if="project && !project.can_edit" size="small" type="info" effect="plain" class="ml6">
            只读：只有创建者可以修改
          </el-tag>
        </div>
      </div>
    </div>

    <div class="card">
      <div class="card-head">
        <div>
          <h3 class="card-title">开发策划</h3>
          <div class="card-hint">这里的整车质量和轴距会被目标定义页只读引用</div>
        </div>
        <el-button type="primary" :disabled="!canEdit" :loading="savingPlan" @click="savePlan">
          保存
        </el-button>
      </div>

      <el-form label-width="110px" :disabled="!canEdit">
        <div class="form-grid">
          <el-form-item label="整车质量 (kg)">
            <el-input-number
              v-model="plan.curb_mass"
              :min="0"
              :controls="false"
              :disabled="!canEdit"
              style="width: 100%"
            />
          </el-form-item>
          <el-form-item label="轴距 (mm)">
            <el-input-number
              v-model="plan.wheelbase"
              :min="0"
              :controls="false"
              :disabled="!canEdit"
              style="width: 100%"
            />
          </el-form-item>
          <el-form-item label="平台">
            <el-select
              v-model="plan.platform_id"
              clearable
              placeholder="选择平台"
              :disabled="!canEdit"
              style="width: 100%"
            >
              <el-option v-for="p in ws.platforms" :key="p.id" :label="p.name" :value="p.id" />
            </el-select>
          </el-form-item>
        </div>
      </el-form>
    </div>

    <div class="card">
      <div class="card-head">
        <div>
          <h3 class="card-title">子项目</h3>
          <div class="card-hint">N 版或 B 版节点任一个填了日期，才会出现「目标定义」页</div>
        </div>
        <el-button type="primary" plain :disabled="!canEdit" @click="openCreateSub">新增子项目</el-button>
      </div>

      <el-table :data="subProjects" border size="default" row-key="id">
        <el-table-column prop="name" label="子项目" min-width="160" />
        <el-table-column label="前悬架类型" width="130">
          <template #default="{ row }">{{ row.front_suspension || '—' }}</template>
        </el-table-column>
        <el-table-column label="后悬架类型" width="130">
          <template #default="{ row }">{{ row.rear_suspension || '—' }}</template>
        </el-table-column>
        <el-table-column label="N 版节点" width="130">
          <template #default="{ row }">
            <span :class="nodeClass(row.n_node_date, row.n_node_na)">
              {{ nodeText(row.n_node_date, row.n_node_na) }}
            </span>
          </template>
        </el-table-column>
        <el-table-column label="B 版节点" width="130">
          <template #default="{ row }">
            <span :class="nodeClass(row.b_node_date, row.b_node_na)">
              {{ nodeText(row.b_node_date, row.b_node_na) }}
            </span>
          </template>
        </el-table-column>
        <el-table-column label="目标定义" width="110" align="center">
          <template #default="{ row }">
            <el-button
              v-if="row.has_target"
              link
              type="primary"
              size="small"
              @click="openTarget(row)"
            >
              填写
            </el-button>
            <el-tooltip v-else content="N / B 节点都未排期，无需目标定义" placement="top">
              <span class="disabled-link">未启用</span>
            </el-tooltip>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="130" align="right">
          <template #default="{ row }">
            <el-button link type="primary" size="small" :disabled="!canEdit" @click="openEditSub(row)">
              编辑
            </el-button>
            <el-button link type="danger" size="small" :disabled="!canEdit" @click="removeSub(row)">
              删除
            </el-button>
          </template>
        </el-table-column>
        <template #empty>
          <el-empty description="还没有子项目" :image-size="70" />
        </template>
      </el-table>
    </div>

    <el-dialog
      v-model="subDialog"
      :title="editingId === null ? '新增子项目' : '编辑子项目'"
      width="560px"
    >
      <el-form label-width="100px">
        <el-form-item label="子项目名称" required>
          <el-input v-model="subForm.name" placeholder="例如：A-前悬架优化" maxlength="128" />
        </el-form-item>
        <el-form-item label="前悬架类型">
          <el-input v-model="subForm.front_suspension" placeholder="例如：麦弗逊" maxlength="64" />
        </el-form-item>
        <el-form-item label="后悬架类型">
          <el-input v-model="subForm.rear_suspension" placeholder="例如：多连杆" maxlength="64" />
        </el-form-item>

        <el-form-item label="N 版节点">
          <div class="node-editor">
            <el-radio-group v-model="subForm.n_mode" size="small">
              <el-radio-button value="none">未填</el-radio-button>
              <el-radio-button value="date">填时间</el-radio-button>
              <el-radio-button value="na">无</el-radio-button>
            </el-radio-group>
            <el-date-picker
              v-if="subForm.n_mode === 'date'"
              v-model="subForm.n_date"
              type="date"
              value-format="YYYY-MM-DD"
              placeholder="选择日期"
              style="width: 160px"
            />
          </div>
        </el-form-item>

        <el-form-item label="B 版节点">
          <div class="node-editor">
            <el-radio-group v-model="subForm.b_mode" size="small">
              <el-radio-button value="none">未填</el-radio-button>
              <el-radio-button value="date">填时间</el-radio-button>
              <el-radio-button value="na">无</el-radio-button>
            </el-radio-group>
            <el-date-picker
              v-if="subForm.b_mode === 'date'"
              v-model="subForm.b_date"
              type="date"
              value-format="YYYY-MM-DD"
              placeholder="选择日期"
              style="width: 160px"
            />
          </div>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="subDialog = false">取消</el-button>
        <el-button type="primary" :loading="subSaving" @click="submitSub">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<style scoped>
.ml6 {
  margin-left: 6px;
}

.node-date {
  color: #2f6fd0;
  font-variant-numeric: tabular-nums;
}

.node-na {
  color: var(--app-text-muted);
}

.node-empty {
  color: #c4c8cd;
}

.disabled-link {
  color: #c4c8cd;
  font-size: 12px;
}

.node-editor {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
}
</style>
