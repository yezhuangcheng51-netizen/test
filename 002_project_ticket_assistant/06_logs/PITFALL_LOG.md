# 踩坑日志

## PIT-20260623-011：OpenAI兼容不代表支持图片消息

**问题类型：** 模型接口能力  
**问题表现：** DeepSeek返回 `unknown variant image_url, expected text`。  
**根因分析：** 应用将OpenAI兼容错误地等同于支持`image_url`和`json_schema`。  
**正确做法：** 根据服务能力选择输入模式；DeepSeek使用文本content和
`json_object`，视觉服务使用DOM+截图和JSON Schema；未知服务拒绝图片时安全降级。  
**验证方式：** 单元测试检查DeepSeek请求不含`image_url`；通用服务图片拒绝后执行
文本降级；安装版真实DeepSeek请求返回DOM文本模式。  
**是否同步全局：** 是。

## PIT-20260623-009：局部售罄不能代表整页售罄

**问题类型：** 页面状态识别  
**问题表现：** 页面同时包含“早鸟票已售罄”和“普通票可选”时，简单关键词分类会把
整页判定为 `sold_out`。  
**错误做法：** 页面正文出现任意“售罄/无票”就判定全局售罄。  
**正确做法：** 全局状态只匹配“全部售罄、全场售罄、无可售票”等明确语义；单个
候选的售罄状态记录在控件级并从候选中排除。  
**验证方式：** 混合票档fixture保持 `ticket` 阶段，并跳过售罄项。  
**是否同步全局：** 是。

## PIT-20260623-010：视觉模型候选必须绑定页面指纹

**问题类型：** 浏览器自动化安全  
**问题表现：** 模型响应返回时页面可能已导航或DOM重绘，旧控件ID不再代表原目标。  
**正确做法：** 每轮扫描生成页面指纹和随机临时ID；点击前同时校验ID、指纹、类型、
可见、禁用、可售状态和白名单。导航或重新扫描后旧ID立即失效。  
**验证方式：** 单元测试覆盖错误ID、过期指纹、错误类型、低置信度和白名单外目标。  
**是否同步全局：** 是。

## PIT-20260622-008：Playwright 默认关闭 Chromium sandbox

**问题类型：** 浏览器启动 / 安全配置  
**问题表现：** 本机 Chrome 顶部显示“不受支持的命令行标记：`--no-sandbox`”。  
**根因分析：** `playwright-core@1.61.0` 的 `chromiumSandbox` 默认值为 `false`，
即使项目没有在 `args` 中显式添加，Playwright 仍会生成该参数。  
**正确做法：** 在 `launchPersistentContext` 中设置 `chromiumSandbox: true`，
并通过 `chrome://version` 检查实际启动命令。  
**验证码边界：** 滑块属于平台风控，检测后锁定人工接管，不自动刷新、重试、拖动
或绕过。  
**验证方式：** 实际命令行不含 `--no-sandbox`，31 项测试通过。  
**是否同步全局：** 是。

## PIT-20260621-001：keytar 在新 Node 环境触发原生编译

**问题类型：** 依赖 / 构建  
**问题表现：** `keytar@7.9.0` 无 Node 25 预编译包，回退到 `node-gyp` 后因缺少
Visual Studio C++ 工具链失败。  
**错误做法：** 为一个凭据模块引入完整 C++ 构建环境。  
**正确做法：** Electron 应用使用内置 `safeStorage`，在 Windows 下由 DPAPI
加密 API Key。  
**验证方式：** 移除原生依赖后重新安装、构建并测试加密可用性。  
**是否同步全局：** 是

## PIT-20260622-007：OpenAI兼容不等于接受宽松工具Schema

**问题类型：** 模型接口  
**问题表现：** DeepSeek正式Base URL和模型正确，但工具调用请求返回HTTP 400。  
**根因分析：** 工具参数只声明空对象和`additionalProperties:true`，服务端要求
可验证的完整JSON Schema。  
**正确做法：** 工具参数明确`properties`、`required`、枚举和
`additionalProperties:false`；保留服务商错误正文；提供独立连接测试。  
**验证方式：** 模拟HTTP 400正文、工具Schema结构和安装版测试按钮。  
**是否同步全局：** 是

