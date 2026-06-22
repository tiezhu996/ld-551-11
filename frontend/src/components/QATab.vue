<template>
  <div class="qa-tab">
    <div v-if="!viewingTopic" class="qa-list">
      <div class="qa-list-head">
        <h3>课程问答</h3>
        <el-badge v-if="unreadCount > 0" :value="unreadCount" :max="99">
          <el-button size="small" @click="refreshList">刷新</el-button>
        </el-badge>
        <el-button v-if="canPost" type="primary" size="small" @click="showCreateForm = true">我要提问</el-button>
      </div>

      <el-dialog v-model="showCreateForm" title="提问" width="520px" @close="newTitle = ''; newContent = ''">
        <el-form label-position="top">
          <el-form-item label="标题">
            <el-input v-model="newTitle" maxlength="200" />
          </el-form-item>
          <el-form-item label="内容">
            <el-input v-model="newContent" type="textarea" :rows="5" maxlength="2000" />
          </el-form-item>
        </el-form>
        <template #footer>
          <el-button @click="showCreateForm = false">取消</el-button>
          <el-button type="primary" :disabled="!newTitle.trim() || !newContent.trim()" @click="submitTopic">提交</el-button>
        </template>
      </el-dialog>

      <div v-if="topics.length === 0" class="qa-empty">
        <el-empty description="暂无问题，快来提问吧" />
      </div>
      <div v-for="topic in topics" :key="topic.id" class="qa-topic-item" @click="openTopic(topic)">
        <div class="qa-topic-main">
          <div class="qa-topic-title">
            <el-tag v-if="topic.status === 'PINNED'" type="warning" size="small">置顶</el-tag>
            <el-badge v-if="topic.is_unread" is-dot>
              <span>{{ topic.title }}</span>
            </el-badge>
            <span v-else>{{ topic.title }}</span>
          </div>
          <div class="qa-topic-meta">
            <span>{{ topic.user?.name || '学员' }}</span>
            <span>{{ topic.reply_count }} 回复</span>
            <span>{{ formatTime(topic.last_reply_at || topic.created_at) }}</span>
          </div>
        </div>
        <el-button
          v-if="canPin"
          size="small"
          :type="topic.status === 'PINNED' ? 'info' : 'warning'"
          plain
          @click.stop="togglePin(topic)"
        >
          {{ topic.status === 'PINNED' ? '取消置顶' : '置顶' }}
        </el-button>
      </div>

      <el-pagination
        v-if="total > 20"
        layout="prev, pager, next"
        :total="total"
        :page-size="20"
        class="qa-pagination"
        @current-change="(p: number) => fetchTopics(courseId, p)"
      />
    </div>

    <div v-else class="qa-detail">
      <el-button link @click="closeTopic">← 返回列表</el-button>
      <h3>{{ currentTopic?.title }}</h3>
      <div class="qa-topic-content">
        <p class="qa-author">{{ currentTopic?.user?.name || '学员' }} · {{ formatTime(currentTopic?.created_at || '') }}</p>
        <div>{{ currentTopic?.content }}</div>
      </div>

      <el-divider>回复 ({{ currentTopic?.reply_count || 0 }})</el-divider>
      <div v-for="reply in currentTopic?.replies || []" :key="reply.id" class="qa-reply-item">
        <strong>{{ reply.user?.name || '学员' }}</strong>
        <span class="qa-reply-time">{{ formatTime(reply.created_at) }}</span>
        <p>{{ reply.content }}</p>
      </div>
      <el-empty v-if="!currentTopic?.replies?.length" description="暂无回复" />

      <div v-if="canPost" class="qa-reply-form">
        <el-input v-model="replyContent" type="textarea" :rows="3" placeholder="写下你的回复..." maxlength="2000" />
        <el-button type="primary" :disabled="!replyContent.trim()" @click="submitReply">回复</el-button>
      </div>
      <p v-else class="qa-readonly-hint">购买课程后可参与提问和回复</p>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { QATopicStatus, UserRole } from '@/constants/enums'
import { useAuthStore } from '@/stores/authStore'
import { useQAStore } from '@/stores/qaStore'
import type { QATopic } from '@/types/qa'

const props = defineProps<{ courseId: number; isEnrolled: boolean }>()

const auth = useAuthStore()
const qaStore = useQAStore()

const viewingTopic = ref(false)
const showCreateForm = ref(false)
const newTitle = ref('')
const newContent = ref('')
const replyContent = ref('')

