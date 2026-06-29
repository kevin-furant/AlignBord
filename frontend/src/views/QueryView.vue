<template>
  <div class="query-page">
    <!-- 搜索栏 -->
    <el-card shadow="hover" class="search-card">
      <div class="search-bar">
        <div class="search-label">
          <el-icon :size="18" color="#2563eb"><Search /></el-icon>
          <span>搜索方式：</span>
        </div>
        <el-radio-group v-model="searchMode" size="large">
          <el-radio-button value="batch">
            <el-icon><Document /></el-icon> 按批次名
          </el-radio-button>
          <el-radio-button value="genome">
            <el-icon><Collection /></el-icon> 按基因组名称
          </el-radio-button>
        </el-radio-group>
        <el-input
          v-model="searchInput"
          :placeholder="searchMode === 'batch' ? '输入表名/批次名，例如：batch_20240625' : '输入基因组名称，例如：hg38'"
          size="large"
          clearable
          @keyup.enter="handleSearch"
          style="width: 480px"
        >
          <template #prefix>
            <el-icon><Search /></el-icon>
          </template>
        </el-input>
        <el-button
          type="primary"
          size="large"
          :loading="searching"
          @click="handleSearch"
        >
          搜索
        </el-button>
      </div>
    </el-card>

    <!-- 未搜索 -->
    <div v-if="!searched && !searching" class="placeholder-area">
      <el-empty :description="searchMode === 'batch' ? '输入批次名进行查询' : '输入基因组名称进行查询'" :image-size="120" />
    </div>

    <div v-if="searching" class="loading-area">
      <el-skeleton :rows="3" animated />
    </div>

    <!-- 未找到 -->
    <el-card v-if="searched && !found && !searching" shadow="hover" class="result-card">
      <el-result
        icon="warning"
        title="未找到数据"
        :sub-title="notFoundMsg"
      >
        <template #extra>
          <el-button type="primary" @click="resetSearch">重新搜索</el-button>
        </template>
      </el-result>
    </el-card>

    <!-- 结果：基因组查询 → 批次列表 -->
    <div v-if="searched && found && searchMode === 'genome' && !searching">
      <el-card shadow="hover" class="meta-card">
        <template #header>
          <div class="meta-header">
            <el-icon :size="18" color="#2563eb"><Collection /></el-icon>
            <span>基因组：{{ genomeResult.genome_name }}</span>
            <el-tag style="margin-left:12px">{{ genomeResult.batch_count }} 个批次</el-tag>
            <el-tag v-if="genomeResult.combined" type="success" style="margin-left:8px">已合并</el-tag>
            <el-tag v-else type="warning" style="margin-left:8px">列不一致，无法合并</el-tag>
          </div>
        </template>
        <el-table :data="genomeResult.batches" border stripe style="width:100%">
          <el-table-column prop="table_name" label="批次名" min-width="200" />
          <el-table-column prop="project_no" label="项目编号" min-width="150" />
          <el-table-column prop="upload_date" label="上传日期" min-width="120" />
          <el-table-column prop="row_count" label="记录数" min-width="100" />
          <el-table-column label="操作" min-width="120">
            <template #default="{ row }">
              <el-button size="small" type="primary" @click="jumpToBatch(row.table_name)">查看详情</el-button>
            </template>
          </el-table-column>
        </el-table>
      </el-card>

      <!-- 合并数据（列一致时） -->
      <el-card v-if="genomeResult.combined" shadow="hover" class="data-card">
        <template #header>
          <div class="data-header">
            <span><el-icon :size="18"><Grid /></el-icon> 合并数据</span>
            <el-tag>共 {{ genomeTotal }} 条记录</el-tag>
          </div>
        </template>
        <el-table :data="genomeData" border stripe style="width:100%" :max-height="500">
          <el-table-column v-for="col in genomeColumns" :key="col" :prop="col" :label="col" :min-width="140" :show-overflow-tooltip="true" />
        </el-table>
        <div class="pagination-wrap">
          <el-pagination v-model:current-page="genomePage" v-model:page-size="genomeSize" :page-sizes="[10,20,50,100]" :total="genomeTotal" layout="total, sizes, prev, pager, next, jumper" background @size-change="handleGenomePage" @current-change="handleGenomePage" />
        </div>
      </el-card>
    </div>

    <!-- 结果：批次名查询（原有） -->
    <div v-if="searched && found && searchMode === 'batch' && !searching">
      <el-card shadow="hover" class="meta-card">
        <template #header>
          <div class="meta-header">
            <el-icon :size="18" color="#2563eb"><InfoFilled /></el-icon>
            <span>批次元数据</span>
          </div>
        </template>
        <el-descriptions :column="4" border size="large">
          <el-descriptions-item label="表名/批次名" label-align="right">
            <el-tag type="primary">{{ metadata.table_name }}</el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="项目编号" label-align="right">{{ metadata.project_no || '-' }}</el-descriptions-item>
          <el-descriptions-item label="基因组名称" label-align="right">
            <el-tag type="success">{{ metadata.genome_name || '-' }}</el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="上传日期" label-align="right">{{ metadata.upload_date || '-' }}</el-descriptions-item>
          <el-descriptions-item label="数据条数" label-align="right"><el-tag>{{ metadata.row_count }}</el-tag></el-descriptions-item>
          <el-descriptions-item label="创建时间" label-align="right" :span="3">{{ metadata.created_at || '-' }}</el-descriptions-item>
        </el-descriptions>
      </el-card>

      <el-card shadow="hover" class="data-card">
        <template #header>
          <div class="data-header">
            <div class="data-header-left">
              <el-icon :size="18" color="#2563eb"><Grid /></el-icon>
              <span>测序结果数据</span>
            </div>
            <div class="data-header-right">
              <el-tag>共 {{ total }} 条记录</el-tag>
              <el-button size="small" @click="handleExport" :loading="exporting">
                <el-icon><Download /></el-icon>导出 TSV
              </el-button>
            </div>
          </div>
        </template>
        <el-table :data="tableData" border stripe style="width:100%" :max-height="500" v-loading="loading">
          <el-table-column v-for="col in columns" :key="col" :prop="col" :label="col" :min-width="140" :show-overflow-tooltip="true" :sortable="isNumericCol(col) ? 'custom' : false" />
        </el-table>
        <div class="pagination-wrap">
          <el-pagination v-model:current-page="currentPage" v-model:page-size="pageSize" :page-sizes="[10,20,50,100]" :total="total" layout="total, sizes, prev, pager, next, jumper" background @size-change="handleSearch" @current-change="handleSearch" />
        </div>
      </el-card>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { queryTable, exportTable, queryByGenome } from '../api/index.js'

