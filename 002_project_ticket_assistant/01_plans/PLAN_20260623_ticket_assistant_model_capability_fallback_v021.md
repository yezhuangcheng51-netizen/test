# 模型图片能力兼容修复 0.2.1

## 根因

DeepSeek OpenAI兼容接口的消息内容仅支持文本，不接受 `image_url`；其JSON输出使用
`response_format: {"type":"json_object"}`，而0.2.0固定发送图片和
`json_schema`，导致HTTP 400。

## 修复

1. DeepSeek域名直接使用脱敏DOM文本和临时控件列表。
2. 其他服务默认尝试视觉输入；拒绝图片时自动降级到DOM文本。
3. 视觉模式使用JSON Schema，文本模式使用JSON Object。
4. 能力测试明确显示“视觉模式”或“DOM文本安全降级模式”。
5. 页面点击仍经过临时ID、页面指纹、控件状态和白名单复核。

## 验证

- 模拟DeepSeek请求不包含 `image_url`。
- 模拟通用服务拒绝图片后成功执行文本降级。
- 运行全部测试、构建、安装和真实已保存模型连接测试。
