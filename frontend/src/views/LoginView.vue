<script setup lang="ts">
import { reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { useAuthStore } from '../stores/auth'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()

const form = reactive({ username: 'zhangsan', password: '123456' })
const submitting = ref(false)

async function submit() {
  if (!form.username || !form.password) {
    ElMessage.warning('请输入用户名和密码')
    return
  }
  submitting.value = true
  try {
    await auth.login(form.username.trim(), form.password)
    const redirect = route.query.redirect
    router.replace(typeof redirect === 'string' && redirect ? redirect : '/projects')
  } finally {
    submitting.value = false
  }
}
</script>

<template>
  <div class="login-page">
    <div class="login-card">
      <div class="login-head">
        <span class="mark">◎</span>
        <div>
          <h1>项目管理系统</h1>
          <p>登录后可以查看全部项目，只能编辑自己创建的项目</p>
        </div>
      </div>

      <el-form label-position="top" @submit.prevent="submit">
        <el-form-item label="用户名">
          <el-input v-model="form.username" size="large" placeholder="用户名" autocomplete="username" />
        </el-form-item>
        <el-form-item label="密码">
          <el-input
            v-model="form.password"
            type="password"
            size="large"
            placeholder="密码"
            show-password
            autocomplete="current-password"
            @keyup.enter="submit"
          />
        </el-form-item>
        <el-button type="primary" size="large" class="submit" :loading="submitting" @click="submit">
          登录
        </el-button>
      </el-form>

      <div class="demo-tip">
        演示账号：<code>zhangsan</code> / <code>lisi</code> / <code>admin</code>，密码均为
        <code>123456</code>
      </div>
    </div>
  </div>
</template>

<style scoped>
.login-page {
  height: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
  background: var(--app-bg);
}

.login-card {
  width: 380px;
  background: var(--app-surface);
  border: 1px solid var(--app-border);
  border-radius: 14px;
  padding: 28px 30px 22px;
}

.login-head {
  display: flex;
  gap: 12px;
  margin-bottom: 20px;
}

.mark {
  color: #409eff;
  font-size: 20px;
  line-height: 26px;
}

.login-head h1 {
  font-size: 17px;
  font-weight: 500;
  margin: 0 0 4px;
}

.login-head p {
  margin: 0;
  font-size: 12.5px;
  color: var(--app-text-muted);
  line-height: 1.5;
}

.submit {
  width: 100%;
  margin-top: 4px;
}

.demo-tip {
  margin-top: 16px;
  font-size: 12px;
  color: var(--app-text-muted);
  line-height: 1.7;
}

code {
  background: #f2f3f5;
  border-radius: 4px;
  padding: 1px 5px;
  font-size: 11.5px;
}
</style>
