# 调试历史

| 日期 | 问题 | 处理 |
|---|---|---|
| 2026-06-23 | DeepSeek测试模型识别返回HTTP 400 image_url expected text | 确认接口只支持文本；增加DOM文本模式、json_object和图片拒绝自动降级 |
| 2026-06-23 | 首次安装版自动验证按钮定位超时 | PowerShell内联脚本中文变问号；改为项目内UTF-8 Playwright验证脚本 |
| 2026-06-23 | 单个售罄票档导致页面误判为全部售罄 | 收紧全局售罄语义，售罄过滤下沉到候选控件级 |
| 2026-06-23 | 模型可能引用DOM变化前的旧控件 | 引入页面指纹和每轮随机临时ID，重新扫描后旧ID失效 |
| 2026-06-23 | 旧Harness只转发start_task，模型没有页面识别价值 | 启动改为本地状态机，Harness改为脱敏DOM+截图的结构化视觉识别 |
| 2026-06-22 | 并行最终核验中一次 Vite 构建出现 Windows 绝对路径错误 | 未修改实现；将类型检查、测试和构建改为顺序执行，连续独立构建通过。根因未稳定复现，不写成已解决的工具链结论 |
| 2026-06-22 | Chrome 显示 `--no-sandbox` 警告且大麦反复出现滑块 | 确认 Playwright 默认 sandbox 关闭；显式启用 sandbox，并在验证码后锁定人工接管，不处理或重试验证码 |
| 2026-06-21 | PowerShell 阻止 `npm.ps1` | 项目命令统一使用 `npm.cmd` |
| 2026-06-21 | 官方协议页面无法稳定静态检索 | 真实页面模式默认关闭并要求用户确认规则 |
| 2026-06-21 | keytar 安装失败 | 改用 Electron safeStorage / Windows DPAPI |
| 2026-06-21 | 首轮类型与安全测试失败 | 收紧类型，重命名人工接管工具，升级 concurrently |
| 2026-06-21 | Skill 验证 GBK 解码失败 | 使用 `PYTHONUTF8=1` 重跑 |
| 2026-06-21 | Vite 8 Windows HTML 输出绝对路径失败 | 固定 Vite 7/Rollup |
| 2026-06-21 | Electron/NSIS 下载多次 GitHub 超时 | 使用已认证 gh 下载官方 Electron 并核对 SHA-256 |
| 2026-06-21 | 无证书仍下载 signtool | 明确关闭 signAndEditExecutable |
| 2026-06-22 | electron-builder 未复用已校验运行时 | 将 `electronDist` 固定为项目内 Electron dist |
| 2026-06-22 | 安装后仅显示背景 | 捕获日志确认 sandbox preload 误编译为 ESM，改为独立 CJS 构建 |
| 2026-06-22 | B站会员购页面在宽屏中靠左留白 | 按平台调整Chrome原生窗口尺寸，不修改网页DOM |
| 2026-06-23 | B站登录页显示为超大移动页面 | 追踪到 `mall.bilibili.com` 默认入口；改为 `show.bilibili.com/platform/home.html`，真实 Chrome 与安装 ASAR 验证通过 |
| 2026-06-23 | 已安装 ASAR 初次核验未在 main bundle 找到 URL | URL 常量被打包到其他 JS 资源；验证脚本改为只扫描 `dist` 和 `dist-electron` 的 JS，避免把 `ipaddr.js` 目录误当文件 |
| 2026-06-22 | DeepSeek启动任务HTTP 400 | 核对官方配置，修复工具JSON Schema并显示错误正文 |
