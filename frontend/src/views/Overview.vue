<template>
  <section class="page">
    <header class="page-head">
      <div>
        <h2>运营概览</h2>
        <p class="page-desc">汇总各业务模块的关键指标，先看总量再看异常。</p>
      </div>
    </header>
    <div class="stat-row">
      <article v-for="card in cards" :key="card.label" class="stat-card">
        <span class="stat-label">{{ card.label }}</span>
        <strong class="stat-value">{{ card.value }}</strong>
      </article>
    </div>
    <table class="data-table">
      <thead>
        <tr><th>业务模块</th><th>今日新增</th><th>待处理</th><th>异常量</th></tr>
      </thead>
      <tbody>
        <tr v-for="row in moduleRows" :key="row.name">
          <td>{{ row.name }}</td>
          <td>{{ row.created }}</td>
          <td>{{ row.pending }}</td>
          <td>{{ row.abnormal }}</td>
        </tr>
      </tbody>
    </table>
  </section>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'

import { fetchJson } from '@/api/client'

type Overview = {
  cards: { label: string; value: number }[]
  modules: { name: string; created: number; pending: number; abnormal: number }[]
}

const cards = ref<Overview['cards']>([])
const moduleRows = ref<Overview['modules']>([])

onMounted(async () => {
  try {
    const payload = await fetchJson<Overview>('/api/overview')
    cards.value = payload.cards
    moduleRows.value = payload.modules
  } catch {
    cards.value = [{"label": "业务模块", "value": 0}, {"label": "今日新增", "value": 0}]
    moduleRows.value = [{"name": "老人档案", "created": 0, "pending": 0, "abnormal": 0}, {"name": "健康档案", "created": 0, "pending": 0, "abnormal": 0}, {"name": "照护计划", "created": 0, "pending": 0, "abnormal": 0}, {"name": "上门探访", "created": 0, "pending": 0, "abnormal": 0}, {"name": "助餐配送", "created": 0, "pending": 0, "abnormal": 0}, {"name": "居家清洁", "created": 0, "pending": 0, "abnormal": 0}, {"name": "用药提醒", "created": 0, "pending": 0, "abnormal": 0}, {"name": "康复训练", "created": 0, "pending": 0, "abnormal": 0}, {"name": "定期体检", "created": 0, "pending": 0, "abnormal": 0}, {"name": "紧急救助", "created": 0, "pending": 0, "abnormal": 0}, {"name": "志愿者调配", "created": 0, "pending": 0, "abnormal": 0}, {"name": "文娱活动", "created": 0, "pending": 0, "abnormal": 0}, {"name": "辅具管理", "created": 0, "pending": 0, "abnormal": 0}, {"name": "心理关怀", "created": 0, "pending": 0, "abnormal": 0}, {"name": "家属通知", "created": 0, "pending": 0, "abnormal": 0}, {"name": "服务评价", "created": 0, "pending": 0, "abnormal": 0}, {"name": "机构对接", "created": 0, "pending": 0, "abnormal": 0}, {"name": "经费使用", "created": 0, "pending": 0, "abnormal": 0}]
  }
})
</script>
