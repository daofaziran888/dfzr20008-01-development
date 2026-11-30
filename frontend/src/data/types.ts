/** 纯前端数据层的公共类型：与全栈版后端返回的结构保持一致，换回后端时页面不用改。 */

export type EntryRow = {
  id: number
  status: string
  pending: boolean
  abnormal: boolean
  [field: string]: string | number | boolean
}

export type ModuleMeta = {
  key: string
  name: string
  entity: string
  desc: string
  fields: string[]
  statuses: string[]
  actions: string[]
  actionTargets: Record<string, string>
  metrics: string[]
}

export type PageResult = {
  items: EntryRow[]
  total: number
  page: number
  size: number
}

export type ActionResult = {
  ok: boolean
  message: string
}

export type OverviewResult = {
  cards: { label: string; value: number }[]
  modules: { name: string; created: number; pending: number; abnormal: number }[]
}

/* ===== 上门协调台 ===== */

export type DeskAppointment = {
  module: string
  模块: string
  id: number
  登记编号: string
  住户: string
  关联老人ID: number
  住址: string
  时段: string
  原时段: string
  入户时段: string
  负责人: string
  接手人: string
  接手状态: string
  入户状态: string
  入户回执: string
  实际入户人: string
  入户时间: string
  清单回传: string
  status: string
}

export type DeskAddressGroup = {
  住址: string
  住户: string
  关联老人ID: number
  即将入户: DeskAppointment[]
  已完成交接: DeskAppointment[]
}

export type DeskView = {
  ok: boolean
  date: string
  slot: string
  addresses: DeskAddressGroup[]
  summary: { 预约总数: number; 即将入户: number; 已完成交接: number }
}

export type DeskReceipt = {
  id: number
  回执编号: string
  任务模块: string
  任务ID: number
  登记编号: string
  领取人: string
  状态: string
  领取时间: string
  入户时间: string
  时段: string
}

export type SupplementAuth = {
  id: number
  关联老人ID: number
  住户: string
  住址: string
  授权日期: string
  授权模式: string
  补洁项目: string
  关联上午单ID: number | null
  指定人员: string
  状态: string
  登记人: string
}

export type SupplementBooking = {
  id: number
  授权ID: number
  住户: string
  住址: string
  关联老人ID: number
  人员: string
  日期: string
  时段: string
  状态: string
  剩余项目: string
  取消原因?: string
}

export type WorkerSlot = {
  id: number
  人员: string
  日期: string
  时段: string
  状态: string
}

export type SupplementBoard = {
  ok: boolean
  date: string
  auths: SupplementAuth[]
  bookings: SupplementBooking[]
  slots: WorkerSlot[]
}

export type SettleResult = {
  授权ID: number
  住户: string
  结果: string
  剩余项目: string[]
  时段?: string
  原因?: string
}

export type DeskActionResult = {
  ok: boolean
  message: string
  entry?: EntryRow
  receipt?: DeskReceipt
  booking?: SupplementBooking
  auth?: SupplementAuth
  voided_receipt?: string
  已入户?: boolean
  原时段?: string
  新时段?: string
  核减结果?: SettleResult[]
}
