<template>
  <section class="page" data-module="visit-desk">
    <header class="page-head">
      <div>
        <h2>上门协调台</h2>
        <p class="page-desc">
          按住址呈现当天预约，分列即将入户和已经完成交接的住户；清洁员在此领取任务、确认入户并拿到入户回执。
        </p>
      </div>
    </header>

    <form class="filter-bar" @submit.prevent="reload">
      <label class="filter-item">
        <span>协调日期</span>
        <input v-model="date" data-testid="desk-date" type="date" />
      </label>
      <label class="filter-item">
        <span>时段回查</span>
        <input v-model="slotQuery" data-testid="desk-slot" placeholder="按当前或原时段回查，如 08:00-10:00" />
      </label>
      <label class="filter-item">
        <span>当前操作人</span>
        <input v-model="operator" data-testid="desk-operator" placeholder="领取/确认/收尾用的名字" />
      </label>
      <button class="btn" data-testid="desk-query" type="submit">查询</button>
    </form>

    <div class="stat-row">
      <article class="stat-card">
        <span class="stat-label">当天预约</span>
        <strong class="stat-value">{{ summary.预约总数 ?? 0 }}</strong>
      </article>
      <article class="stat-card">
        <span class="stat-label">即将入户</span>
        <strong class="stat-value">{{ summary.即将入户 ?? 0 }}</strong>
      </article>
      <article class="stat-card">
        <span class="stat-label">已完成交接</span>
        <strong class="stat-value">{{ summary.已完成交接 ?? 0 }}</strong>
      </article>
      <article class="stat-card">
        <span class="stat-label">补洁授权</span>
        <strong class="stat-value">{{ board.auths.length }}</strong>
      </article>
    </div>

    <p v-if="message" class="desk-message" data-testid="desk-message">{{ message }}</p>
    <p v-if="errorMessage" class="error-text" data-testid="desk-error">{{ errorMessage }}</p>

    <article v-for="group in addresses" :key="group.住址" class="desk-group" :data-testid="`desk-group-${group.关联老人ID}`">
      <header class="desk-group-head">
        <strong>{{ group.住户 }}</strong>
        <span class="desk-addr">{{ group.住址 }}</span>
      </header>

      <div class="desk-columns">
        <section class="desk-column">
          <h3>即将入户（{{ group.即将入户.length }}）</h3>
          <ul class="desk-list">
            <li v-for="appt in group.即将入户" :key="`${appt.module}-${appt.id}`" class="desk-item">
              <div class="desk-item-head">
                <span class="desk-badge" :data-module="appt.module">{{ appt.模块 }}</span>
                <strong>{{ appt.登记编号 }}</strong>
                <span>{{ slotText(appt) }}</span>
                <span class="desk-muted">负责人 {{ appt.负责人 }}</span>
              </div>
              <div class="desk-item-meta">
                <span v-if="appt.接手人">接手人 {{ appt.接手人 }}（{{ appt.接手状态 }}）</span>
                <span v-if="appt.入户回执">回执 {{ appt.入户回执 }}</span>
              </div>
              <div v-if="appt.module === 'house_clean'" class="desk-item-actions">
                <button
                  v-if="canClaim(appt)"
                  class="link"
                  type="button"
                  :data-testid="`claim-${appt.id}`"
                  @click="doClaim(appt)"
                >领取任务</button>
                <button
                  v-if="appt.接手状态 === '接手待确认'"
                  class="link"
                  type="button"
                  :data-testid="`confirm-${appt.id}`"
                  @click="doConfirm(appt)"
                >确认入户</button>
                <span class="desk-inline">
                  <input v-model="forms[`reassign-${appt.id}`]" placeholder="改派给" :data-testid="`reassign-input-${appt.id}`" />
                  <button class="link" type="button" :data-testid="`reassign-${appt.id}`" @click="doReassign(appt)">改派</button>
                </span>
                <span class="desk-inline">
                  <input v-model="forms[`slot-${appt.id}`]" placeholder="新时段 如 10:30-12:30" :data-testid="`slot-input-${appt.id}`" />
                  <button class="link" type="button" :data-testid="`reschedule-${appt.id}`" @click="doReschedule(appt)">改约</button>
                </span>
              </div>
            </li>
            <li v-if="!group.即将入户.length" class="desk-empty">本户当天没有待入户的预约</li>
          </ul>
        </section>

        <section class="desk-column">
          <h3>已完成交接（{{ group.已完成交接.length }}）</h3>
          <ul class="desk-list">
            <li v-for="appt in group.已完成交接" :key="`${appt.module}-${appt.id}`" class="desk-item handed">
              <div class="desk-item-head">
                <span class="desk-badge" :data-module="appt.module">{{ appt.模块 }}</span>
                <strong>{{ appt.登记编号 }}</strong>
                <span>{{ slotText(appt) }}</span>
                <span class="desk-muted">实际入户 {{ appt.实际入户人 || '—' }}</span>
              </div>
              <div class="desk-item-meta">
                <span v-if="appt.入户回执">回执 {{ appt.入户回执 }}</span>
                <span v-if="appt.入户时间">入户时间 {{ appt.入户时间 }}</span>
                <span v-if="appt.module === 'house_clean'">清单{{ appt.清单回传 || '未回传' }}</span>
              </div>
              <div v-if="appt.module === 'house_clean' && appt.清单回传 !== '已回传'" class="desk-item-actions">
                <span class="desk-inline">
                  <input v-model="forms[`checklist-${appt.id}`]" placeholder="收尾清单（已完成项目）" :data-testid="`checklist-input-${appt.id}`" />
                  <button class="link" type="button" :data-testid="`close-${appt.id}`" @click="doClose(appt)">收尾关单</button>
                </span>
              </div>
            </li>
            <li v-if="!group.已完成交接.length" class="desk-empty">本户当天还没有完成交接的记录</li>
          </ul>
        </section>
      </div>
    </article>

    <p v-if="!addresses.length" class="empty-state">当天没有上门预约</p>

    <section class="desk-supplement">
      <h3>下午补洁排班</h3>
      <table class="data-table">
        <thead>
          <tr>
            <th>授权</th><th>住户</th><th>补洁项目</th><th>授权模式</th><th>指定人员</th><th>状态</th><th>排班</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="auth in board.auths" :key="auth.id" :data-testid="`auth-${auth.id}`">
            <td>补洁授权{{ auth.id }}</td>
            <td>{{ auth.住户 }}</td>
            <td>{{ auth.补洁项目 }}</td>
            <td>{{ auth.授权模式 }}</td>
            <td>{{ auth.指定人员 }}</td>
            <td>{{ auth.状态 }}</td>
            <td class="row-actions">
              <template v-if="auth.状态 === '待排班' || auth.状态 === '已核准'">
                <select v-model="forms[`authslot-${auth.id}`]" :data-testid="`authslot-${auth.id}`">
                  <option v-for="slot in freeSlots(auth.指定人员)" :key="slot.id" :value="slot.时段">
                    {{ slot.时段 }}
                  </option>
                </select>
                <button class="link" type="button" :data-testid="`book-${auth.id}`" @click="doBook(auth)">登记排班</button>
              </template>
              <span v-else class="desk-muted">—</span>
            </td>
          </tr>
          <tr v-if="!board.auths.length">
            <td colspan="7" class="empty-state">当天没有补洁授权</td>
          </tr>
        </tbody>
      </table>

      <table class="data-table">
        <thead>
          <tr><th>排班</th><th>住户</th><th>人员</th><th>时段</th><th>状态</th><th>仍需上门项目</th></tr>
        </thead>
        <tbody>
          <tr v-for="booking in board.bookings" :key="booking.id" :data-testid="`booking-${booking.id}`">
            <td>排班{{ booking.id }}</td>
            <td>{{ booking.住户 }}</td>
            <td>{{ booking.人员 }}</td>
            <td>{{ booking.时段 }}</td>
            <td>
              {{ booking.状态 }}
              <span v-if="booking.取消原因" class="desk-muted">（{{ booking.取消原因 }}）</span>
            </td>
            <td>{{ booking.剩余项目 || '—' }}</td>
          </tr>
          <tr v-if="!board.bookings.length">
            <td colspan="6" class="empty-state">当天还没有补洁排班</td>
          </tr>
        </tbody>
      </table>

      <p class="desk-muted">
        空档：
        <span v-for="slot in board.slots" :key="slot.id" class="desk-slot">
          {{ slot.人员 }} {{ slot.时段 }}（{{ slot.状态 }}）
        </span>
      </p>
    </section>
  </section>