## PIT-20260621-002：Windows 默认编码导致 Skill 验证误失败

**问题类型：** 环境 / 编码  
**问题表现：** `quick_validate.py` 使用系统默认 GBK 读取 UTF-8 中文 `SKILL.md`
时抛出 `UnicodeDecodeError`。  
**正确做法：** 在 Windows 运行验证时设置 `PYTHONUTF8=1`。  
**验证方式：** UTF-8 模式下重新运行 Skill 验证。  
**是否同步全局：** 是

## PIT-20260621-003：Vite 8 Rolldown 在 Windows 绝对路径构建失败

**问题类型：** 构建工具  
**问题表现：** HTML 插件把 `E:/.../index.html` 作为 emitted fileName，Rolldown
拒绝绝对路径。  
**正确做法：** 首版固定使用 Vite 7/Rollup，并设置相对 `base`。  
**验证方式：** 重新执行 renderer 与 Electron TypeScript 构建。  
**是否同步全局：** 是

## PIT-20260621-004：无证书构建仍触发 signtool 工具下载

**问题类型：** Windows 打包  
**问题表现：** 应用和 NSIS 工具均已准备完成，但 electron-builder 为编辑/签名
可执行文件继续下载 winCodeSign，GitHub 连接超时。  
**正确做法：** 无代码签名证书的首版显式设置 `signAndEditExecutable: false`，
交付未签名安装包并说明 SmartScreen 提示。  
**验证方式：** NSIS 安装包成功生成并进行哈希校验。  
**是否同步全局：** 是

## PIT-20260622-005：Sandbox preload 被错误编译为 ESM

**问题类型：** Electron 打包 / 模块格式  
**问题表现：** 安装后窗口只有背景，日志显示 preload 无法加载：
`Cannot use import statement outside a module`。  
**根因分析：** 项目整体使用 ESM，TypeScript 将 preload 输出为 `index.js`；
Electron sandbox preload 按 CommonJS 脚本加载。  
**正确做法：** main 继续使用 ESM，但 preload 单独用 esbuild 打包为
`index.cjs`；renderer 在桥接缺失时显示诊断页。  
**验证方式：** 检查 CJS 产物、捕获安装应用日志，并通过真实打包应用渲染测试。  
**是否同步全局：** 是

## PIT-20260622-006：会员购 H5 在宽屏 Chrome 中产生大面积留白

> 状态：已废弃  
> 废弃日期：2026-06-23  
> 废弃原因：后续确认根因不是窗口宽度，而是默认打开了移动端优先的错误入口。  
> 替代结论：见 PIT-20260623-011。

**问题类型：** 浏览器布局  
**问题表现：** 哔哩哔哩会员购漫展页面采用移动端固定宽度布局，在最大化 Chrome
中靠左显示，右侧大面积空白。  
**正确做法：** 不注入网页样式；通过 Chrome DevTools Protocol 调整原生窗口，
B站使用1120像素宽窗口，大麦恢复1440像素桌面窗口。  
**验证方式：** 分别打开两个平台，读取 Browser window bounds 并截图检查。  
**是否同步全局：** 是

## PIT-20260623-011：平台官方域名正确不等于页面入口正确

**问题类型：** 浏览器导航 / 平台入口  
**问题表现：** 会员购按钮打开 `https://mall.bilibili.com/`，域名合法但进入移动端
优先 H5“漫展演出”首页，在桌面 Chrome 中显示为超大移动页面。  
**根因分析：** 登录/浏览入口与活动域名校验混为一谈，只验证了 `bilibili.com`
官方域名，没有区分桌面票务入口和移动端优先商城入口。  
**错误做法：** 通过缩窄窗口适配错误页面。  
**正确做法：** 会员购默认入口固定为
`https://show.bilibili.com/platform/home.html`；真实任务要求用户粘贴具体官方活动
详情页链接；共享平台 URL 常量避免主进程和界面重复硬编码。  
**验证方式：** 回归测试先失败后通过；真实本机 Chrome 返回 HTTP 200、标题
`bilibili会员购`和桌面列表布局；已安装 ASAR 包含新入口且不包含旧默认值。  
**是否同步全局：** 是
