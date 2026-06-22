import type { QATopicStatus } from '@/constants/enums'
import type { User } from '@/types/user'

export interface QATopic {
  id: number
  course_id: number
  user_id: number
  title: string
  content: string
  status: QATopicStatus
  reply_count: number
  last_reply_at: string | null
  created_at: string
  updated_at: string
  user?: User
  is_unread?: boolean
}

export interface QAReply {
  id: number
  topic_id: number
  user_id: number
  content: string
  created_at: string
  user?: User
}

export interface QATopicDetail extends QATopic {
  replies: QAReply[]
}

export interface QAUnreadCount {
  course_id: number
  unread_count: number
}