</template>

<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue'

import {
  bookSupplement,
  claimTask,
  closeTask,
  confirmEntry,
  loadDesk,
  loadSupplements,
  reassignTask,
  rescheduleTask,
} from '@/api/visit-desk'
import { slotMatches } from '@/domain/visit_desk'
import type {
  DeskAddressGroup,
  DeskAppointment,
  SupplementAuth,
  SupplementBoard,
  WorkerSlot,
} from '@/data/types'

const today = new Date().toISOString().slice(0, 10)
const date = ref(today)
const slotQuery = ref('')
const operator = ref('清洁员-王')
const addresses = ref<DeskAddressGroup[]>([])
const summary = ref({ 预约总数: 0, 即将入户: 0, 已完成交接: 0 })
const board = ref<SupplementBoard>({ ok: true, date: today, auths: [], bookings: [], slots: [] })
const message = ref('')
const errorMessage = ref('')
const forms = reactive<Record<string, string>>({})

const slotText = (appt: DeskAppointment) =>
  appt.原时段 ? `${appt.原时段}→${appt.时段}` : appt.时段

const canClaim = (appt: DeskAppointment) =>
  !appt.接手状态 || appt.接手状态 === '未接手'

function freeSlots(worker: string): WorkerSlot[] {
  return board.value.slots.filter((slot) => slot.人员 === worker && slot.状态 === '空闲')
}

