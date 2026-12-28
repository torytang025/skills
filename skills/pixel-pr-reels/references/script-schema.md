# Pixel PR Reels — Script JSON Schema (v4)

Consumed by `scripts/render_reels.py` and rendered by `assets/player-template.html`.
Every clip runs on a deterministic 3-act timeline: **Act 1** (`0–30%`), **Act 2** (`30–67%`), **Act 3** (`67–100%`).

## Top-Level Payload

```json
{
  "lang": "zh-CN",
  "meta": { "title": "PR #42 · Payment Retry & Risk Config", "subtitle": "acme/pay-api !42" },
  "mrContext": {
    "platform": "github",
    "url": "https://github.com/owner/repo/pull/42",
    "repo": "owner/repo",
    "number": 42,
    "baseCommit": "abc...",
    "headCommit": "def..."
  },
  "overview": {
    "summary": "One calm sentence describing the MR's goal and main change.",
    "scope": ["Payment Service", "Risk Config", "Checkout Form"],
    "sideEffects": ["Also updated shared HTTP client default timeout from 10s to 15s."]
  },
  "uiStrings": {},
  "reels": [ ... ]
}
```

- `mrContext` is optional (omit for local `git diff`). `platform`: `"github"` | `"gitlab"` | `"generic"`.
- `overview` is optional. When provided, renders an opening **MR Overview** slide before the reels with counts, scope chips, side-effect warnings, and quick-jump buttons.
- `uiStrings` is optional (built-in dictionaries cover `zh*` and `en*`).

---

## Reel Item Fields

| Field | Req | Description |
| :--- | :---: | :--- |
| `id` | Yes | Unique slug (e.g. `feat-auto-retry`, `dup-charge`). |
| `kind` | No | `"feature"` \| `"change"` \| `"bug"` (defaults to `"bug"` for 100% backward compatibility). |
| `template` | Yes | `"screen"` \| `"flow"` \| `"compare"` \| `"data-diff"` \| `"custom"` (legacy v2 names also auto-adapt). |
| `duration` | No | Clip length in seconds (default `7.2`). |
| `severity` | Bug only | `"critical"` \| `"warning"` \| `"info"` (required when `kind` is `"bug"`, optional for `"feature"`/`"change"`). |
| `level` | No | Short localized pill (e.g. `✨ 新特性 · 自动重试`, `⇄ 行为变更`, `严重 · 重复扣款`). |
| `verified` | No | For bugs: `true` = test-verified badge; `false` = code analysis badge. |
| `singleTrack` | No | For pure new `feature` clips with no "Before" state to compare, set `true` to hide the Before/After toggle. |
| `relatedTo` | No | Optional `id` of a parent `feature`/`change` reel that a `bug` reel stems from — auto-renders clickable `⚡ Linked Bugs` / `↳ From` chips on both cards and in the opening MR Deck. |
| `authorIntent` | No | Optional 1-sentence note quoting why the author wrote it this way (e.g., from code comments or PR description), shown right above the fix/detail card to prevent misjudging intent. |
| `tags` | No | 1–2 short plain hashtags (e.g. `#弱网重试 #支付体验`). |
| `title` | Yes | Plain-language headline (**zero code jargon**). |
| `userImpact` | Yes | Calm 1-sentence explanation of the new capability, behavior delta, or user/business harm (right panel). |
| `desc` | Yes | Short summary fallback. |
| `detailHeadline` / `detailBody` | Feature/Change | Technical implementation summary shown in the right-hand card (`fixHeadline`/`fixBody` also accepted). |
| `fixHeadline` / `fixBody` | Bug | Technical fix summary shown in the right-hand fix card. |
| `fixEffort` | No | Short file/scope badge (e.g. `charge-service.ts:48` or `2 个文件`). |
| `fixDiff` | No | Unified diff (` `, `-`, `+` lines) rendered as a colored Side-by-Side Diff with inline token highlights. (`beforeCode`/`afterCode` also supported.) |
| `location` | No | `{ "path": "src/...", "startLine": 12, "endLine": 18, "side": "new" }`. |
| `commentBody` / `aiPrompt` | No | Ready-to-post MR comment text and local AI instruction (used when a bug is **Adopted** or a feature/change is **Flagged**). |
| `scene` | Yes | Canvas payload below. Supports `beforeOutcome`/`afterOutcome` (or `bugOutcome`/`fixOutcome`, <=16 chars) and `captions: { before/bug: string[], after/fix: string[] }`. |

