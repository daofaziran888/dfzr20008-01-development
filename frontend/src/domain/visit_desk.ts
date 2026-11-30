/** 上门协调台的纯前端业务规则：项目核减、时段回查匹配、交接分组与可执行动作判断。 */

/** 把「厨房深度清洁、卫生间消毒」拆成项目列表。 */
export function splitItems(text: string): string[] {
  return String(text || '')
    .replace(/[，,]/g, '、')
    .split('、')
    .map((item) => item.trim())
    .filter(Boolean)
}

/** 上午清单签回后仍需上门的补洁项目 = 授权项目 − 上午已完成项目。 */
export function remainingItems(authItems: string, doneItems: string): string[] {
  const done = new Set(splitItems(doneItems))
  return splitItems(authItems).filter((item) => !done.has(item))
}

/** 当天改约后，已入户记录仍可按原时段回查：当前时段、原时段、入户时段任一命中即算。 */
export function slotMatches(
  entry: { 时段?: string; 原时段?: string; 入户时段?: string },
  slot: string,
): boolean {
  const target = slot.trim()
  if (!target) return true
  return [entry.时段, entry.原时段, entry.入户时段].some(
    (value) => (value || '').trim() === target,
  )
}

/** 是否已完成入户交接。 */
export function isHandedOver(entry: { 入户状态?: string }): boolean {
  return entry.入户状态 === '已交接'
}

/** 清洁任务在当前交接状态下，操作人可执行的动作。 */
export function cleanActions(entry: {
  module: string
  入户状态?: string
  接手状态?: string
  清单回传?: string
}): string[] {
  if (entry.module !== 'house_clean') return []
  const actions: string[] = []
  if (!isHandedOver(entry)) {
    if (!entry.接手状态 || entry.接手状态 === '未接手') actions.push('领取任务')
    if (entry.接手状态 === '接手待确认') actions.push('确认入户')
    actions.push('改派', '改约')
  } else if (entry.清单回传 !== '已回传') {
    actions.push('收尾关单')
  }
  return actions
}
