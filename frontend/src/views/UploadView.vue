<template>
  <div class="upload-page">
    <el-row :gutter="24">
      <!-- 左侧：文件上传区域 -->
      <el-col :span="14">
        <el-card shadow="hover" class="main-card">
          <template #header>
            <div class="card-header">
              <el-icon :size="20" color="#2563eb"><UploadFilled /></el-icon>
              <span>上传 TSV 文件</span>
            </div>
          </template>

          <el-upload
            ref="uploadRef"
            class="upload-area"
            drag
            :auto-upload="false"
            :limit="1"
            :on-change="handleFileChange"
            :on-remove="handleFileRemove"
            :accept="'.tsv,.txt'"
          >
            <el-icon :size="48" color="#2563eb"><UploadFilled /></el-icon>
            <div class="upload-text">
              <p class="upload-title">将 TSV 文件拖拽到此区域，或点击选择文件</p>
              <p class="upload-hint">支持 .tsv / .txt 格式，单文件上传</p>
            </div>
          </el-upload>

          <!-- 文件已选提示 -->
          <el-alert
            v-if="selectedFile"
            :title="`已选择文件：${selectedFile.name} (${formatSize(selectedFile.size)})`"
            type="info"
            :closable="false"
            show-icon
            style="margin-top: 16px"
          />
        </el-card>
      </el-col>

      <!-- 右侧：元数据表单 -->
      <el-col :span="10">
        <el-card shadow="hover" class="main-card">
          <template #header>
            <div class="card-header">
              <el-icon :size="20" color="#2563eb"><EditPen /></el-icon>
              <span>批次元数据</span>
            </div>
          </template>

          <el-form
            ref="formRef"
            :model="form"
            :rules="rules"
            label-position="top"
            size="large"
          >
            <el-form-item label="表名 / 批次名" prop="table_name">
              <el-input
                v-model="form.table_name"
                placeholder="例如：batch_20240625"
                clearable
              >
                <template #prefix>
                  <el-icon><Ticket /></el-icon>
                </template>
              </el-input>
              <div class="form-hint">用作数据库表名和查询依据，仅支持字母、数字、下划线</div>
            </el-form-item>

            <el-form-item label="项目编号" prop="project_no">
              <el-input
                v-model="form.project_no"
                placeholder="例如：PRJ-KY-001"
                clearable
              >
                <template #prefix>
                  <el-icon><Folder /></el-icon>
                </template>
              </el-input>
            </el-form-item>

            <el-form-item label="基因组名称" prop="genome_name">
              <el-input
                v-model="form.genome_name"
                placeholder="例如：hg38 / GRCh38"
                clearable
              >
                <template #prefix>
                  <el-icon><Collection /></el-icon>
                </template>
              </el-input>
            </el-form-item>

            <el-form-item label="上传日期" prop="upload_date">
              <el-date-picker
                v-model="form.upload_date"
                type="date"
                placeholder="选择日期"
                value-format="YYYY-MM-DD"
                style="width: 100%"
              />
            </el-form-item>

            <el-form-item>
              <el-button
                type="primary"
                :loading="uploading"
                :disabled="!selectedFile"
                @click="handleSubmit"
                style="width: 100%"
                size="large"
              >
                <el-icon v-if="!uploading"><Upload /></el-icon>
                {{ uploading ? '上传中...' : '提交上传' }}
              </el-button>
            </el-form-item>
          </el-form>

          <!-- 上传反馈 -->
          <el-alert
            v-if="resultMsg"
            :title="resultMsg"
            :type="resultType"
            :closable="true"
            show-icon
            @close="resultMsg = ''"
            style="margin-top: 8px"
          />
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup>
import { ref, reactive } from 'vue'
import { ElMessage } from 'element-plus'
import { uploadFile } from '../api/index.js'

const uploadRef = ref(null)
const formRef = ref(null)
const selectedFile = ref(null)
const uploading = ref(false)
const resultMsg = ref('')
const resultType = ref('success')

const form = reactive({
  table_name: '',
  project_no: '',
  genome_name: '',
  upload_date: ''
})

// 表单校验规则
const validateTableName = (_rule, value, callback) => {
  if (!value) {
    callback(new Error('请输入表名/批次名'))
  } else if (!/^[a-zA-Z][a-zA-Z0-9_]*$/.test(value)) {
    callback(new Error('表名必须以字母开头，仅支持字母、数字、下划线'))
  } else {
    callback()
  }
}

const rules = {
  table_name: [
    { required: true, validator: validateTableName, trigger: 'blur' }
  ]
}

function handleFileChange(file) {
  selectedFile.value = file.raw
}

function handleFileRemove() {
  selectedFile.value = null
}

function formatSize(bytes) {
  if (bytes < 1024) return bytes + ' B'
  if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB'
  return (bytes / (1024 * 1024)).toFixed(2) + ' MB'
}

async function handleSubmit() {
  // 表单验证
  const valid = await formRef.value.validate().catch(() => false)
  if (!valid) return

  uploading.value = true
  resultMsg.value = ''

  try {
    const fd = new FormData()
    fd.append('file', selectedFile.value)
    fd.append('table_name', form.table_name)
    fd.append('project_no', form.project_no)
    fd.append('genome_name', form.genome_name)
    fd.append('upload_date', form.upload_date)

    const res = await uploadFile(fd)

    resultType.value = 'success'
    resultMsg.value = `表 "${res.data.table_name}" 创建成功，共导入 ${res.data.row_count} 条记录`
    ElMessage.success('上传成功！')

    // 重置表单
    form.table_name = ''
    form.project_no = ''
    form.genome_name = ''
    form.upload_date = ''
    selectedFile.value = null
    uploadRef.value.clearFiles()
  } catch (err) {
    resultType.value = 'error'
    const detail = err.response?.data?.detail || err.message || '未知错误'
    resultMsg.value = `上传失败：${detail}`
    ElMessage.error(`上传失败：${detail}`)
  } finally {
    uploading.value = false
  }
}
</script>

<style scoped>
.upload-page {
  max-width: 100%;
}

.main-card {
  border-radius: 12px;
  border: none;
  min-height: 400px;
}

.main-card :deep(.el-card__header) {
  padding: 18px 24px;
  border-bottom: 1px solid #e2e8f0;
}

.card-header {
  display: flex;
  align-items: center;
  gap: 10px;
  font-size: 17px;
  font-weight: 600;
  color: #1e293b;
}

/* 上传区域 */
.upload-area :deep(.el-upload-dragger) {
  border: 2px dashed #cbd5e1;
  border-radius: 12px;
  padding: 48px 24px;
  background: #f8fafc;
  transition: all 0.3s;
}

.upload-area :deep(.el-upload-dragger:hover) {
  border-color: #2563eb;
  background: #eff6ff;
}

.upload-text {
  margin-top: 16px;
}

.upload-title {
  font-size: 15px;
  color: #475569;
  margin-bottom: 6px;
}

.upload-hint {
  font-size: 13px;
  color: #94a3b8;
}

/* 表单提示 */
.form-hint {
  font-size: 12px;
  color: #94a3b8;
  margin-top: 2px;
}
</style>