> **Mode defaults & aliases**:
> - `kind: "bug"` starts in `'bug'` mode (`🪲 问题复现` ⇄ `✓ 修复后`).
> - `kind: "feature"` / `"change"` starts in **After** mode (`改动前` ⇄ `✨ 改动后`) and uses calm non-alarm styling for the Before state. You may write `before*`/`after*` aliases (`beforeBadge`/`afterBadge`, `beforeOutcome`/`afterOutcome`, `captions.before`/`captions.after`, `steps.before`/`steps.after`, `acts.before`/`acts.after`, `row.after`, `node.beforeBadge`/`node.afterBadge`, `node.beforeValue`/`node.afterValue`, `item.beforeValue`/`item.afterValue`) interchangeably with `bug*`/`fix*`.

---

## The 4 Universal Semantic Canvases + `custom`

### 1. `screen` — Any Frontend / Mobile / App UI Feature, Change, or Bug
Compose an app screen from semantic controls + an optional failure effect:

```json
"scene": {
  "windowTitle": "收款绑卡表单",
  "badge": "填写中",
  "bugBadge": "整表重刷",
  "fixBadge": "显示正常",
  "bugEffect": "none | crash | lock | flash | dead-click | double-tap",
  "crashTitle": "页面崩溃 · 白屏",
  "crashSub": "表单无法显示，无法操作",
  "items": [
    { "type": "input", "label": "收款人姓名", "value": "张三", "fixValue": "✓ 正常校验", "fixError": "请输入大于 0 的数量" },
    { "type": "select", "label": "证件类型", "value": "请选择", "act2Value": "身份证 / 护照" },
    { "type": "input", "label": "证件号码", "act1Text": "选完后显示", "bugState": "missing", "bugText": "输入框没有显示", "fixText": "已显示" },
    { "type": "typing", "label": "银行账号", "typingText": "6222 8899 1024", "bugValue": "表单被重刷，输入卡顿" },
    { "type": "metric", "label": "手续费", "value": "$0.30", "bugValue": "$30.00 (错误)", "bugState": "danger", "fixValue": "$0.30 ✓", "shimmerInFixAct2": true },
    { "type": "row", "label": "支付方式 A", "value": "✓" }
  ],
  "rogueItem": { "label": "内部手机号区号", "tag": "本应隐藏", "text": "用户不知道要不要填" },
  "button": { "label": "确认提交", "bugState": "normal | disabled", "deadLabel": "无反应", "fixLabel": "查看进度" },
  "cursorSelect": false,
  "bugOutcome": "简短单行结论",
  "fixOutcome": "简短修复结果",
  "captions": { "bug": ["第1幕", "第2幕", "第3幕"], "fix": ["修后第2幕", "修后第3幕"] }
}
```
Include only the keys you need (`items` can be 1–4 controls).

### 2. `flow` — Any Backend / API / Concurrency / Auth / Webhook / SDK Sequence
Renders 2–4 pixel service/actor nodes with stepped animated data packets traveling between them:

