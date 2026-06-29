<template>
  <div class="users-page">
    <el-row :gutter="24">
      <el-col :span="14">
        <el-card shadow="hover" class="card">
          <template #header>
            <div class="card-header">
              <el-icon :size="20" color="#2563eb"><UserFilled /></el-icon>
              <span>用户列表</span>
            </div>
          </template>
          <el-table :data="users" border stripe style="width:100%">
            <el-table-column prop="id" label="ID" width="60" />
            <el-table-column prop="username" label="用户名" min-width="150" />
            <el-table-column prop="role" label="角色" width="100">
              <template #default="{ row }">
                <el-tag :type="row.role === 'admin' ? 'danger' : 'primary'">{{ row.role }}</el-tag>
              </template>
            </el-table-column>
          </el-table>
        </el-card>
      </el-col>
      <el-col :span="10">
        <el-card shadow="hover" class="card">
          <template #header>
            <div class="card-header">
              <el-icon :size="20" color="#2563eb"><Plus /></el-icon>
              <span>添加用户</span>
            </div>
          </template>
          <el-form ref="formRef" :model="form" :rules="rules" label-position="top" size="large">
            <el-form-item label="用户名" prop="username">
              <el-input v-model="form.username" placeholder="登录用用户名" />
            </el-form-item>
            <el-form-item label="密码" prop="password">
              <el-input v-model="form.password" type="password" placeholder="至少 4 位" show-password />
            </el-form-item>
            <el-form-item label="角色">
              <el-radio-group v-model="form.role">
                <el-radio value="user">普通用户</el-radio>
                <el-radio value="admin">管理员</el-radio>
              </el-radio-group>
            </el-form-item>
            <el-form-item>
              <el-button type="primary" style="width:100%" :loading="adding" @click="handleAdd">添加用户</el-button>
            </el-form-item>
          </el-form>
          <el-alert v-if="msg" :title="msg" :type="msgType" show-icon :closable="true" @close="msg=''" />
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { listUsers, createUser } from '../api/index.js'

const formRef = ref(null)
const users = ref([])
const adding = ref(false)
const msg = ref('')
const msgType = ref('success')

const form = reactive({ username: '', password: '', role: 'user' })
const rules = {
  username: [{ required: true, message: '请输入用户名', trigger: 'blur' }],
  password: [{ required: true, message: '请输入密码', trigger: 'blur' }, { min: 4, message: '至少 4 位', trigger: 'blur' }]
}

onMounted(() => loadUsers())

async function loadUsers() {
  try { const res = await listUsers(); users.value = res.data } catch { /* 仅管理员可查看 */ }
}

async function handleAdd() {
  const valid = await formRef.value.validate().catch(() => false)
  if (!valid) return
  adding.value = true
  try {
    await createUser(form.username, form.password, form.role)
    msgType.value = 'success'; msg.value = `用户 "${form.username}" 创建成功`
    form.username = ''; form.password = ''; form.role = 'user'
    loadUsers()
  } catch (err) {
    msgType.value = 'error'; msg.value = err.response?.data?.detail || '创建失败'
  } finally { adding.value = false }
}
</script>

<style scoped>
.users-page { max-width: 100%; }
.card { border-radius: 12px; border: none; min-height: 300px; }
.card :deep(.el-card__header) { padding: 18px 24px; border-bottom: 1px solid #e2e8f0; }
.card-header { display: flex; align-items: center; gap: 10px; font-size: 17px; font-weight: 600; color: #1e293b; }
</style>
