/** 上门协调台接口封装：与后端 /api/visit-desk 一一对应。 */
import { request } from './client'
import type { DeskActionResult, DeskView, SupplementBoard } from '@/data/types'

function toQuery(params: Record<string, string | number | undefined>): string {
  const search = new URLSearchParams()
  for (const [key, value] of Object.entries(params)) {
    if (value !== undefined && String(value) !== '') search.set(key, String(value))
  }
  return search.toString()
}

async function postDesk(path: string, params: Record<string, string | number | undefined>): Promise<DeskActionResult> {
  const response = await request(`${path}?${toQuery(params)}`, { method: 'POST' })
  return (await response.json()) as DeskActionResult
}

export async function loadDesk(date: string, slot = ''): Promise<DeskView> {
  const response = await request(`/api/visit-desk?${toQuery({ date, slot })}`)
  if (!response.ok) throw new Error('协调台数据读取失败')
  return (await response.json()) as DeskView
}

export async function loadSupplements(date: string): Promise<SupplementBoard> {
  const response = await request(`/api/visit-desk/supplements?${toQuery({ date })}`)
  if (!response.ok) throw new Error('补洁看板读取失败')
  return (await response.json()) as SupplementBoard
}

export function claimTask(cleanId: number, worker: string): Promise<DeskActionResult> {
  return postDesk('/api/visit-desk/claim', { clean_id: cleanId, worker })
}

export function confirmEntry(cleanId: number, worker: string): Promise<DeskActionResult> {
  return postDesk('/api/visit-desk/confirm-entry', { clean_id: cleanId, worker })
}

export function reassignTask(cleanId: number, newWorker: string, operator: string): Promise<DeskActionResult> {
  return postDesk('/api/visit-desk/reassign', {
    clean_id: cleanId, new_worker: newWorker, operator,
  })
}

export function rescheduleTask(
  cleanId: number,
  newSlot: string,
  receiptNo: string,
  operator: string,
): Promise<DeskActionResult> {
  return postDesk('/api/visit-desk/reschedule', {
    clean_id: cleanId, new_slot: newSlot, receipt_no: receiptNo, operator,
  })
}

export function closeTask(cleanId: number, worker: string, checklist: string): Promise<DeskActionResult> {
  return postDesk('/api/visit-desk/close', { clean_id: cleanId, worker, checklist })
}

export function createSupplementAuth(params: {
  elderId: number
  date: string
  mode: string
  items: string
  worker: string
  morningCleanId?: number
}): Promise<DeskActionResult> {
  return postDesk('/api/visit-desk/supplement-auth', {
    elder_id: params.elderId,
    date: params.date,
    mode: params.mode,
    items: params.items,
    worker: params.worker,
    morning_clean_id: params.morningCleanId,
  })
}

export function bookSupplement(authId: number, slot: string): Promise<DeskActionResult> {
  return postDesk('/api/visit-desk/book-supplement', { auth_id: authId, slot })
}