```json
"scene": {
  "nodes": [
    { "icon": "user", "label": "用户端", "beforeBadge": "直接失败", "afterBadge": "自动重试成功" },
    { "icon": "server", "label": "支付服务", "afterBadge": "最多重试 2 次" },
    { "icon": "db", "label": "订单状态", "act1Value": "待支付", "beforeValue": "支付超时", "afterValue": "已支付 ✓" }
  ],
  "steps": {
    "before": [
      { "act": 1, "from": 0, "to": 1, "label": "发起付款", "kind": "normal" },
      { "act": 2, "from": 1, "to": 0, "label": "网络超时报错", "kind": "normal" }
    ],
    "after": [
      { "act": 1, "from": 0, "to": 1, "label": "发起付款", "kind": "normal" },
      { "act": 2, "from": 0, "to": 1, "label": "超时后自动重试", "kind": "safe" },
      { "act": 3, "from": 1, "to": 2, "label": "完成支付确认", "kind": "safe" }
    ]
  },
  "beforeOutcome": "弱网超时后直接报错，需手动重付",
  "afterOutcome": "弱网超时自动重试，减少支付中断",
  "captions": {
    "before": ["用户发起付款。", "遇到弱网超时，页面直接提示失败。", "用户必须重新点击付款。"],
    "after": ["用户发起付款。", "客户端检测到超时后自动发起重试。", "订单顺利完成支付，无需手动重试。"]
  }
}
```
- `node.icon`: `"user"` | `"server"` | `"db"` | `"cache"` | `"queue"` | `"webhook"` | `"shield"`.
- `step.from` / `step.to`: 0-based index into `nodes`.
- `step.kind`: `"normal"` (gold) | `"danger"` (red + bug icon) | `"blocked"` (stops at shield) | `"safe"` (green).

### 3. `compare` — Side-by-Side Old vs New / Entry / Role / Platform Matrix
```json
"scene": {
  "trigger": "用户打开证件页（未选类型）",
  "items": [
    { "name": "普通证件页", "safeInBug": true, "safeLabel": "正常打开", "safeSub": "等待用户选择" },
    { "name": "含提示文案的证件页", "safeInBug": false, "safeLabel": "正常打开", "safeSub": "隐藏区不误显", "failLabel": "报错 / 误显示", "failSub": "白屏或亮出隐藏区" }
  ],
  "bugOutcome": "含提示文案的页面一打开就报错",
  "fixOutcome": "两类页面都能正常打开",
  "captions": { "bug": ["...", "...", "..."], "fix": ["..."] }
}
```

### 4. `data-diff` — Config / API Payload / Defaults / Pagination / State Delta
```json
"scene": {
  "title": "线上灰度配置合并",
  "badge": "更新前",
  "beforeBadge": "旧默认配置",
  "afterBadge": "新默认配置",
  "rows": [
    { "key": "超时时间", "before": "30 秒", "after": "15 秒 ✓", "status": "changed" },
    { "key": "风控拦截开关", "before": "开启", "after": "开启", "status": "same" }
  ],
  "beforeOutcome": "默认等待 30 秒才超时",
  "afterOutcome": "超时缩短为 15 秒，更快触发重试",
  "captions": { "before": ["...", "...", "..."], "after": ["...", "...", "..."] }
}
```

### 5. `custom` — 3-Act Sanitized Native Pixel HTML/SVG Escape Hatch
Use **only** when the 4 canvases above cannot clearly express a unique visual/spatial scene:

```json
"scene": {
  "acts": {
    "bug": ["<div class=\"px-box p-4 ...\">Act 1</div>", "<div class=\"px-box p-4 ...\">Act 2</div>", "<div class=\"px-box p-4 ...\">Act 3</div>"],
    "fix": ["<div class=\"px-box p-4 ...\">Fix 1</div>", "<div class=\"px-box p-4 ...\">Fix 2</div>", "<div class=\"px-box p-4 ...\">Fix 3</div>"]
  },
  "bugOutcome": "关闭弹窗后页面无法上下滚动",
  "fixOutcome": "关闭弹窗时恢复页面滚动",
  "captions": { "bug": ["...", "...", "..."], "fix": ["...", "..."] }
}
```
- Also accepts `acts.before` / `acts.after` for `feature` / `change` reels.
- Allowed: clean layout HTML + inline `<svg>` + Tailwind utility classes + built-in `.px-box`, `.px-card`, `.px-pill`.
- Forbidden (auto-stripped): `<script>`, `<iframe>`, `<style>`, `on*` attributes, `javascript:` URLs.
