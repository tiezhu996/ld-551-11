import { defineStore } from 'pinia'
import { ref } from 'vue'
import type { QATopic, QATopicDetail, QAUnreadCount } from '@/types/qa'
import request from '@/utils/request'

interface PageResult<T> {
  total: number
  page: number
  size: number
  items: T[]
}

export const useQAStore = defineStore('qa', () => {
  const topics = ref<QATopic[]>([])
  const currentTopic = ref<QATopicDetail | null>(null)
  const total = ref(0)
  const unreadCount = ref(0)
  const loading = ref(false)

  async function fetchTopics(courseId: number, page = 1, size = 20) {
    loading.value = true
    try {
      const data = await request.get<unknown, PageResult<QATopic>>(`/courses/${courseId}/qa/topics`, { params: { page, size } })
      topics.value = data.items
      total.value = data.total
    } finally {
      loading.value = false
    }
  }

  async function fetchTopic(courseId: number, topicId: number) {
    currentTopic.value = await request.get<unknown, QATopicDetail>(`/courses/${courseId}/qa/topics/${topicId}`)
  }

  async function createTopic(courseId: number, payload: { title: string; content: string }) {
    return request.post<unknown, QATopic>(`/courses/${courseId}/qa/topics`, payload)
  }

  async function createReply(courseId: number, topicId: number, content: string) {
    return request.post<unknown, never>(`/courses/${courseId}/qa/topics/${topicId}/replies`, { content })
  }

  async function pinTopic(courseId: number, topicId: number, status: string) {
    return request.patch<unknown, QATopic>(`/courses/${courseId}/qa/topics/${topicId}/pin`, { status })
  }

  async function fetchUnread(courseId: number) {
    const data = await request.get<unknown, QAUnreadCount>(`/courses/${courseId}/qa/unread`)
    unreadCount.value = data.unread_count
  }

  async function markAsRead(courseId: number, topicId: number) {
    await request.post<unknown, never>(`/courses/${courseId}/qa/topics/${topicId}/read`)
  }

  return { topics, currentTopic, total, unreadCount, loading, fetchTopics, fetchTopic, createTopic, createReply, pinTopic, fetchUnread, markAsRead }
})
