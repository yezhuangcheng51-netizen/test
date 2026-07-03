# 2026-06-23 0.2.1 模型能力兼容验证

## 根因

DeepSeek接口不接受OpenAI视觉消息中的`image_url`，并且结构化输出使用
`response_format: {"type":"json_object"}`。

## 自动验证

- TypeScript类型检查通过。
- 14个测试文件、53项测试通过。
- DeepSeek文本模式请求不包含`image_url`。
- 通用服务拒绝图片后自动降级测试通过。
- 生产构建和NSIS 0.2.1安装包通过。
- Skill源码和安装副本验证通过。

## 安装版真实接口验证

- Base URL：`https://api.deepseek.com`
- 模型：`deepseek-v4-pro`
- 结果：`模型仅支持DOM文本识别，已启用安全降级模式`
- 未记录或输出API Key。

## 未验证

- 未在真实大麦或会员购活动页面执行模型页面识别。
- 未执行验证码、订单提交或支付。
