# 连续动作和画外声示例

原文写「许宁按下门把，门只开了一指宽，防盗链就绷紧了。门外的周衡问：“谁在里面？”」以下例子把注视点从门把换到门缝。若两处变化都能看清，也可在同一机位承接。两位均已建档。

```json
{"shots":[
{"scene":"门厅","characters":["许宁"],"looks":{},"props":[],"speaker":"","dialogue":"","action":"许宁压下门把，门向里打开一指宽，防盗链绷紧。","shotSize":"特写","camera":"固定","durationSeconds":3,"transition":"cut","imagePrompt":"门内侧，许宁右手扣住水平门把，门扇紧合，侧光勾出链条松垂的弧线","videoPrompt":"","sourceQuote":"许宁按下门把，门只开了一指宽，防盗链就绷紧了。"},
{"scene":"门厅","characters":["许宁"],"looks":{},"props":[],"speaker":"周衡","dialogue":"谁在里面？","action":"画外，门外的周衡发问，许宁嘴唇未动，视线停在门缝｜轻声试探","shotSize":"近景","camera":"固定","durationSeconds":3,"transition":"cut","imagePrompt":"画面左·许宁贴着门内侧·侧身朝右·看着拉紧的防盗链。门缝透入一线光","videoPrompt":"","sourceQuote":"门外的周衡问：“谁在里面？”"}
],"cast":[]}
```

## 同框心声与换装

原文写「林舒换上深蓝雨衣。她心想：“他怎么认出我的？”」角色表已有林舒和林舒·Q版，雨衣是本集首次出现的明确换装。以下只取换装完成后的心声，假定该镜允许 Q 版和语气标注。

```json
{"shots":[{"scene":"屋檐下","characters":["林舒","林舒·Q版"],"looks":{"林舒":"雨衣"},"props":[],"speaker":"林舒·Q版","dialogue":"他怎么认出我的？","action":"林舒嘴唇闭合，肩上的林舒·Q版探身开口｜压低声，末字上扬","shotSize":"近景","camera":"固定","durationSeconds":3,"transition":"cut","imagePrompt":"画面中央·林舒在檐下·侧身朝右·望向画外街口。林舒·Q版坐在她左肩，侧光勾出雨帽边缘","videoPrompt":"","sourceQuote":"她心想：“他怎么认出我的？”"}],"cast":[{"kind":"look","name":"林舒","look":"雨衣","appearance":"林舒穿深蓝雨衣，沿用基础造型的短发与妆容","voice":""}]}
```

关闭语气标注只移除动作字段里的语气部分。不开化身时按本次心声模式处理，不能沿用化身作发话人。若上游已登记雨衣，沿用表中的名字，去掉对应的新增造型。

## 原稿只写无声动作

原文「她按住门闩。走廊尽头的灯灭了。」逐字模式没有可选台词。切到走廊是展示观众所见，不表示她在门内看到了走廊。

```json
{"shots":[
{"scene":"值班室","characters":["许宁"],"looks":{},"props":[],"speaker":"","dialogue":"","action":"许宁手掌压住门闩。","shotSize":"特写","camera":"固定","durationSeconds":2.5,"transition":"cut","imagePrompt":"许宁右手悬在门闩上方，侧光落在指节","videoPrompt":"","sourceQuote":"她按住门闩。"},
{"scene":"走廊","characters":[],"looks":{},"props":[],"speaker":"","dialogue":"","action":"尽头的灯熄灭。","shotSize":"全景","camera":"固定","durationSeconds":3,"transition":"cut","imagePrompt":"从走廊近端望向尽头，尽头的灯还亮着","videoPrompt":"","sourceQuote":"走廊尽头的灯灭了。"}
],"cast":[]}
```

## 转录已有分镜与剧本的差别

已有分镜明确写一镜、固定机位、4 秒，人物推开窗说「下雨了」，就保留这个镜头，起幅停在窗扇未开，开窗和说话落在动作里。剧本若另有一句来自屋外的回答，回答单独记录声源，可以沿用同一构图。若是小说只写“屋外下起雨”，不能照搬示例中的台词。