const topics = computed(() => qaStore.topics)
const currentTopic = computed(() => qaStore.currentTopic)
const total = computed(() => qaStore.total)
const unreadCount = computed(() => qaStore.unreadCount)

const canPost = computed(() => {
  if (!auth.user) return false
  if (auth.user.role === UserRole.ADMIN || auth.user.role === UserRole.INSTRUCTOR) return true
  return props.isEnrolled
})

const canPin = computed(() => {
  if (!auth.user) return false
  return auth.user.role === UserRole.INSTRUCTOR || auth.user.role === UserRole.ADMIN
})

function formatTime(dt: string) {
  if (!dt) return ''
  return new Date(dt).toLocaleDateString('zh-CN', { month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit' })
}

async function refreshList() {
  await qaStore.fetchTopics(props.courseId)
  await qaStore.fetchUnread(props.courseId)
}

async function fetchTopics(courseId: number, page = 1) {
  await qaStore.fetchTopics(courseId, page)
}

async function openTopic(topic: QATopic) {
  await qaStore.fetchTopic(props.courseId, topic.id)
  if (auth.user) {
    await qaStore.markAsRead(props.courseId, topic.id)
    await qaStore.fetchUnread(props.courseId)
  }
  viewingTopic.value = true
}

function closeTopic() {
  viewingTopic.value = false
  qaStore.fetchTopics(props.courseId)
}

async function submitTopic() {
  try {
    await qaStore.createTopic(props.courseId, { title: newTitle.value, content: newContent.value })
    ElMessage.success('提问成功')
    showCreateForm.value = false
    newTitle.value = ''
    newContent.value = ''
    await qaStore.fetchTopics(props.courseId)
  } catch {
    ElMessage.error('提问失败')
  }
}

async function submitReply() {
  if (!currentTopic.value) return
  try {
    await qaStore.createReply(props.courseId, currentTopic.value.id, replyContent.value)
    ElMessage.success('回复成功')
    replyContent.value = ''
    await qaStore.fetchTopic(props.courseId, currentTopic.value.id)
    await qaStore.markAsRead(props.courseId, currentTopic.value.id)
  } catch {
    ElMessage.error('回复失败')
  }
}

async function togglePin(topic: QATopic) {
  const next = topic.status === QATopicStatus.PINNED ? QATopicStatus.NORMAL : QATopicStatus.PINNED
  try {
    await qaStore.pinTopic(props.courseId, topic.id, next)
    ElMessage.success(next === QATopicStatus.PINNED ? '已置顶' : '已取消置顶')
    await qaStore.fetchTopics(props.courseId)
  } catch {
    ElMessage.error('操作失败')
  }
}

onMounted(() => {
  qaStore.fetchTopics(props.courseId)
  if (auth.user) qaStore.fetchUnread(props.courseId)
})
</script>

<style scoped>
.qa-tab {
  background: #fff;
  border: 1px solid #e5e7eb;
  border-radius: 8px;
  padding: 20px;
}

.qa-list-head {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 16px;
}

.qa-list-head h3 {
  flex: 1;
  margin: 0;
}

.qa-topic-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 12px 0;
  border-bottom: 1px solid #f3f4f6;
  cursor: pointer;
}

.qa-topic-item:hover {
  background: #f9fafb;
}

.qa-topic-title {
  display: flex;
  align-items: center;
  gap: 8px;
  font-weight: 500;
  font-size: 15px;
}

.qa-topic-meta {
  display: flex;
  gap: 12px;
  font-size: 13px;
  color: #6b7280;
  margin-top: 4px;
}

.qa-detail h3 {
  margin: 12px 0 8px;
}

.qa-topic-content {
  background: #f9fafb;
  padding: 14px;
  border-radius: 6px;
  line-height: 1.7;
}

.qa-author {
  font-size: 13px;
  color: #6b7280;
  margin: 0 0 8px;
}

.qa-reply-item {
  padding: 10px 0;
  border-bottom: 1px solid #f3f4f6;
}

.qa-reply-item p {
  margin: 6px 0 0;
  line-height: 1.6;
}

.qa-reply-time {
  font-size: 12px;
  color: #9ca3af;
  margin-left: 8px;
}

.qa-reply-form {
  display: flex;
  flex-direction: column;
  gap: 10px;
  margin-top: 16px;
}

.qa-readonly-hint {
  text-align: center;
  color: #9ca3af;
  font-size: 14px;
  margin-top: 16px;
}

.qa-pagination {
  margin-top: 16px;
  justify-content: center;
}

.qa-empty {
  padding: 32px 0;
}
</style>