async function run(action: () => Promise<{ ok: boolean; message: string }>) {
  message.value = ''
  errorMessage.value = ''
  try {
    const result = await action()
    if (!result.ok) {
      errorMessage.value = result.message
    } else {
      message.value = result.message
    }
  } catch (error) {
    errorMessage.value = error instanceof Error ? error.message : '操作失败'
  } finally {
    await reload()
  }
}

const doClaim = (appt: DeskAppointment) =>
  run(() => claimTask(appt.id, operator.value))

const doConfirm = (appt: DeskAppointment) =>
  run(() => confirmEntry(appt.id, operator.value))

const doReassign = (appt: DeskAppointment) =>
  run(() => reassignTask(appt.id, forms[`reassign-${appt.id}`] || '', '社区管家'))

const doReschedule = (appt: DeskAppointment) =>
  run(() => rescheduleTask(appt.id, forms[`slot-${appt.id}`] || '', appt.入户回执, '社区管家'))

const doClose = (appt: DeskAppointment) =>
  run(() => closeTask(appt.id, operator.value, forms[`checklist-${appt.id}`] || ''))

const doBook = (auth: SupplementAuth) =>
  run(() => bookSupplement(auth.id, forms[`authslot-${auth.id}`] || ''))

async function reload() {
  try {
    const desk = await loadDesk(date.value, slotQuery.value)
    // 时段回查在前端再核一遍：当前时段、原时段、入户时段任一命中即保留
    addresses.value = slotQuery.value.trim()
      ? desk.addresses
          .map((group) => ({
            ...group,
            即将入户: group.即将入户.filter((appt) => slotMatches(appt, slotQuery.value)),
            已完成交接: group.已完成交接.filter((appt) => slotMatches(appt, slotQuery.value)),
          }))
          .filter((group) => group.即将入户.length + group.已完成交接.length > 0)
      : desk.addresses
    summary.value = desk.summary
    board.value = await loadSupplements(date.value)
  } catch (error) {
    errorMessage.value = error instanceof Error ? error.message : '协调台数据读取失败'
  }
}

onMounted(reload)
</script>

<style scoped>
.desk-message { color: #15803d; font-size: 13px; }
.desk-group { background: #fff; border: 1px solid var(--border); border-radius: 8px; margin-bottom: 12px; padding: 10px 12px; }
.desk-group-head { display: flex; gap: 10px; align-items: baseline; margin-bottom: 8px; }
.desk-addr { color: var(--muted); font-size: 12px; }
.desk-columns { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; }
.desk-column h3 { font-size: 13px; margin: 0 0 6px; color: var(--muted); }
.desk-list { list-style: none; margin: 0; padding: 0; display: flex; flex-direction: column; gap: 6px; }
.desk-item { border: 1px solid var(--border); border-radius: 6px; padding: 8px 10px; font-size: 13px; }
.desk-item.handed { background: #f0fdf4; }
.desk-item-head { display: flex; gap: 8px; align-items: baseline; flex-wrap: wrap; }
.desk-item-meta { display: flex; gap: 10px; color: var(--muted); font-size: 12px; margin-top: 4px; flex-wrap: wrap; }
.desk-item-actions { display: flex; gap: 12px; margin-top: 6px; flex-wrap: wrap; align-items: center; }
.desk-inline { display: inline-flex; gap: 4px; align-items: center; }
.desk-inline input { border: 1px solid var(--border); border-radius: 4px; padding: 3px 6px; font-size: 12px; width: 150px; }
.desk-badge { font-size: 11px; border-radius: 4px; padding: 1px 6px; color: #fff; background: #64748b; }
.desk-badge[data-module='home_visit'] { background: #0ea5e9; }
.desk-badge[data-module='house_clean'] { background: #f59e0b; }
.desk-muted { color: var(--muted); font-size: 12px; }
.desk-empty { color: var(--muted); font-size: 12px; }
.desk-supplement { margin-top: 16px; }
.desk-supplement h3 { font-size: 14px; }
.desk-supplement .data-table { margin-bottom: 10px; }
.desk-slot { margin-right: 10px; }
</style>
