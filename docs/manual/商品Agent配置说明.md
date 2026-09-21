# 商品 Agent 配置说明

开启 AI 配置中的“启用代拍咨询 Agent 模式”后，系统会按以下顺序选择一个 Agent：

1. 商品手动绑定 `item_bindings`
2. 商品分类 `item_category`
3. 商品标题和描述关键词
4. 通用商品 Agent

内置 Agent 包括：

- `general`：通用商品
- `concert`：演唱会/门票/代拍
- `electronics`：手机、电脑、相机、耳机等数码商品
- `clothing`：衣服、鞋、帽子等服装商品
- `service`：安装、维修、设计、咨询等服务商品

在 AI 回复配置中的“自定义商品 Agent”区域填写 JSON 数组即可覆盖或新增 Agent：

```json
[
  {
    "agent_id": "electronics",
    "name": "我的数码客服",
    "category": "electronics",
    "keywords": ["手机", "相机", "耳机"],
    "prompt": "只根据已知参数回答，不确定时先向买家确认。",
    "fields": ["品牌", "型号", "成色", "维修记录"],
    "forbidden": ["不能猜测参数"]
  },
  {
    "agent_id": "宠物",
    "name": "宠物商品客服",
    "category": "pet",
    "keywords": ["猫粮", "狗粮", "猫砂", "宠物"],
    "prompt": "优先确认品牌、规格、保质期和适用对象。",
    "fields": ["品牌", "规格", "保质期", "适用对象"],
    "forbidden": ["不能编造保质期和适用对象"]
  }
]
```

如果要给某个商品固定使用某个 Agent，在“商品手动绑定”中填写：

```json
{
  "商品ID-001": "electronics",
  "商品ID-002": "service"
}
```

`agent_mode` 关闭时，系统保持原来的统一回复模式；开启后才使用路由器和统一回复校验器。旧配置中的 `custom_prompts["agent"]` 仍然兼容，会继续覆盖演唱会 Agent 的提示词。