const router = useRouter()

const searchMode = ref('batch')
const searchInput = ref('')
const searching = ref(false)
const loading = ref(false)
const exporting = ref(false)
const searched = ref(false)
const found = ref(false)
const notFoundMsg = ref('')

// 批次名查询
const metadata = ref({})
const tableData = ref([])
const columns = ref([])
const total = ref(0)
const currentPage = ref(1)
const pageSize = ref(20)

// 基因组查询
const genomeResult = ref({ batches: [] })
const genomeData = ref([])
const genomeColumns = ref([])
const genomeTotal = ref(0)
const genomePage = ref(1)
const genomeSize = ref(20)

async function handleSearch() {
  const keyword = searchInput.value.trim()
  if (!keyword) {
    ElMessage.warning('请输入搜索关键词')
    return
  }

  searching.value = true
  searched.value = false
  found.value = false

  try {
    if (searchMode.value === 'batch') {
      const res = await queryTable(keyword, currentPage.value, pageSize.value)
      metadata.value = res.data.metadata
      columns.value = res.data.columns || []
      tableData.value = res.data.data || []
      total.value = res.data.total || 0
      found.value = true
      searched.value = true
      ElMessage.success(`查到批次 "${keyword}"，共 ${total.value} 条记录`)
    } else {
      const res = await queryByGenome(keyword, genomePage.value, genomeSize.value)
      genomeResult.value = res.data
      genomeData.value = res.data.data || []
      genomeColumns.value = res.data.columns || []
      genomeTotal.value = res.data.total || 0
      found.value = true
      searched.value = true
      const summary = res.data.combined
        ? `基因组 "${keyword}"：${res.data.batch_count} 个批次，已合并展示`
        : `基因组 "${keyword}"：${res.data.batch_count} 个批次（列不一致，未合并）`
      ElMessage.success(summary)
    }
  } catch (err) {
    searched.value = true
    found.value = false
    const detail = err.response?.data?.detail || '查询失败'
    notFoundMsg.value = detail
    if (err.response?.status === 404) {
      ElMessage.warning(detail)
    } else {
      ElMessage.error(detail)
    }
  } finally {
    searching.value = false
  }
}

function handleGenomePage() {
  handleSearch()
}

function jumpToBatch(tableName) {
  searchMode.value = 'batch'
  searchInput.value = tableName
  resetSearch()
  setTimeout(() => handleSearch(), 100)
}

async function handleExport() {
  exporting.value = true
  try {
    const res = await exportTable(searchInput.value.trim())
    const url = window.URL.createObjectURL(new Blob([res.data]))
    const link = document.createElement('a')
    link.href = url
    link.download = `${searchInput.value}.tsv`
    document.body.appendChild(link)
    link.click()
    document.body.removeChild(link)
    window.URL.revokeObjectURL(url)
    ElMessage.success('导出成功')
  } catch {
    ElMessage.error('导出失败')
  } finally {
    exporting.value = false
  }
}

function resetSearch() {
  searched.value = false
  found.value = false
}

function isNumericCol(col) {
  const numericKeywords = ['reads', 'bases', 'bp', 'rate', 'depth', 'coverage', 'clean', 'mapped', 'mismatch']
  return numericKeywords.some(kw => col.toLowerCase().includes(kw))
}
</script>

<style scoped>
.query-page { max-width: 100%; }
.search-card { border-radius: 12px; border: none; margin-bottom: 20px; }
.search-card :deep(.el-card__body) { padding: 20px 24px; }
.search-bar { display: flex; align-items: center; gap: 16px; flex-wrap: wrap; }
.search-label { display: flex; align-items: center; gap: 8px; font-size: 16px; font-weight: 600; color: #1e293b; white-space: nowrap; }
.placeholder-area, .loading-area { margin-top: 60px; text-align: center; }
.meta-card, .data-card, .result-card { border-radius: 12px; border: none; margin-bottom: 20px; }
.meta-card :deep(.el-card__header), .data-card :deep(.el-card__header) { padding: 14px 24px; border-bottom: 1px solid #e2e8f0; }
.meta-header, .data-header { display: flex; align-items: center; gap: 8px; font-size: 16px; font-weight: 600; color: #1e293b; }
.data-header { justify-content: space-between; }
.data-header-left { display: flex; align-items: center; gap: 8px; font-size: 16px; font-weight: 600; color: #1e293b; }
.data-header-right { display: flex; align-items: center; gap: 12px; }
.pagination-wrap { margin-top: 20px; display: flex; justify-content: center; }
</style>
