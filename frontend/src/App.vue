<template>
  <div id="app">
    <el-container>
      <!-- 顶部导航栏（登录页隐藏） -->
      <el-header v-if="!isLoginPage" class="app-header">
        <div class="header-left">
          <h1 class="app-title">
            <el-icon :size="24"><Monitor /></el-icon>
            AlignBord
          </h1>
        </div>
        <div style="display:flex;align-items:center;gap:0">
          <el-menu
            :default-active="activeMenu"
            mode="horizontal"
            router
            class="nav-menu"
          >
            <el-menu-item index="/upload">
              <el-icon><Upload /></el-icon>
              <span>上传测序结果</span>
            </el-menu-item>
            <el-menu-item index="/query">
              <el-icon><Search /></el-icon>
              <span>查询批次数据</span>
            </el-menu-item>
          </el-menu>
          <div class="user-area">
            <el-dropdown trigger="click" @command="handleCmd">
              <span class="user-btn">
                <el-icon :size="18"><User /></el-icon>
                {{ username }}
                <el-icon><ArrowDown /></el-icon>
              </span>
              <template #dropdown>
                <el-dropdown-menu>
                  <el-dropdown-item command="users" divided>
                    <el-icon><Setting /></el-icon>用户管理
                  </el-dropdown-item>
                  <el-dropdown-item command="logout" divided>
                    <el-icon><SwitchButton /></el-icon>退出登录
                  </el-dropdown-item>
                </el-dropdown-menu>
              </template>
            </el-dropdown>
          </div>
        </div>
      </el-header>

      <!-- 主内容区域 -->
      <el-main class="app-main">
        <router-view />
      </el-main>

      <!-- 底部 -->
      <el-footer class="app-footer">
        <span>AlignBord © 2024 — 测序数据分析平台</span>
      </el-footer>
    </el-container>
  </div>
</template>

<script setup>
import { computed, ref, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ArrowDown } from '@element-plus/icons-vue'
import { ElMessageBox, ElMessage } from 'element-plus'

const route = useRoute()
const router = useRouter()
const activeMenu = computed(() => route.path)
const isLoginPage = computed(() => route.path === '/login')
const username = ref(localStorage.getItem('alignbord_username') || '用户')

onMounted(() => {
  const stored = localStorage.getItem('alignbord_username')
  if (stored) username.value = stored
})

function handleCmd(cmd) {
  if (cmd === 'logout') {
    localStorage.removeItem('alignbord_token')
    localStorage.removeItem('alignbord_username')
    router.push('/login')
    ElMessage.success('已退出登录')
  } else if (cmd === 'users') {
    router.push('/users')
  }
}
</script>

<style>
* {
  margin: 0;
  padding: 0;
  box-sizing: border-box;
}

body {
  font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif;
  background: #f0f2f5;
  min-height: 100vh;
}

#app {
  min-height: 100vh;
}

.app-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  background: linear-gradient(135deg, #1a365d 0%, #2563eb 100%) !important;
  padding: 0 32px !important;
  height: 64px !important;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.15);
}

.app-title {
  font-size: 20px;
  font-weight: 600;
  color: #ffffff;
  display: flex;
  align-items: center;
  gap: 10px;
  white-space: nowrap;
}

.nav-menu {
  background: transparent !important;
  border-bottom: none !important;
}

.nav-menu .el-menu-item {
  color: rgba(255, 255, 255, 0.85) !important;
  border-bottom: 2px solid transparent !important;
  font-size: 15px;
  transition: all 0.3s;
}

.nav-menu .el-menu-item:hover {
  color: #ffffff !important;
  background: rgba(255, 255, 255, 0.1) !important;
}

.nav-menu .el-menu-item.is-active {
  color: #ffffff !important;
  border-bottom-color: #60a5fa !important;
  font-weight: 600;
}

.app-main {
  max-width: 1400px;
  margin: 24px auto;
  padding: 0 32px;
  min-height: calc(100vh - 124px);
}

.app-footer {
  text-align: center;
  color: #94a3b8;
  font-size: 13px;
  padding: 16px 0;
  height: 60px !important;
}

.user-area {
  margin-left: 16px;
  padding-left: 16px;
  border-left: 1px solid rgba(255,255,255,0.2);
}

.user-btn {
  color: rgba(255,255,255,0.85);
  cursor: pointer;
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 14px;
  padding: 4px 8px;
  border-radius: 6px;
  transition: background 0.2s;
}

.user-btn:hover {
  background: rgba(255,255,255,0.1);
  color: #fff;
}
</style>
