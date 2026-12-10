/**
 * 端到端验证：真实浏览器跑登录、开发策划、目标定义、只读校验、平台管理。
 * 用法：node verify.mjs [baseUrl]
 */

import { chromium } from 'playwright-core'
import { mkdir } from 'node:fs/promises'

const BASE = process.argv[2] || 'http://127.0.0.1:8000'
const SHOTS = new URL('./shots/', import.meta.url).pathname.replace(/^\/([A-Za-z]:)/, '$1')
const CHROME = 'C:/Program Files/Google/Chrome/Application/chrome.exe'

const failures = []
const consoleErrors = []

function ok(label) {
  console.log(`  ok   ${label}`)
}

function fail(label, extra = '') {
  failures.push(`${label} ${extra}`)
  console.log(`  FAIL ${label} ${extra}`)
}

async function expectVisible(page, selector, label) {
  try {
    await page.locator(selector).first().waitFor({ state: 'visible', timeout: 8000 })
    ok(label)
  } catch {
    fail(label, `选择器未出现：${selector}`)
  }
}

async function expectText(page, text, label) {
  try {
    await page.getByText(text, { exact: false }).first().waitFor({ state: 'visible', timeout: 8000 })
    ok(label)
  } catch {
    fail(label, `文本未出现：${text}`)
  }
}

async function login(page, username, password) {
  await page.goto(`${BASE}/login`, { waitUntil: 'networkidle' })
  await page.locator('input[autocomplete="username"]').fill(username)
  await page.locator('input[autocomplete="current-password"]').fill(password)
  await page.getByRole('button', { name: '登录' }).click()
  await page.waitForURL(/\/projects/, { timeout: 10000 })
}

const browser = await chromium.launch({ executablePath: CHROME, headless: true })
const context = await browser.newContext({ viewport: { width: 1440, height: 900 } })
const page = await context.newPage()

page.on('console', (msg) => {
  if (msg.type() === 'error') consoleErrors.push(msg.text())
})
page.on('pageerror', (err) => consoleErrors.push(`pageerror: ${err.message}`))

await mkdir(SHOTS, { recursive: true })

try {
  console.log('[1] 登录与项目总览')
  await login(page, 'zhangsan', '123456')
  await expectText(page, '项目总览', '进入项目总览')
  await expectText(page, 'A项目', '列表里能看到 A项目')
  await expectText(page, '竞品车-某B级SUV', '列表里能看到他人项目')
  await expectText(page, '只读', '他人项目标记只读')
  await page.screenshot({ path: `${SHOTS}01-projects.png`, fullPage: true })

  console.log('[2] 开发策划页')
  await page.locator('a.el-link', { hasText: 'A项目' }).first().click()
  await page.waitForURL(/\/projects\/\d+$/, { timeout: 8000 })
  await expectText(page, '开发策划', '进入开发策划')
  await expectText(page, 'A-前悬架优化', '子项目列表已渲染')
  await expectText(page, 'A-空悬版', '第二个子项目已渲染')

  const massInput = page.locator('.form-grid input').first()
  const mass = await massInput.inputValue()
  mass === '1850' ? ok('整车质量引用自数据库（1850）') : fail('整车质量', `实际 ${mass}`)

  const targetButtons = page.getByRole('button', { name: '填写' })
  const filledCount = await targetButtons.count()
  filledCount === 1 ? ok('只有排期过的子项目显示「填写」') : fail('目标定义入口数量', `实际 ${filledCount}`)
  await page.screenshot({ path: `${SHOTS}02-plan.png`, fullPage: true })

  console.log('[3] 目标定义页')
  await targetButtons.first().click()
  await page.waitForURL(/\/sub\/\d+$/, { timeout: 8000 })
  await expectText(page, '目标定义', '进入目标定义')
  await expectText(page, '竞品车-某B级SUV / 标准版', '竞品车标签已展示')
  await expectText(page, '竞品 · 竞品车-某B级SUV', '竞品指标列已展开')
  await expectText(page, '平台目标值（只读）', '平台目标值列存在')

  const readonlyCells = await page.locator('.metric-table .readonly-value').count()
  readonlyCells > 10 ? ok(`只读单元格 ${readonlyCells} 个`) : fail('只读单元格数量', String(readonlyCells))

  const damperRows = await page.locator('.card:has-text("减震器") tbody tr').count()
  damperRows === 6 ? ok('减震器 6 行已渲染') : fail('减震器行数', String(damperRows))

  const compCells = await page.locator('.card:has-text("零部件") tbody tr').count()
  compCells === 2 ? ok('零部件 2 行已渲染') : fail('零部件行数', String(compCells))
  await page.screenshot({ path: `${SHOTS}03-target.png`, fullPage: true })

  console.log('[4] 编辑并保存目标定义')
  const rtCell = page.locator('.metric-table tbody tr').first().locator('input').first()
  await rtCell.fill('0.345')
  await rtCell.blur()
  await page.getByRole('button', { name: '保存' }).first().click()
  await expectText(page, '目标定义已保存', '保存成功提示')

  await page.reload({ waitUntil: 'networkidle' })
  const persisted = await page.locator('.metric-table tbody tr').first().locator('input').first().inputValue()
  persisted === '0.345' ? ok('保存后重新加载值仍在（0.345）') : fail('保存持久化', `实际 ${persisted}`)
  await page.screenshot({ path: `${SHOTS}04-target-saved.png`, fullPage: true })

  console.log('[5] 平台管理页')
  await page.getByText('平台管理', { exact: true }).first().click()
  await page.waitForURL(/\/platforms/, { timeout: 8000 })
  await expectText(page, '平台目标', '进入平台管理')
  await expectText(page, '客观指标', '平台客观指标表存在')
  const platRows = await page.locator('.editor tbody tr').count()
  platRows >= 5 ? ok(`平台目标表 ${platRows} 行`) : fail('平台目标表行数', String(platRows))
  await page.screenshot({ path: `${SHOTS}05-platforms.png`, fullPage: true })

  console.log('[6] 只读校验：换成李四打开张三的项目')
  await page.getByRole('button', { name: '退出' }).click()
  await page.waitForURL(/\/login/, { timeout: 8000 })
  await login(page, 'lisi', '123456')
  await page.goto(`${BASE}/projects/3`, { waitUntil: 'networkidle' })
  await expectText(page, '只读：只有创建者可以修改', '显示只读提示')

  const saveBtn = page.getByRole('button', { name: '保存' }).first()
  const disabled = await saveBtn.isDisabled()
  disabled ? ok('保存按钮已禁用') : fail('保存按钮应为禁用')
  await page.screenshot({ path: `${SHOTS}06-readonly.png`, fullPage: true })

  const planMass = page.locator('.form-grid input').first()
  const massDisabled = await planMass.isDisabled()
  massDisabled ? ok('输入框已禁用') : fail('输入框应为禁用')
} catch (error) {
  fail('脚本异常', error.message)
} finally {
  await browser.close()
}

console.log('')
if (consoleErrors.length) {
  console.log(`浏览器控制台报错 ${consoleErrors.length} 条：`)
  for (const item of consoleErrors.slice(0, 10)) console.log('  -', item)
} else {
  console.log('浏览器控制台无报错')
}

if (failures.length) {
  console.log(`\n失败 ${failures.length} 项：`)
  for (const item of failures) console.log('  -', item)
  process.exit(1)
}
console.log('\n端到端验证全部通过')
