<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { projectApi } from '../api'
import type { Project } from '../api/types'
import { useWorkspaceStore } from '../stores/projects'

const router = useRouter()
const ws = useWorkspaceStore()

const dialogVisible = ref(false)
const saving = ref(false)
const form = reactive({
  name: '',
  description: '',
  platform_id: null as number | null,
  curb_mass: null as number | null,
  wheelbase: null as number | null,
})

onMounted(() => {
  ws.bootstrap()
})

function openCreate() {
  form.name = ''
  form.description = ''
  form.platform_id = null
  form.curb_mass = null
  form.wheelbase = null
  dialogVisible.value = true
}

async function submitCreate() {
  if (!form.name.trim()) {
    ElMessage.warning('请填写项目名称')
    return
  }
  saving.value = true
  try {
    const created = await projectApi.create({
      name: form.name.trim(),
      description: form.description,
      platform_id: form.platform_id,
      curb_mass: form.curb_mass,
      wheelbase: form.wheelbase,
    })
    await ws.loadProjects()
    dialogVisible.value = false
    ElMessage.success('项目已创建')
    router.push(`/projects/${created.id}`)
  } finally {
    saving.value = false
  }
}

async function remove(project: Project) {
  try {
    await ElMessageBox.confirm(
      `删除「${project.name}」会同时删除它的 ${project.sub_project_count} 个子项目和全部目标定义，且不可恢复。`,
      '确认删除',
      { type: 'warning', confirmButtonText: '删除', cancelButtonText: '取消' },
    )
  } catch {
    return
  }
  await projectApi.remove(project.id)
  await ws.loadProjects()
  ElMessage.success('已删除')
}

function formatTime(value: string) {
  return value ? value.replace('T', ' ').slice(0, 16) : '—'
}
</script>

<template>
  <div class="page">
    <div class="page-head">
      <div>
        <h2 class="page-title">项目总览</h2>
        <div class="page-sub">
          共 {{ ws.projects.length }} 个项目。所有项目都能查看，但只有创建者可以编辑和保存。
        </div>
      </div>
      <el-button type="primary" @click="openCreate">新建项目</el-button>
    </div>

    <div class="card">
      <el-table :data="ws.projects" v-loading="ws.loading" border size="default" row-key="id">
        <el-table-column label="项目名称" min-width="200">
          <template #default="{ row }">
            <el-link type="primary" :underline="false" @click="router.push(`/projects/${row.id}`)">
              {{ row.name }}
            </el-link>
            <el-tag v-if="!row.can_edit" size="small" type="info" effect="plain" class="ml6">只读</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="平台" width="110">
          <template #default="{ row }">{{ row.platform_name || '—' }}</template>
        </el-table-column>
        <el-table-column label="整车质量 (kg)" width="130" align="right">
          <template #default="{ row }"><span class="num">{{ row.curb_mass ?? '—' }}</span></template>
        </el-table-column>
        <el-table-column label="轴距 (mm)" width="120" align="right">
          <template #default="{ row }"><span class="num">{{ row.wheelbase ?? '—' }}</span></template>
        </el-table-column>
        <el-table-column label="子项目" width="90" align="center">
          <template #default="{ row }">{{ row.sub_project_count }}</template>
        </el-table-column>
        <el-table-column prop="owner_name" label="创建者" width="110" />
        <el-table-column label="更新时间" width="150">
          <template #default="{ row }"><span class="num">{{ formatTime(row.updated_at) }}</span></template>
        </el-table-column>
        <el-table-column label="操作" width="150" align="right">
          <template #default="{ row }">
            <el-button link type="primary" size="small" @click="router.push(`/projects/${row.id}`)">
              进入
            </el-button>
            <el-button
              link
              type="danger"
              size="small"
              :disabled="!row.can_edit"
              @click="remove(row)"
            >
              删除
            </el-button>
          </template>
        </el-table-column>
        <template #empty>
          <el-empty description="还没有项目，点右上角新建" :image-size="70" />
        </template>
      </el-table>
    </div>

    <el-dialog v-model="dialogVisible" title="新建项目" width="520px">
      <el-form label-width="110px">
        <el-form-item label="项目名称" required>
          <el-input v-model="form.name" placeholder="例如：A项目" maxlength="128" />
        </el-form-item>
        <el-form-item label="所属平台">
          <el-select v-model="form.platform_id" placeholder="可稍后在开发策划页选择" clearable style="width: 100%">
            <el-option v-for="p in ws.platforms" :key="p.id" :label="p.name" :value="p.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="整车质量">
          <el-input-number v-model="form.curb_mass" :min="0" :controls="false" style="width: 100%" />
          <span class="unit">kg</span>
        </el-form-item>
        <el-form-item label="轴距">
          <el-input-number v-model="form.wheelbase" :min="0" :controls="false" style="width: 100%" />
          <span class="unit">mm</span>
        </el-form-item>
        <el-form-item label="备注">
          <el-input v-model="form.description" type="textarea" :rows="2" maxlength="255" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="submitCreate">创建</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<style scoped>
.ml6 {
  margin-left: 6px;
}

.unit {
  margin-left: 8px;
  color: var(--app-text-muted);
  font-size: 12px;
}
</style>
